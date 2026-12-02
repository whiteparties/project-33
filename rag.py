"""Retriever (tfidf | embed | hybrid) + agenti per chiarimenti, obsolescenza e documenti generici."""
import glob, hashlib, json, os, re, threading

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

HERE = os.path.dirname(os.path.abspath(__file__))
OPENAI = bool(os.environ.get("OPENAI_API_KEY")) and not os.environ.get("ANTHROPIC_API_KEY")
MODEL = os.environ.get("RAG_MODEL", "gpt-4o-mini" if OPENAI else "claude-haiku-5-5")
EFFORT = {"reasoning_effort": os.environ["RAG_EFFORT"]} if os.environ.get("RAG_EFFORT") else {}
EMBED_MODEL = os.environ.get("RAG_EMBED_MODEL", "text-embedding-3-small")
K = int(os.environ.get("RAG_K", 5))
MOCK = False

SYSTEM = "You answer questions about Python library documentation using only the passages given."
SYSTEM_GENERAL = (
    "You are a reliable assistant. Answer the user's question using ONLY the provided document passages. "
    "You MUST reply in the exact same language as the user's Question (if the Question is in English, reply in English; if in Italian, reply in Italian). "
    "Never invent facts outside the passages."
)

# Prompt v2 originale (usato quando nessun passaggio recuperato è marcato OUTDATED)
DECIDE = """Question: {q}

Passages:
{ctx}

Step 1: list the distinct meanings this question could have for someone reading this documentation (for example different libraries, different features of one library, or different parts of one task).
Step 2: decide. If two or more meanings are plausible and the passages answer them differently, the user must be asked which one they mean. If there is one reasonable meaning, or every meaning leads to the same answer, answer.
Reply with JSON only: {{"meanings": ["...", "..."], "action": "answer" or "clarify", "clarifying_question": "<one short question, empty if answering>"}}"""

# Prompt v3.2 (usato sui benchmark quando almeno un passaggio è marcato OUTDATED)
DECIDE_OUTDATED = """Question: {q}

Passages:
{ctx}

Some passages above are marked OUTDATED and describe deprecated/removed APIs or older versions.
Step 1: Check whether the user's question itself asks about, uses, or relies on a deprecated/removed/outdated API or older version, OR whether the user is already asking about a CURRENT/modern API or version.
Step 2: Decide:
- Choose "outdated" ONLY if the user's question asks about or relies on an outdated/deprecated API or older version. If the user explicitly asks about a CURRENT/modern API or newer version, do NOT choose "outdated" even if an OUTDATED passage also appears in the context.
- Otherwise, if two or more distinct non-version meanings are plausible and answered differently, choose "clarify".
- Otherwise, choose "answer".

Reply with JSON only: {{"meanings": ["...", "..."], "outdated_detected": true or false, "outdated_reason": "<short note if outdated, empty otherwise>", "action": "answer" or "clarify" or "outdated", "clarifying_question": "<one short question if action is clarify, empty otherwise>"}}"""

# Prompt universale per documenti reali caricati dall'utente (supporta anche astensione)
DECIDE_GENERAL = """Question: {q}

Passages:
{ctx}

Step 1: Check whether the passages actually contain enough relevant information to answer the question.
Step 2: Check whether the relevant passages answering the question are marked OUTDATED (superseded), OR whether an OUTDATED passage conflicts with a CURRENT passage for the same topic (unless the user explicitly asks for the historical/legacy version).
Step 3: List the distinct meanings/interpretations the question could have given these documents (for example different topics, documents, or cases).
Step 4: Choose ONE action:
- "abstain": if the passages do NOT contain information needed to answer the question.
- "outdated": if the relevant passages answering the question are marked OUTDATED (even if no CURRENT passage appears in the top passages), or an OUTDATED passage conflicts with a CURRENT one and the user asks about or relies on the outdated rule/term.
- "clarify": if two or more distinct non-version interpretations/documents are plausible and answered differently, the user MUST be asked which one they mean.
- "answer": if one clear current interpretation is supported by CURRENT passages.

Reply with JSON only (write clarifying_question and outdated_reason in the exact same language as the Question):
{{"meanings": ["...", "..."], "outdated_detected": true or false, "outdated_reason": "<short note if outdated, empty otherwise>", "action": "answer" or "clarify" or "outdated" or "abstain", "clarifying_question": "<one short question if clarifying, empty otherwise>"}}"""
ANSWER = "Passages:\n{ctx}\n\nQuestion: {q}\n\nAnswer concisely from the passages, with a short example when useful."
ANSWER_OUTDATED = """Passages (current documents):
{ctx}

Detected outdated/superseded context: {outdated_reason}

Question: {q}

Warn the user clearly that the older/outdated version or rule has been superseded/deprecated, and answer concisely using ONLY the current passages above. Reply in the exact same language as the Question."""
HEAD = re.compile(r"^([=\-~^\"`#*])\1{2,}$")


def sections(text):
    L, out, title, buf = text.split("\n"), [], "", []
    for i, line in enumerate(L):
        if i and HEAD.match(line) and L[i - 1].strip() and not HEAD.match(L[i - 1]):
            buf.pop()
            out.append((title, "\n".join(buf)))
            title, buf = L[i - 1].strip(), []
        else:
            buf.append(line)
    out.append((title, "\n".join(buf)))
    return [(t, b.strip()) for t, b in out if b.strip()]


def split(body, n=1500):
    parts, cur = [], ""
    for p in body.split("\n\n"):
        if cur and len(cur) + len(p) > n:
            parts.append(cur)
            cur = ""
        cur += p + "\n\n"
    return parts + [cur]


def chunks(include_versioned=False):
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, "docs", "*.rst"))):
        name = os.path.basename(f)
        lib = "requests" if name.startswith("psf_") else "flask"
        for title, body in sections(open(f, encoding="utf-8").read()):
            out += [dict(lib=lib, file=name, title=title, status="current",
                         text=f"[{lib}] {title}\n{p.strip()}") for p in split(body)]
    if include_versioned:
        for f in sorted(glob.glob(os.path.join(HERE, "docs_versioned", "*.rst"))):
            name = os.path.basename(f)
            lib, raw_status = name[:-4].rsplit("_", 1)
            status = "outdated" if raw_status == "legacy" else "current"
            tag = f"{lib} | {'OUTDATED' if status == 'outdated' else 'CURRENT'}"
            for title, body in sections(open(f, encoding="utf-8").read()):
                out += [dict(lib=lib, file=name, title=title, status=status,
                             text=f"[{tag}] {title}\n{p.strip()}") for p in split(body)]
    return out

ITALIAN_STOP_WORDS = {
    "il", "lo", "la", "gli", "le", "un", "uno", "una", "di", "da", "tra", "fra",
    "del", "dello", "della", "dei", "degli", "delle", "al", "allo", "alla", "agli", "alle",
    "nel", "nello", "nella", "nei", "negli", "nelle", "che", "non", "come", "cosa",
    "qual", "quale", "quali", "quando", "dove", "chi", "cui", "ed",
}
STOP_WORDS = ENGLISH_STOP_WORDS | ITALIAN_STOP_WORDS

def tokens(s):
    out = []
    for w in re.findall(r"[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_]+", s.lower()):
        if w in STOP_WORDS:
            continue
        if w == "requests":
            out.append("requests")
            continue
        if w.endswith("ies") and len(w) > 4:
            out.append(w[:-3] + "y")  # proxies -> proxy
        out.append(w.rstrip("s"))
    return out


_client, _no_temp = None, False


def _get_openai_client():
    global _client
    import openai
    _client = _client or openai.OpenAI()
    return _client


def _embed_texts(texts):
    client = _get_openai_client()
    vecs = []
    for i in range(0, len(texts), 64):
        resp = client.embeddings.create(model=EMBED_MODEL, input=texts[i:i + 64])
        vecs.extend(d.embedding for d in resp.data)
    arr = np.asarray(vecs, dtype=np.float32)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    return arr / np.maximum(norms, 1e-12)


def _embed_corpus_cached(texts):
    cache_dir = os.path.join(HERE, ".emb_cache")
    os.makedirs(cache_dir, exist_ok=True)
    h = hashlib.sha256((EMBED_MODEL + "\n" + "\n---\n".join(texts)).encode("utf-8")).hexdigest()[:24]
    path = os.path.join(cache_dir, f"{h}.npy")
    if os.path.exists(path):
        return np.load(path, allow_pickle=False)
    arr = _embed_texts(texts)
    np.save(path, arr, allow_pickle=False)
    return arr


class Index:
    def __init__(self, include_versioned=False, include_builtin=True, custom_chunks=None,
                 retriever="tfidf", min_score=0.0):
        base = chunks(include_versioned=include_versioned) if include_builtin else []
        self.c = base + (list(custom_chunks) if custom_chunks else [])
        self.retriever = retriever if not MOCK else "tfidf"
        self.min_score = float(min_score)
        self.v = None
        self.m = None
        self.emb = None
        self._q_cache = {}
        self._lock = threading.Lock()
        if not self.c:
            return
        texts = [c["text"] for c in self.c]
        if self.retriever in ("tfidf", "hybrid"):
            self.v = TfidfVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, sublinear_tf=True)
            self.m = self.v.fit_transform(texts)
        if self.retriever in ("embed", "hybrid"):
            if not os.environ.get("OPENAI_API_KEY"):
                raise RuntimeError("Gli embeddings richiedono OPENAI_API_KEY impostata.")
            self.emb = _embed_corpus_cached(texts)

    def _embed_query(self, q):
        with self._lock:
            if q in self._q_cache:
                return self._q_cache[q]
        vec = _embed_texts([q])[0]
        with self._lock:
            self._q_cache[q] = vec
        return vec

    def search_with_scores(self, q, k=K, status=None):
        if not self.c:
            return []
        if self.retriever == "tfidf":
            scores = linear_kernel(self.v.transform([q]), self.m)[0]
        elif self.retriever == "embed":
            scores = self.emb @ self._embed_query(q)
        elif self.retriever == "hybrid":
            emb_s = np.maximum(self.emb @ self._embed_query(q), 0.0)
            tf_s = linear_kernel(self.v.transform([q]), self.m)[0]
            scores = 0.65 * emb_s + 0.35 * tf_s
        else:
            raise ValueError(f"Retriever sconosciuto: {self.retriever}")
        order = scores.argsort()[::-1]
        if status is not None:
            order = [i for i in order if self.c[i]["status"] == status]
        return [(self.c[i], float(scores[i])) for i in order[:k]]

    def search(self, q, k=K, status=None):
        return [c for c, _ in self.search_with_scores(q, k=k, status=status)]


def llm(prompt, max_tokens=700, system=SYSTEM):
    global _client, _no_temp
    if MOCK:
        return mock_llm(prompt)
    if OPENAI:
        import openai
        client = _get_openai_client()
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        kw = dict(model=MODEL, messages=msgs, max_completion_tokens=max_tokens + 4000, **EFFORT)
        if not _no_temp:
            try:
                return client.chat.completions.create(temperature=0, **kw).choices[0].message.content or ""
            except openai.BadRequestError:
                _no_temp = True
        return client.chat.completions.create(**kw).choices[0].message.content or ""
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    r = _client.messages.create(model=MODEL, max_tokens=max_tokens, system=system,
                                messages=[{"role": "user", "content": prompt}])
    return r.content[0].text


def mock_llm(p):
    if "Reply with JSON only" in p:
        headers = re.findall(r"^\[(\d+)\]\s+\[([^\]]+)\]", p, re.M)
        if not headers:
            return json.dumps({"action": "abstain", "outdated_detected": False, "outdated_reason": "", "clarifying_question": ""})
        if "OUTDATED" in headers[0][1]:
            return json.dumps({
                "action": "outdated",
                "outdated_detected": True,
                "outdated_reason": "Il primo passaggio proviene da una versione obsoleta.",
                "clarifying_question": ""
            })
        topics = {h[1].split("|")[0].strip() for h in headers}
        both = len(topics) >= 2
        return json.dumps({
            "action": "clarify" if both else "answer",
            "outdated_detected": False,
            "outdated_reason": "",
            "clarifying_question": f"A quale documento/libreria ti riferisci ({', '.join(sorted(topics)[:3])})?" if both else ""
        })
    return p


ctx = lambda ps: "\n\n".join(f"[{i + 1}] {p['text']}" for i, p in enumerate(ps))
generate = lambda q, ps, system=SYSTEM: llm(ANSWER.format(ctx=ctx(ps), q=q), system=system)
generate_outdated = lambda q, ps, reason="", system=SYSTEM: llm(
    ANSWER_OUTDATED.format(ctx=ctx(ps), outdated_reason=reason or "Outdated documentation detected.", q=q),
    system=system,
)


def decide(q, ps, general=False):
    if general:
        prompt = DECIDE_GENERAL.format(q=q, ctx=ctx(ps))
        sys_prompt = SYSTEM_GENERAL
    else:
        has_outdated = any(p.get("status") == "outdated" for p in ps)
        prompt = (DECIDE_OUTDATED if has_outdated else DECIDE).format(q=q, ctx=ctx(ps))
        sys_prompt = SYSTEM
    out = llm(prompt, 450, system=sys_prompt)
    m = re.search(r"\{.*\}", out, re.S)
    try:
        d = json.loads(m.group(0))
        if d.get("action") in ("answer", "clarify", "outdated", "abstain"):
            return d
    except (AttributeError, ValueError):
        pass
    return {"action": "answer", "error": out[:200]}


ALL = """Passages:
{ctx}

Question: {q}

The question may have several meanings. If the passages support more than one, answer each meaning separately under a short label, each with a short code example. Otherwise answer concisely."""


def answer_all(q, idx):
    ps = idx.search(q)
    return dict(answer=llm(ALL.format(ctx=ctx(ps), q=q), 1200), passages=ps, clarified=False, outdated=False, ask="")


def direct(q, idx):
    ps = idx.search(q)
    return dict(answer=generate(q, ps), passages=ps, clarified=False, outdated=False, ask="")


def agent(q, reply, idx, general=False):
    sys_prompt = SYSTEM_GENERAL if general else SYSTEM
    scored = idx.search_with_scores(q)
    top_score = scored[0][1] if scored else 0.0
    if not scored or (idx.min_score > 0 and top_score <= idx.min_score):
        return dict(
            answer="Non ho trovato informazioni pertinenti nei documenti disponibili.",
            passages=[], clarified=False, outdated=False, abstained=True,
            ask="", decision={"action": "abstain", "reason": f"top_score={top_score:.3f}"}
        )
    ps = [c for c, _ in scored]
    d = decide(q, ps, general=general)
    action = d["action"]
    if action == "abstain":
        return dict(
            answer="I documenti forniti non contengono informazioni sufficienti per rispondere.",
            passages=ps, clarified=False, outdated=False, abstained=True, ask="", decision=d
        )
    if action == "clarify":
        q2 = f"{q} {reply}".strip()
        ps = idx.search(q2)
        return dict(answer=generate(q2, ps, system=sys_prompt), passages=ps, clarified=True,
                    outdated=False, abstained=False, ask=d.get("clarifying_question", ""), decision=d)
    if action == "outdated":
        ps_cur = idx.search(q, status="current")
        reason = d.get("outdated_reason", "")
        return dict(answer=generate_outdated(q, ps_cur, reason, system=sys_prompt), passages=ps_cur,
                    clarified=False, outdated=True, abstained=False, ask="", decision=d)
    return dict(answer=generate(q, ps, system=sys_prompt), passages=ps, clarified=False,
                outdated=False, abstained=False, ask="", decision=d)
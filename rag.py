"""Retriever + agents: `direct`, `answer_all`, and `agent` (clarifies ambiguous queries and detects outdated info)."""
import glob, json, os, re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

HERE = os.path.dirname(os.path.abspath(__file__))
OPENAI = bool(os.environ.get("OPENAI_API_KEY")) and not os.environ.get("ANTHROPIC_API_KEY")
MODEL = os.environ.get("RAG_MODEL", "gpt-4o-mini" if OPENAI else "claude-haiku-5-5")
EFFORT = {"reasoning_effort": os.environ["RAG_EFFORT"]} if os.environ.get("RAG_EFFORT") else {}
K = int(os.environ.get("RAG_K", 5))
MOCK = False

SYSTEM = "You answer questions about Python library documentation using only the passages given."
DECIDE = """Question: {q}

Passages:
{ctx}

Step 1: list the distinct meanings this question could have for someone reading this documentation (for example different libraries, different features of one library, or different parts of one task).
Step 2: decide. If two or more meanings are plausible and the passages answer them differently, the user must be asked which one they mean. If there is one reasonable meaning, or every meaning leads to the same answer, answer.
Reply with JSON only: {{"meanings": ["...", "..."], "action": "answer" or "clarify", "clarifying_question": "<one short question, empty if answering>"}}"""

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
ANSWER = "Passages:\n{ctx}\n\nQuestion: {q}\n\nAnswer concisely from the passages, with a short code example when useful."
ANSWER_OUTDATED = """Passages (current documentation):
{ctx}

Detected outdated/deprecated context: {outdated_reason}

Question: {q}

Warn the user clearly that the older/legacy API or behavior is outdated, deprecated, or removed, and answer concisely using ONLY the current passages above, with a short up-to-date code example."""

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


def tokens(s):
    out = []
    for w in re.findall(r"[a-z_][a-z0-9_]+", s.lower()):
        if w in ENGLISH_STOP_WORDS:
            continue
        if w == "requests":
            out.append("requests")  # non confonde la libreria "requests" con l'oggetto "request"
            continue
        if w.endswith("ies") and len(w) > 4:
            out.append(w[:-3] + "y")  # proxies -> proxy, retries -> retry
        out.append(w.rstrip("s"))     # mantiene anche cookies -> cookie
    return out


class Index:
    def __init__(self, include_versioned=False):
        self.c = chunks(include_versioned=include_versioned)
        self.v = TfidfVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, sublinear_tf=True)
        self.m = self.v.fit_transform(c["text"] for c in self.c)

    def search(self, q, k=K, status=None):
        s = linear_kernel(self.v.transform([q]), self.m)[0]
        order = s.argsort()[::-1]
        if status is not None:
            order = [i for i in order if self.c[i]["status"] == status]
        return [self.c[i] for i in order[:k]]


_client, _no_temp = None, False


def llm(prompt, max_tokens=700):
    global _client, _no_temp
    if MOCK:
        return mock_llm(prompt)
    if OPENAI:
        import openai
        _client = _client or openai.OpenAI()
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
        kw = dict(model=MODEL, messages=msgs, max_completion_tokens=max_tokens + 4000, **EFFORT)
        if not _no_temp:
            try:
                return _client.chat.completions.create(temperature=0, **kw).choices[0].message.content or ""
            except openai.BadRequestError:
                _no_temp = True
        return _client.chat.completions.create(**kw).choices[0].message.content or ""
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    r = _client.messages.create(model=MODEL, max_tokens=max_tokens, system=SYSTEM,
                                messages=[{"role": "user", "content": prompt}])
    return r.content[0].text


def mock_llm(p):
    if "Reply with JSON only" in p:
        first_passage = p.split("[2]")[0] if "[2]" in p else p
        if "OUTDATED]" in first_passage:
            return json.dumps({
                "action": "outdated",
                "outdated_detected": True,
                "outdated_reason": "Top passage is from an outdated/legacy version.",
                "clarifying_question": ""
            })
        both = "[requests]" in p and "[flask]" in p
        return json.dumps({
            "action": "clarify" if both else "answer",
            "outdated_detected": False,
            "outdated_reason": "",
            "clarifying_question": "Which library?" if both else ""
        })
    return p


ctx = lambda ps: "\n\n".join(f"[{i + 1}] {p['text']}" for i, p in enumerate(ps))
generate = lambda q, ps: llm(ANSWER.format(ctx=ctx(ps), q=q))
generate_outdated = lambda q, ps, reason="": llm(
    ANSWER_OUTDATED.format(ctx=ctx(ps), outdated_reason=reason or "Outdated documentation detected.", q=q)
)


def decide(q, ps):
    has_outdated = any(p.get("status") == "outdated" for p in ps)
    prompt = (DECIDE_OUTDATED if has_outdated else DECIDE).format(q=q, ctx=ctx(ps))
    out = llm(prompt, 450)
    m = re.search(r"\{.*\}", out, re.S)
    try:
        d = json.loads(m.group(0))
        if d.get("action") in ("answer", "clarify", "outdated"):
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


def agent(q, reply, idx):
    ps = idx.search(q)
    d = decide(q, ps)
    action = d["action"]
    if action == "clarify":
        q2 = f"{q} {reply}".strip()
        ps = idx.search(q2)
        return dict(answer=generate(q2, ps), passages=ps, clarified=True, outdated=False,
                    ask=d.get("clarifying_question", ""), decision=d)
    if action == "outdated":
        ps_cur = idx.search(q, status="current")
        reason = d.get("outdated_reason", "")
        return dict(answer=generate_outdated(q, ps_cur, reason), passages=ps_cur, clarified=False,
                    outdated=True, ask="", decision=d)
    return dict(answer=generate(q, ps), passages=ps, clarified=False, outdated=False, ask="", decision=d)
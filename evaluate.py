"""python evaluate.py --retrieval [--suite clarify|outdated|all] [--retriever tfidf|embed|hybrid]
python evaluate.py --suite clarify --retriever embed
python evaluate.py --mock --suite all
python evaluate.py --table [DIR]"""
import argparse, json, os, re
from concurrent.futures import ThreadPoolExecutor

import rag

HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub(r"\s+", "", s.lower())
WARN_KWS = ["deprecated|removed|outdated|legacy|replaced|obsolete|superseded|no longer|older"]


def has(text, kws):
    t = norm(text)
    return all(any(norm(a) in t for a in k.split("|")) for k in kws)


def load(suite="clarify"):
    rows = []
    if suite in ("clarify", "all"):
        for l in open(os.path.join(HERE, "dataset.jsonl"), encoding="utf-8"):
            r = json.loads(l)
            r.setdefault("kind", "clarify")
            rows.append(r)
    if suite in ("outdated", "all"):
        for l in open(os.path.join(HERE, "dataset_outdated.jsonl"), encoding="utf-8"):
            rows.append(json.loads(l))
    return rows


def rate(xs, f):
    return round(sum(map(f, xs)) / len(xs), 3) if xs else None


def counts(rows):
    clr_rows = [r for r in rows if r.get("kind", "clarify") == "clarify"]
    amb = [r for r in clr_rows if r["ambiguous"]]
    ctl = [r for r in clr_rows if not r["ambiguous"]]
    out_rows = [r for r in rows if r.get("kind") == "outdated"]
    out_pos = [r for r in out_rows if r.get("outdated_target")]
    out_ctl = [r for r in out_rows if not r.get("outdated_target")]
    c = lambda xs, key: (sum(bool(r.get(key)) for r in xs), len(xs))
    return {
        "accuracy_all": c(clr_rows, "correct"),
        "accuracy_ambiguous": c(amb, "correct"),
        "accuracy_control": c(ctl, "correct"),
        "clarified_ambiguous": c(amb, "clarified"),
        "unnecessary_clarification": c(ctl, "clarified"),
        "unnecessary_clarification_implicit": c([r for r in ctl if r.get("implicit")], "clarified"),
        "focused_ambiguous": c(amb, "focused"),
        "retrieval_hit": c(clr_rows, "hit"),
        "accuracy_outdated": c(out_pos, "correct"),
        "reliable_outdated": c(out_pos, "reliable"),
        "accuracy_outdated_control": c(out_ctl, "correct"),
        "detected_outdated": c(out_pos, "detected_outdated"),
        "false_outdated_alarm": c(out_ctl, "detected_outdated"),
        "retrieval_hit_outdated": c(out_rows, "hit"),
    }


def metrics(rows):
    m = {k: round(a / b, 3) if b else None for k, (a, b) in counts(rows).items()}
    m["avg_words"] = round(sum(r["words"] for r in rows) / len(rows))
    return m


def frac(a, b):
    return f"{a}/{b} ({round(100 * a / b)}%)" if b else "-"


LAYOUT_CLARIFY = [
    ("RISPOSTE GIUSTE - AMBIGUITÀ (più alto = meglio)", None),
    ("  sulle domande ambigue", "accuracy_ambiguous"),
    ("  ambigue, e solo sul significato voluto", "focused_ambiguous"),
    ("  sui controlli (domande chiare)", "accuracy_control"),
    ("  su tutte (chiarimento)", "accuracy_all"),
    ("CHIARIMENTI", None),
    ("  chiesti sulle ambigue (più alto = meglio)", "clarified_ambiguous"),
    ("  chiesti sui controlli, inutili (0 = meglio)", "unnecessary_clarification"),
    ("    di cui senza nome della libreria", "unnecessary_clarification_implicit"),
    ("RECUPERO (chiarimento)", None),
    ("  passaggio giusto tra quelli recuperati", "retrieval_hit"),
]

LAYOUT_OUTDATED = [
    ("INFORMAZIONI OBSOLETE (più alto = meglio)", None),
    ("  risposta attuale su casi obsoleti", "accuracy_outdated"),
    ("  risposta attuale + avviso di deprecazione", "reliable_outdated"),
    ("  risposta giusta sui controlli aggiornati", "accuracy_outdated_control"),
    ("RILEVAMENTO OBSOLESCENZA", None),
    ("  rilevata sui casi obsoleti (più alto = meglio)", "detected_outdated"),
    ("  falsi allarmi sui controlli (0 = meglio)", "false_outdated_alarm"),
    ("RECUPERO (versionato)", None),
    ("  passaggio CURRENT giusto tra i recuperati", "retrieval_hit_outdated"),
]


def table(results):
    cs, w = {m: counts(r) for m, r in results.items()}, 15
    any_row = next(iter(results.values()))
    has_clarify = any(r.get("kind", "clarify") == "clarify" for r in any_row)
    has_outdated = any(r.get("kind") == "outdated" for r in any_row)
    layout = (LAYOUT_CLARIFY if has_clarify else []) + (LAYOUT_OUTDATED if has_outdated else [])
    print("\n" + " " * 48 + "".join(f"{m:>{w}}" for m in results))
    for label, key in layout:
        if key is None:
            print(f"\n{label}")
        else:
            print(f"{label:48}" + "".join(f"{frac(*cs[m][key]):>{w}}" for m in results))
    print("\nLUNGHEZZA")
    print(f"{'  parole medie per risposta (meno = meglio)':48}" + "".join(f"{metrics(r)['avg_words']:>{w}}" for r in results.values()))


MODES = {"direct": lambda d, idx: rag.direct(d["question"], idx),
         "all": lambda d, idx: rag.answer_all(d["question"], idx),
         "agent": lambda d, idx: rag.agent(d["question"], d["reply"], idx)}


def run(data, idx, mode):
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(lambda d: MODES[mode](d, idx), data))
    rows = []
    for d, r in zip(data, outs):
        kind = d.get("kind", "clarify")
        ok = has(r["answer"], d["keywords"])
        others = [m["keywords"] for i, m in enumerate(d["meanings"]) if i != d["intended"]]
        det_out = bool(r.get("outdated", False))
        warned = has(r["answer"], WARN_KWS)
        if kind == "outdated":
            cur_text = " ".join(p["text"] for p in r["passages"] if p.get("status", "current") == "current")
            hit = has(cur_text, d["keywords"])
        else:
            hit = has(" ".join(p["text"] for p in r["passages"]), d["keywords"])
        rows.append(dict(
            id=d["id"], kind=kind, ambiguous=d["ambiguous"], implicit=d.get("implicit", False),
            outdated_target=bool(d.get("outdated", False)), clarified=r["clarified"],
            detected_outdated=det_out, warned=warned, reliable=ok and (det_out or warned),
            ask=r["ask"], decision=r.get("decision", ""), correct=ok,
            focused=ok and not any(has(r["answer"], k) for k in others),
            words=len(r["answer"].split()), hit=hit, answer=r["answer"]
        ))
    return rows


def show_info(d):
    try:
        i = json.load(open(os.path.join(d, "info.json"), encoding="utf-8"))
        print(f"Modello: {i['model']} | retriever: {i.get('retriever', 'tfidf')} | passaggi: k={i['k']} | effort: {i['effort'] or 'default'} | casi: {i['cases']}")
    except OSError:
        pass


def retrieval_report(data, idx):
    clr = [d for d in data if d.get("kind", "clarify") == "clarify"]
    out = [d for d in data if d.get("kind") == "outdated"]
    hit = lambda q, d, status=None: has(
        " ".join(p["text"] for p in idx.search(q, status=status) if p.get("status", "current") == "current"),
        d["keywords"]
    )
    n = lambda xs, f: frac(sum(map(f, xs)), len(xs))
    miss = lambda xs, f: [d["id"] for d in xs if not f(d)]
    if clr:
        amb, ctl = [d for d in clr if d["ambiguous"]], [d for d in clr if not d["ambiguous"]]
        f_q = lambda d: hit(d["question"], d)
        f_c = lambda d: hit(d["question"] + " " + d["reply"], d)
        print(f"PASSAGGIO GIUSTO TRA I {rag.K} RECUPERATI - CHIARIMENTO ({idx.retriever}, senza LLM)")
        print(f"  ambigue, solo la domanda            {n(amb, f_q)}  mancati: {miss(amb, f_q)}")
        print(f"  ambigue, dopo il chiarimento        {n(amb, f_c)}  mancati: {miss(amb, f_c)}")
        print(f"  controlli, solo la domanda          {n(ctl, f_q)}  mancati: {miss(ctl, f_q)}")
    if out:
        o_pos, o_ctl = [d for d in out if d["outdated"]], [d for d in out if not d["outdated"]]
        f_m = lambda d: hit(d["question"], d)
        f_cur = lambda d: hit(d["question"], d, status="current")
        print(f"\nPASSAGGIO CURRENT GIUSTO TRA I {rag.K} RECUPERATI - OBSOLESCENZA ({idx.retriever}, senza LLM)")
        print(f"  casi obsoleti, retrieval misto      {n(o_pos, f_m)}  mancati: {miss(o_pos, f_m)}")
        print(f"  casi obsoleti, filtro status=current{n(o_pos, f_cur)}  mancati: {miss(o_pos, f_cur)}")
        print(f"  controlli correnti, retrieval misto {n(o_ctl, f_m)}  mancati: {miss(o_ctl, f_m)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=["clarify", "outdated", "all"], default="clarify")
    ap.add_argument("--retriever", choices=["tfidf", "embed", "hybrid"], default=os.environ.get("RAG_RETRIEVER", "tfidf"))
    ap.add_argument("--retrieval", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--table", nargs="?", const="results", metavar="DIR")
    a = ap.parse_args()
    if a.table:
        d = os.path.join(HERE, a.table)
        show_info(d)
        table({m: [json.loads(l) for l in open(os.path.join(d, f"{m}.jsonl"), encoding="utf-8")] for m in MODES})
        raise SystemExit
    rag.MOCK = a.mock
    data = load(a.suite)[: a.limit]
    idx = rag.Index(include_versioned=(a.suite in ("outdated", "all")), retriever=a.retriever)
    if a.retrieval:
        retrieval_report(data, idx)
        raise SystemExit
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    results = {}
    for mode in MODES:
        results[mode] = run(data, idx, mode)
        tag = "mock_" if a.mock else ""
        with open(os.path.join(HERE, "results", f"{tag}{mode}.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in results[mode])
    if a.mock:
        print("\nMOCK: prova offline della pipeline, NON è un risultato")
    else:
        info = dict(model=rag.MODEL, retriever=idx.retriever, k=rag.K, effort=rag.EFFORT.get("reasoning_effort"), cases=len(data))
        json.dump(info, open(os.path.join(HERE, "results", "info.json"), "w", encoding="utf-8"))
        print()
        show_info(os.path.join(HERE, "results"))
    table(results)
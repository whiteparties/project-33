"""python review.py weak    -> within-library questions whose meanings are all answered by one chunk (weak ambiguity)
python review.py make    -> review_sheet.csv (blind sheet for a second person) + review_key.json
python review.py score   -> compare the reviewer's answers with the dataset labels"""
import csv, json, os, random, sys

import evaluate, rag

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET, KEY = (os.path.join(HERE, f) for f in ("review_sheet.csv", "review_key.json"))
COL = "ambiguous (y/n)"


def weak(data, idx):
    """Cross-library questions are ambiguous by construction; only same-library ones can be weak."""
    out = []
    for d in data:
        libs = {m["lib"] for m in d["meanings"]}
        if len(libs) == 1 and any(c["lib"] in libs and all(evaluate.has(c["text"], m["keywords"]) for m in d["meanings"]) for c in idx.c):
            out.append(d["id"])
    return out


def make(data):
    rows = data[:]
    random.Random(0).shuffle(rows)  # controls and ambiguous questions mixed, ids hidden
    with open(SHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["n", "question", COL, "readings you see (free text)"])
        w.writerows([n, d["question"], "", ""] for n, d in enumerate(rows, 1))
    json.dump({str(n): d["id"] for n, d in enumerate(rows, 1)}, open(KEY, "w"))


def compare(data, key, rows):
    by = {d["id"]: d for d in data}
    got = [(by[key[r["n"]]], r[COL].strip().lower().startswith("y")) for r in rows if r[COL].strip()]
    wrong = [(d["id"], d["question"], y) for d, y in got if d["ambiguous"] != y]
    return len(got) - len(wrong), len(got), wrong


if __name__ == "__main__":
    data, cmd = evaluate.load(), (sys.argv[1:] or [""])[0]
    if cmd == "weak":
        print("possibly weak (one chunk answers every meaning):", weak(data, rag.Index()))
    elif cmd == "make":
        make(data)
        print("wrote review_sheet.csv; give it to the reviewer with review_instructions.md, keep review_key.json")
    elif cmd == "score":
        agree, total, wrong = compare(data, json.load(open(KEY)), list(csv.DictReader(open(SHEET, encoding="utf-8"))))
        print(f"{agree}/{total} rows agree with the dataset labels")
        for i, q, y in wrong:
            print(f"  {i}: {q}  -> reviewer says {'ambiguous' if y else 'clear'}")
    else:
        print(__doc__)

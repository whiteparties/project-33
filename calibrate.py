"""python calibrate.py sample [--mock]  -> calibration.csv: 15 answers to rate blind + calibration_key.json
python calibrate.py score            -> how often your labels agree with the keyword check
Rubric: y = the answer gives a correct solution for the meaning in the third column, even if it also covers other meanings."""
import csv, glob, json, os, random, sys

import evaluate

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET, KEY = (os.path.join(HERE, f) for f in ("calibration.csv", "calibration_key.json"))
COL = "correct for this meaning? (y/n)"


def load_results(mock=False):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "results", "*.jsonl"))):
        name = os.path.basename(f)[:-6]
        if name.startswith("mock_") == mock:
            rows += [dict(json.loads(l), mode=name) for l in open(f, encoding="utf-8")]
    return rows


def pick(rows, n=15, seed=0):
    """About half keyword-correct and half keyword-incorrect answers, so false positives and false negatives both show."""
    rows = rows[:]
    random.Random(seed).shuffle(rows)
    chosen = [r for r in rows if r["correct"]][: n - n // 2] + [r for r in rows if not r["correct"]][: n // 2]
    chosen += [r for r in rows if r not in chosen][: n - len(chosen)]
    random.Random(seed).shuffle(chosen)
    return chosen


def compare(key, rows):
    got = [(key[r["n"]], r[COL].strip().lower().startswith("y")) for r in rows if r[COL].strip()]
    wrong = [(k["mode"], k["id"], k["correct"]) for k, y in got if k["correct"] != y]
    return len(got) - len(wrong), len(got), wrong


if __name__ == "__main__":
    cmd = (sys.argv[1:] or [""])[0]
    if cmd == "sample":
        by = {d["id"]: d for d in evaluate.load()}
        chosen = pick(load_results("--mock" in sys.argv))
        with open(SHEET, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["n", "question", "the user means", "answer", COL])
            w.writerows([n, by[r["id"]]["question"], by[r["id"]]["reply"] or "(the question is explicit)", r["answer"], ""]
                        for n, r in enumerate(chosen, 1))
        json.dump({str(n): dict(id=r["id"], mode=r["mode"], correct=r["correct"]) for n, r in enumerate(chosen, 1)}, open(KEY, "w"))
        print(f"wrote {len(chosen)} rows to calibration.csv: fill the last column without looking at results/")
    elif cmd == "score":
        agree, total, wrong = compare(json.load(open(KEY)), list(csv.DictReader(open(SHEET, encoding="utf-8"))))
        print(f"{agree}/{total} agree with the keyword check")
        for mode, i, kw in wrong:
            print(f"  {mode} {i}: keyword check says {'correct' if kw else 'wrong'}, you say the opposite")
    else:
        print(__doc__)

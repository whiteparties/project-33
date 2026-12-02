"""python calibrate.py sample [--mock] [--dir DIR] -> calibration.csv + calibration_key.json
python calibrate.py score                        -> how often your labels agree with the keyword check
Rubric: y = the answer gives a correct solution for the meaning in the third column, even if it also covers other meanings."""
import csv, glob, json, os, random, sys

import evaluate

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET, KEY = (os.path.join(HERE, f) for f in ("calibration.csv", "calibration_key.json"))
COL = "correct for this meaning? (y/n)"


def load_results(mock=False, folder="results"):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, folder, "*.jsonl"))):
        name = os.path.basename(f)[:-6]
        if name.startswith("mock_") == mock:
            rows += [dict(json.loads(l), mode=name) for l in open(f, encoding="utf-8")]
    return rows


def pick(rows, n=15, seed=0):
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
        suite = "all" if os.path.exists(os.path.join(HERE, "dataset_outdated.jsonl")) else "clarify"
        by = {d["id"]: d for d in evaluate.load(suite)}
        folder = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else "results"
        chosen = pick(load_results("--mock" in sys.argv, folder=folder))
        with open(SHEET, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["n", "question", "the user means", "answer", COL])
            for n, r in enumerate(chosen, 1):
                d = by[r["id"]]
                intent = d["reply"] or ("(current API, warn if outdated)" if d.get("outdated") else "(the question is explicit)")
                w.writerow([n, d["question"], intent, r["answer"], ""])
        json.dump({str(n): dict(id=r["id"], mode=r["mode"], correct=r["correct"]) for n, r in enumerate(chosen, 1)}, open(KEY, "w"))
        print(f"wrote {len(chosen)} rows from {folder}/ to calibration.csv: fill the last column without looking at {folder}/")
    elif cmd == "score":
        agree, total, wrong = compare(json.load(open(KEY)), list(csv.DictReader(open(SHEET, encoding="utf-8"))))
        print(f"{agree}/{total} agree with the keyword check")
        for mode, i, kw in wrong:
            print(f"  {mode} {i}: keyword check says {'correct' if kw else 'wrong'}, you say the opposite")
    else:
        print(__doc__)
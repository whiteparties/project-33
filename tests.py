"""python tests.py: sanity checks, no LLM needed."""
import build_dataset, calibrate, evaluate, rag, review, ingest

up = ingest.load_uploaded_items([
    dict(name="reg_2022.txt", data=b"La scadenza delle tasse universitarie e il 15 ottobre.", topic="tasse", status="outdated", year="2022"),
    dict(name="reg_2025.txt", data=b"La scadenza delle tasse universitarie e il 30 novembre.", topic="tasse", status="current", year="2025"),
])
uidx = rag.Index(include_builtin=False, custom_chunks=up, min_score=0.05)
rag.MOCK = True
abstain_res = rag.agent("Qual e la ricetta della pizza?", "", uidx, general=True)
assert abstain_res["abstained"] is True
out_up = rag.agent("Quando scadono le tasse universitarie?", "", uidx, general=True)
assert out_up["outdated"] is True and "30 novembre" in out_up["passages"][0]["text"]
rag.MOCK = False

# keyword matching ignores case/whitespace and supports "a|b"
assert evaluate.has("use `requests.Session( )` to keep Cookies", ["session(", "cookies"])
assert evaluate.has("call jsonify(x)", ["r.json()|jsonify"])
assert not evaluate.has("call jsonify(x)", ["r.json()", "jsonify"])

# metrics on toy rows: 2 ambiguous (1 clarified, 1 correct, 1 focused), 1 control (clarified by mistake, correct)
rows = [dict(ambiguous=True, implicit=False, clarified=True, correct=True, focused=True, words=10, hit=True),
        dict(ambiguous=True, implicit=False, clarified=False, correct=False, focused=False, words=20, hit=False),
        dict(ambiguous=False, implicit=True, clarified=True, correct=True, focused=True, words=30, hit=True)]
m = evaluate.metrics(rows)
assert m["accuracy_ambiguous"] == 0.5 and m["clarified_ambiguous"] == 0.5 and m["unnecessary_clarification"] == 1.0
assert m["unnecessary_clarification_implicit"] == 1.0
assert evaluate.counts(rows)["accuracy_ambiguous"] == (1, 2) and evaluate.counts(rows)["unnecessary_clarification_implicit"] == (1, 1)
assert evaluate.frac(26, 30) == "26/30 (87%)"
evaluate.table({"direct": rows, "agent": rows})  # must not crash
evaluate.show_info("/nonexistent")  # a run without info.json is fine
assert m["focused_ambiguous"] == 0.5 and m["avg_words"] == 20

# dataset: 30 ambiguous + 10 explicit + 10 implicit controls, every ambiguous case has >= 2 meanings and a valid intended index
data, bad = build_dataset.build()
assert not bad, bad
assert sum(d["ambiguous"] for d in data) == 30 and sum(d.get("implicit", False) for d in data) == 10 and len(data) == 50
assert all(len(d["meanings"]) >= 2 and 0 <= d["intended"] < len(d["meanings"]) for d in data if d["ambiguous"])

# chunking covers both libraries; weak() only flags same-library questions
idx = rag.Index()
assert {c["lib"] for c in idx.c} == {"requests", "flask"}
assert set(review.weak(data, idx)) <= {d["id"] for d in data if d["id"][0] in "wf"}

# calibration sample: 15 rows, both keyword verdicts present; agreement counts disagreements
toy = [dict(id=f"a{i:02d}", mode="direct", correct=i % 3 == 0, answer="x") for i in range(30)]
s = calibrate.pick(toy)
assert len(s) == 15 and {r["correct"] for r in s} == {True, False}
key = {"1": dict(id="a01", mode="direct", correct=True), "2": dict(id="a02", mode="direct", correct=False)}
assert calibrate.compare(key, [{"n": "1", calibrate.COL: "y"}, {"n": "2", calibrate.COL: "y"}])[:2] == (1, 2)

# review: reviewer says "y" on an ambiguous row and "y" on a control -> 1 of 2 agree
key = {"1": data[0]["id"], "2": data[-1]["id"]}
assert review.compare(data, key, [{"n": "1", review.COL: "y"}, {"n": "2", review.COL: "y"}])[:2] == (1, 2)

# an agent that gets unparsable LLM output defaults to answering
rag.llm = lambda p, n=700: "not json"
d = rag.decide("q", idx.search("session"))
assert d["action"] == "answer" and d["error"] == "not json"
print("ok")

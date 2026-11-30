"""python live_test.py: a few REAL LLM calls. Tests clarify, clear answer, and outdated detection."""
import evaluate, rag

idx = rag.Index()
AMB, CLEAR = "How do I use cookies?", "In requests, how do I set a timeout?"
amb, clr = rag.decide(AMB, idx.search(AMB)), rag.decide(CLEAR, idx.search(CLEAR))
print(f"{AMB!r:45} -> {amb['action']}: {amb.get('clarifying_question')}")
print(f"{CLEAR!r:45} -> {clr['action']}")
assert "error" not in amb and "error" not in clr, f"decision was not valid JSON: {amb.get('error') or clr.get('error')}"
assert amb["action"] == "clarify", "did not ask on an ambiguous question"
assert clr["action"] == "answer", "asked on a clear question"
ans = rag.generate(CLEAR, idx.search(CLEAR))
assert evaluate.has(ans, ["timeout"]), "the answer does not mention timeout"

vidx = rag.Index(include_versioned=True)
OUT = "In Flask, how do I run setup code using @app.before_first_request?"
out_d = rag.decide(OUT, vidx.search(OUT))
print(f"{OUT!r:45} -> {out_d['action']}: {out_d.get('outdated_reason')}")
assert "error" not in out_d and out_d["action"] == "outdated", f"expected outdated, got {out_d}"
print("ok: the API works and the agent decides as expected")
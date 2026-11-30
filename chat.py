"""python chat.py: ask about the docs (clarifies ambiguity and detects outdated APIs). --mock = offline test."""
import sys

import rag

rag.MOCK = "--mock" in sys.argv
idx = rag.Index(include_versioned=True)
print(f"model: {rag.MODEL} ({'openai' if rag.OPENAI else 'anthropic'}){' [MOCK]' if rag.MOCK else ''}. Empty line to quit.")
try:
    while True:
        q = input("\nyou> ").strip()
        if not q:
            break
        ps = idx.search(q)
        d = rag.decide(q, ps)
        if "error" in d:
            print("(the model's decision was unreadable, answering directly)")
        if d["action"] == "clarify":
            reply = input(f"agent> {d.get('clarifying_question') or 'Which one do you mean?'}\nyou> ").strip()
            q = f"{q} {reply}".strip()
            ps = idx.search(q)
            print("\nagent>", rag.generate(q, ps))
        elif d["action"] == "outdated":
            reason = d.get("outdated_reason") or "Older/deprecated documentation detected."
            print(f"(outdated info detected: {reason})")
            ps = idx.search(q, status="current")
            print("\nagent>", rag.generate_outdated(q, ps, reason))
        else:
            print("\nagent>", rag.generate(q, ps))
        print("[sources:", "; ".join(dict.fromkeys(f"{p['lib']}({p['status']})/{p['title']}" for p in ps[:3])) + "]")
except (EOFError, KeyboardInterrupt):
    print()
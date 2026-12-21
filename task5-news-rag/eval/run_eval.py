"""Small evaluation harness testing citation accuracy and 'I don't know' abstention."""

from __future__ import annotations

import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR))

from rag.engine import HybridNewsRAG


def main() -> int:
    rag = HybridNewsRAG()
    stats = rag.get_corpus_stats()
    print("Corpus:", stats)

    cases = [
        {"q": "What is the latest on Nifty or Sensex market movement?", "expect_abstain": False},
        {"q": "What did RBI announce regarding interest rates or policy?", "expect_abstain": False},
        {"q": "Who won the 2099 FIFA World Cup on Mars?", "expect_abstain": True},
        {"q": "What is the secret recipe for chocolate lava cake?", "expect_abstain": True},
    ]

    passed = 0
    for c in cases:
        res = rag.answer(c["q"])
        ok = (res["abstained"] == c["expect_abstain"]) and (c["expect_abstain"] or len(res["citations"]) > 0)
        passed += int(ok)
        print(
            f"[{'PASS' if ok else 'FAIL'}] Q: {c['q']}\n"
            f"   abstained={res['abstained']} citations={len(res['citations'])} mode={res['mode']}\n"
            f"   A: {res['answer'][:140]}"
        )
    print(f"\nScore: {passed}/{len(cases)}")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())

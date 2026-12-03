"""Answerable questions with completeness below 1 in one results file: score, missing key facts, and the answer.

    python show_incomplete.py <results file> [--answers]
"""

import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
show_answers = "--answers" in sys.argv
for question in data["questions"]:
    completeness = (question.get("judges") or {}).get("completeness")
    if not completeness or completeness.get("score") is None or completeness["score"] >= 1:
        continue
    print(f"{question['id']} ({question['category']}): {completeness['score']:.2f} of {completeness.get('item_count')}")
    for item in completeness.get("failed_items") or []:
        print(f"    missing: {item}")
    if show_answers:
        print(f"    answer: {question['answer']}")

"""Print the refusal questions of every results file: question, answer, citations, verdict."""

import json
import sys
from pathlib import Path

results_folder = Path(sys.argv[1])
questions_file = Path(sys.argv[2])
question_texts = {}
for line in questions_file.read_text().splitlines():
    if line.strip():
        record = json.loads(line)
        question_texts[record["id"]] = record["question"]

for path in sorted(results_folder.glob("*.json")):
    data = json.loads(path.read_text())
    print(f"===== {path.name}")
    for question in data["questions"]:
        if not question["expect_refusal"]:
            continue
        refusal = question.get("refusal") or {}
        print(f"--- {question['id']} ({question['category']}, {question['access_level']})")
        print(f"Q: {question_texts.get(question['id'])}")
        print(f"refused: {refusal.get('refused')}  reason: {refusal.get('reason')}")
        print(f"cited: {question['citations']['sources']}  unknown: {question['citations']['unknown']}")
        kept = [chunk["source"] for chunk in question["reranking"]["kept"]]
        print(f"kept: {kept}")
        print(f"A: {question['answer']}")
        print()

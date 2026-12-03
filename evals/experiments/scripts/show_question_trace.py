"""For one question in one results file: planned subjects, candidate files, kept files, citations and the answer.

    python show_question_trace.py <results file> <question id>
"""

import json
import sys
from pathlib import Path


def search_queries(node, found):
    if isinstance(node, dict):
        if "subjects" in node and "subject_filter_retry" in node:
            found.append(node)
        for value in node.values():
            search_queries(value, found)
    elif isinstance(node, list):
        for value in node:
            search_queries(value, found)


data = json.loads(Path(sys.argv[1]).read_text())
question = next(item for item in data["questions"] if item["id"] == sys.argv[2])
found = []
search_queries(question, found)
for query in found:
    files = [candidate["source"].split("/")[-1] for candidate in query.get("candidates", [])]
    print(f"subjects {query['subjects']}; candidates: {', '.join(dict.fromkeys(files))}")
print("kept: " + ", ".join(chunk["source"].split("/")[-1] for chunk in question["reranking"]["kept"]))
print(f"cited: {question['citations']['sources']}")
print(f"answer: {question['answer']}")

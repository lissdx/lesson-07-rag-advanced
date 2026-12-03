"""The subjects the planner picked for the given questions in one results file.

    python planner_subjects.py <results file> <question id> <question id> ...
"""

import json
import sys
from pathlib import Path


def search_queries(node, found):
    if isinstance(node, dict):
        if "subjects" in node and "subject_filter_retry" in node:
            found.append((node.get("text"), node["subjects"], node["subject_filter_retry"]))
        for value in node.values():
            search_queries(value, found)
    elif isinstance(node, list):
        for value in node:
            search_queries(value, found)


data = json.loads(Path(sys.argv[1]).read_text())
wanted = set(sys.argv[2:])
for question in data["questions"]:
    if question["id"] in wanted:
        found = []
        search_queries(question, found)
        print(f"{question['id']} ({question['access_level']})")
        for text, subjects, retry in found:
            print(f"    {subjects} retry={retry}  {text}")

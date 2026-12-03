"""Count, per question category, how many subjects the planner picked per search query in one results file."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def subject_counts(node, found):
    if isinstance(node, dict):
        if "subjects" in node and "subject_filter_retry" in node:
            found.append(len(node["subjects"]))
        for value in node.values():
            subject_counts(value, found)
    elif isinstance(node, list):
        for value in node:
            subject_counts(value, found)


by_category = defaultdict(Counter)
data = json.loads(Path(sys.argv[1]).read_text())
for question in data["questions"]:
    found = []
    subject_counts(question, found)
    for count in found:
        by_category[question["category"]][count] += 1
for category, counter in sorted(by_category.items()):
    print(category, dict(sorted(counter.items())))

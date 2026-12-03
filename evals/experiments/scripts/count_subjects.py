"""Count how many subjects the planner picked per search query in the given results files."""

import json
import sys
from collections import Counter
from pathlib import Path


def walk(node, counter):
    if isinstance(node, dict):
        if "subjects" in node and "subject_filter_retry" in node:
            counter[len(node["subjects"])] += 1
        for value in node.values():
            walk(value, counter)
    elif isinstance(node, list):
        for value in node:
            walk(value, counter)


for path in sys.argv[1:]:
    counter = Counter()
    walk(json.loads(Path(path).read_text()), counter)
    print(Path(path).name, dict(sorted(counter.items())))

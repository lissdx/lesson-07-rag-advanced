"""Per question and configuration: where each expected source drops out, over the runs of a results folder.

Configurations are numbered C1, C2, ... in the order of their first run, as the eval report numbers them.
Only questions where some configuration loses a source before "cited" are printed.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

folder = Path(sys.argv[1])
configurations = {}
steps = defaultdict(lambda: defaultdict(Counter))  # question -> configuration -> Counter of "source:step"
for path in sorted(folder.glob("*.json")):
    data = json.loads(path.read_text())
    key = json.dumps(data["configuration"], sort_keys=True)
    label = configurations.setdefault(key, f"C{len(configurations) + 1}")
    for question in data["questions"]:
        retrieval = question.get("retrieval")
        if not retrieval:
            continue
        for point in retrieval["drop_out_points"]:
            if point["step"] != "cited":
                name = point["source"].split("/")[-1]
                steps[question["id"]][label][f"{name}:{point['step']}"] += 1

labels = list(configurations.values())
for question_id in sorted(steps):
    print(question_id)
    for label in labels:
        found = steps[question_id].get(label)
        if found:
            print(f"  {label}: " + ", ".join(f"{item} x{count}" for item, count in sorted(found.items())))

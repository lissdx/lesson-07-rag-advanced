"""Print the answerable questions whose expected source is not cited, with the drop-out points, for one results file."""

import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
for question in data["questions"]:
    retrieval = question.get("retrieval")
    if not retrieval:
        continue
    points = [(point["source"], point["step"]) for point in retrieval["drop_out_points"]]
    if all(step == "cited" for _, step in points):
        continue
    completeness = (question.get("judges") or {}).get("completeness", {}).get("score")
    print(f"{question['id']} ({question['category']}, {question['access_level']}): {points}; completeness {completeness}")

"""Print the answer of the given questions in one results file.

    python show_answer.py <results file> <question id> [<question id> ...]
"""

import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
wanted = set(sys.argv[2:])
for question in data["questions"]:
    if question["id"] in wanted:
        print(f"--- {question['id']}\n{question['answer']}\n")

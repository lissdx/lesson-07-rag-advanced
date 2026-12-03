"""Compare the subjects per document of two or more saved JSON files (from export_subjects.py).

Prints the documents whose subjects differ between any of the files, and how many are identical.

    python compare_subjects.py <file> <file> [<file> ...]
"""

import json
import sys
from pathlib import Path

files = [Path(name) for name in sys.argv[1:]]
data = [json.loads(path.read_text()) for path in files]
labels = [path.stem.replace("subjects-", "") for path in files]
sources = sorted(set().union(*data))
differ = 0
for source in sources:
    sets = [tuple(entry.get(source, {}).get("subjects", [])) for entry in data]
    if len(set(sets)) == 1:
        continue
    differ += 1
    print(source)
    for label, subjects in zip(labels, sets):
        print(f"    {label:32} {', '.join(subjects)}")
print(f"\n{differ} of {len(sources)} documents differ; {len(sources) - differ} identical")

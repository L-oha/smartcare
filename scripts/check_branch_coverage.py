"""Enforce branch coverage for the backend suite and core behavior modules."""
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    report = json.load(source)

files = report["files"]
summaries = {"backend": report["totals"], **{
    path: files[path]["summary"] for path in
    ("app/main.py", "app/validation.py", "app/scheduling.py")
}}
failures = []
for name, summary in summaries.items():
    total = summary["num_branches"]
    covered = summary["covered_branches"]
    print(f"{name}: {covered}/{total} branches")
    if total == 0 or covered / total < 0.70:
        failures.append(name)
if failures:
    sys.exit("Below 70% branch coverage: " + ", ".join(failures))

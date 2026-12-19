"""Compare a trusted Git base against this checkout with the same isolated workload."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
USERS = (1, 10, 50)


def measure(tree, output):
    env = {k:v for k,v in os.environ.items() if k in
           {"PATH","SystemRoot","SYSTEMROOT","WINDIR","TEMP","TMP","ProgramFiles",
            "PROGRAMFILES","USERPROFILE","HOME","LANG","LC_ALL","COMSPEC","PATHEXT","LOCALAPPDATA"}}
    subprocess.run([sys.executable, "-B", str(ROOT/"tests/load_workload.py"), str(output)],
                   env=env, cwd=tree, check=True, timeout=300)
    return json.loads(output.read_text(encoding="utf8"))


def summarize(samples):
    # Never average away an integrity or idle failure.
    strict = {"idle_sql", "errors", "diagnostics", "duplicates", "missing", "time_rows", "activity_rows"}
    return {key: (max if key in strict else median)(row[key] for row in samples)
            for key in samples[0]}


def compare(before, after):
    limits = dict(idle_sql=0, errors=0, diagnostics=0, duplicates=0, missing=0,
                  time_rows=0, activity_rows=0, storage_bytes=before["storage_bytes"]*1.10)
    for n in USERS:
        for prefix in ("sql", "write_rows", "write_statements"):
            key = f"{prefix}_{n}"
            limits[key] = before[key]*1.10
        key = f"p95_ms_{n}"
        limits[key] = before[key]*1.20
    rows = ["| Metric | Base | Candidate | Limit | Result |", "|---|---:|---:|---:|---|"]
    failed = []
    for key in sorted(set(before) | set(after) | set(limits)):
        old, new = before[key], after[key]
        limit = limits.get(key)
        if limit is None:
            result = "Info"
        elif new > limit or new < 0:
            result = "FAIL"
            failed.append(key)
        else:
            result = "Pass"
        rows.append(f"| {key} | {old} | {new} | {round(limit,2) if limit is not None else '-'} | {result} |")
    return "\n".join(rows), failed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    sha = subprocess.check_output(["git","rev-parse","--verify","--end-of-options",args.base+"^{commit}"],
                                  cwd=ROOT,text=True).strip()
    title = f"## PostgreSQL performance vs {sha[:10]}"
    title += ("\n\nThree runs per version. Worst counts for errors, idle SQL, analytics and integrity. Median otherwise. Suffixes indicate simultaneous users. p95 is request latency in milliseconds. "
              "Storage growth includes indexes. Idle SQL covers status probes. "
              "Browser inactivity is checked separately.\n")
    report = "Incomplete measurement. See the failed workload in the job log."
    try:
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            archive = folder/"base.zip"
            base = folder/"base"
            subprocess.run(["git","archive","--format=zip","-o",str(archive),sha],cwd=ROOT,check=True)
            with ZipFile(archive) as bundle:
                bundle.extractall(base)
            samples = {base: [], ROOT: []}
            for order in ((base, ROOT), (ROOT, base), (base, ROOT)):
                for tree in order:
                    samples[tree].append(measure(tree, folder/"sample.json"))
            previous, current = summarize(samples[base]), summarize(samples[ROOT])
            report, failed = compare(previous,current)
            if previous["errors"] or previous["missing"]:
                report += "\n\nBase requests failed. Completion counts differ, so latency comparisons are approximate."
            if failed:
                raise SystemExit("Performance budgets exceeded: "+", ".join(failed))
    finally:
        print(title, report, sep="\n")
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf8") as summary:
                print(title, report, sep="\n",file=summary)


if __name__ == "__main__":
    main()

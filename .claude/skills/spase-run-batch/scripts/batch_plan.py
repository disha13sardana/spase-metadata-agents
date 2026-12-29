#!/usr/bin/env python3
"""Plan and track a batch of mission runs listed in a CSV file.

    python3 batch_plan.py plan   missions.csv [--json]
    python3 batch_plan.py record missions.csv <Observatory ID> done|stopped \\
        [--branch BRANCH] [--note TEXT]

The CSV needs one column, observatory_id; an initials column is optional and
overrides the batch's initials for that row. Any other columns are ignored.
Blank rows and rows whose first cell starts with # are skipped. A file with no
header row is read as one Observatory ID per line.

    observatory_id,initials
    spase://SMWG/Observatory/GOLD,DS
    spase://SMWG/Observatory/ACE
    # spase://SMWG/Observatory/IMAP     <- skipped

Results go to a file beside the CSV, <name>.results.csv, one row per
Observatory, updated after each mission: its record name, status (done or
stopped), the branch to open the pull request from, when it finished, and a
note. `plan` reads it, so a batch run again skips the missions already done
and retries the stopped ones.

`plan` checks every row before anything runs: each ID must be an Observatory
ResourceID, listed once, and no two IDs may share a record name. It exits 1
when any row fails, and names the row.
"""
import argparse
import csv
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "spase-record-writer", "scripts"))
import mission_names  # noqa: E402

RESULT_FIELDS = ["observatory_id", "record_name", "status",
                 "pull_request_branch", "finished_at", "note"]


def results_path(csv_path):
    root, _ = os.path.splitext(csv_path)
    return root + ".results.csv"


def read_rows(csv_path):
    """[(line number, observatory_id, initials)]."""
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        lines = list(csv.reader(f))
    rows, start, id_col, init_col = [], 0, 0, None
    # A header is any first non-blank row that names an observatory_id column.
    for i, cells in enumerate(lines):
        if not cells or not "".join(cells).strip():
            continue
        names = [c.strip().lower() for c in cells]
        if "observatory_id" in names:
            id_col = names.index("observatory_id")
            init_col = names.index("initials") if "initials" in names else None
            start = i + 1
        break
    for i, cells in enumerate(lines[start:], start=start + 1):
        if not cells or not "".join(cells).strip():
            continue
        first = cells[0].strip()
        if first.startswith("#"):
            continue
        rid = cells[id_col].strip() if id_col < len(cells) else ""
        initials = (cells[init_col].strip()
                    if init_col is not None and init_col < len(cells) else "")
        rows.append((i, rid, initials))
    return rows


def read_results(csv_path):
    path = results_path(csv_path)
    if not os.path.isfile(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["observatory_id"]: r for r in csv.DictReader(f)}


def write_results(csv_path, results):
    path = results_path(csv_path)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        w.writeheader()
        for r in results.values():
            w.writerow({k: r.get(k, "") for k in RESULT_FIELDS})
    os.replace(tmp, path)


def plan(args):
    if not os.path.isfile(args.csv):
        print("ERROR    no such file: %s" % args.csv, file=sys.stderr)
        return 1
    rows = read_rows(args.csv)
    done = read_results(args.csv)
    seen, names, problems, out = {}, {}, [], []
    for line, rid, initials in rows:
        entry = {"line": line, "observatory_id": rid, "initials": initials}
        if not mission_names.is_observatory(rid):
            problems.append("line %d: not an Observatory ResourceID: %r"
                            % (line, rid))
            entry["action"] = "invalid"
            out.append(entry)
            continue
        name = mission_names.record_name(rid)
        entry.update(record_name=name,
                     branch="author-enrichment-%s-instruments"
                     % mission_names.branch_slug(rid))
        if rid in seen:
            problems.append("line %d: %s is already listed on line %d"
                            % (line, rid, seen[rid]))
            entry["action"] = "duplicate"
        elif name in names and names[name] != rid:
            problems.append("line %d: %s and %s would share the record name %s"
                            % (line, rid, names[name], name))
            entry["action"] = "name clash"
        else:
            prev = done.get(rid, {})
            if prev.get("status") == "done":
                entry["action"] = "skip (done %s)" % prev.get("finished_at", "")
            elif prev.get("status") == "stopped":
                entry["action"] = "retry (stopped: %s)" % prev.get("note", "")
            else:
                entry["action"] = "run"
        seen.setdefault(rid, line)
        names.setdefault(name, rid)
        out.append(entry)

    to_run = [e for e in out if e["action"] == "run" or
              e["action"].startswith("retry")]
    if args.json:
        print(json.dumps({"csv": args.csv, "results_file": results_path(args.csv),
                          "missions": out, "to_run": len(to_run),
                          "problems": problems}, indent=2))
    else:
        print("Batch:        %s" % args.csv)
        print("Results file: %s" % results_path(args.csv))
        for e in out:
            print("  line %-4d %-34s %-22s %s" % (
                e["line"], e["observatory_id"][:34], e.get("record_name", ""),
                e["action"]))
        print("To run: %d of %d" % (len(to_run), len(out)))
        for p in problems:
            print("ERROR    %s" % p)
    return 1 if problems else 0


def record(args):
    if not mission_names.is_observatory(args.observatory_id):
        print("ERROR    not an Observatory ResourceID: %s" % args.observatory_id,
              file=sys.stderr)
        return 1
    results = read_results(args.csv)
    rid = args.observatory_id.strip()
    results[rid] = {
        "observatory_id": rid,
        "record_name": mission_names.record_name(rid),
        "status": args.status,
        "pull_request_branch": args.branch or "",
        "finished_at": datetime.datetime.now().astimezone().strftime(
            "%Y-%m-%d %H:%M %Z"),
        "note": args.note or "",
    }
    write_results(args.csv, results)
    print("recorded %s: %s -> %s" % (rid, args.status, results_path(args.csv)))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="check the CSV and list what will run")
    p.add_argument("csv")
    p.add_argument("--json", action="store_true")
    r = sub.add_parser("record", help="record one mission's result")
    r.add_argument("csv")
    r.add_argument("observatory_id")
    r.add_argument("status", choices=["done", "stopped"])
    r.add_argument("--branch", help="the branch to open the pull request from")
    r.add_argument("--note", help="why it stopped, or anything to review")
    args = ap.parse_args()
    return plan(args) if args.cmd == "plan" else record(args)


if __name__ == "__main__":
    sys.exit(main())

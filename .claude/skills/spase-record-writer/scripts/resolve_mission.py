#!/usr/bin/env python3
"""Work out everything a mission run needs from its Observatory ResourceID.

    python3 resolve_mission.py spase://SMWG/Observatory/GOLD [--fetch] [--json]

Prints:
  - the naming authority (SMWG, NASA, ESA, ...), the part after spase://
  - the record name, the mission's folder under spase_records/: the authority
    and the rest of the ResourceID, with "/" turned into "_"
    (spase://SMWG/Observatory/GOES/16 -> SMWG_GOES_16; see mission_names.py)
  - the branches the run will use (author-enrichment-smwg-goes-16, ...)
  - the local clone of that authority's repository, found by itself
  - whether the clone is ready: on its default branch, no local changes, and
    (with --fetch) up to date with hpde's repository

Finding the clone. A clone qualifies when one of its git remotes is a
repository named after the authority (github.com/<you>/NASA, github.com/hpde/NASA)
and it holds the Observatory's record file. It looks in, in order:
  --clone PATH                  just check that one
  $SPASE_CLONES                 folders to search, separated by ":" (each may be
                                a clone itself or a folder holding clones)
  your home folder              down to three levels, skipping hidden folders
If none qualifies, or more than one does, it says so and names what it found.

Exit status: 0 ready; 1 clone found but not ready; 2 no clone found;
3 more than one clone found; 4 bad ResourceID or record-name clash.
Reads only; with --fetch it runs `git fetch`, which changes no files.
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mission_names  # noqa: E402

SKIP = {"Library", "Applications", "node_modules", "Pictures", "Music",
        "Movies", "Public", "venv", ".venv", "site-packages", "__pycache__"}
MAX_DEPTH = 3


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True,
                       text=True)
    return r.returncode, r.stdout.strip()


def remotes(repo):
    code, out = git(repo, "remote", "-v")
    found = {}
    for line in out.splitlines() if code == 0 else []:
        parts = line.split()
        if len(parts) >= 2:
            found.setdefault(parts[0], parts[1])
    return found


def repo_of(url):
    """('hpde', 'NASA') from a GitHub-style URL, else None."""
    m = re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?/?$", url)
    return (m.group(1), m.group(2)) if m else None


def matching_remotes(repo, authority):
    out = {}
    for name, url in remotes(repo).items():
        r = repo_of(url)
        if r and r[1].lower() == authority.lower():
            out[name] = (r[0], url)
    return out


def default_branch(repo, remote):
    code, out = git(repo, "symbolic-ref", "--quiet",
                    "refs/remotes/%s/HEAD" % remote)
    if code == 0 and out:
        return out.rsplit("/", 1)[-1]
    for b in ("master", "main"):
        for ref in ("refs/remotes/%s/%s" % (remote, b), "refs/heads/" + b):
            if git(repo, "rev-parse", "--verify", "--quiet", ref)[0] == 0:
                return b
    return "master"


def has_record(repo, rel, branch, remote):
    if os.path.isfile(os.path.join(repo, rel)):
        return True
    for ref in (branch, "%s/%s" % (remote, branch)):
        if git(repo, "cat-file", "-e", "%s:%s" % (ref, rel))[0] == 0:
            return True
    return False


def candidate_dirs(roots):
    """Every git working tree under the roots, down to MAX_DEPTH levels."""
    seen = set()
    for root in roots:
        stack = [(os.path.abspath(os.path.expanduser(root)), 0)]
        while stack:
            d, depth = stack.pop()
            real = os.path.realpath(d)
            if real in seen or not os.path.isdir(d):
                continue
            seen.add(real)
            if os.path.exists(os.path.join(d, ".git")):
                yield d
                continue
            if depth >= MAX_DEPTH:
                continue
            try:
                entries = sorted(os.scandir(d), key=lambda e: e.name)
            except OSError:
                continue
            for e in entries:
                if (e.is_dir(follow_symlinks=False)
                        and not e.name.startswith(".") and e.name not in SKIP):
                    stack.append((e.path, depth + 1))


def inspect(repo, authority, rel, fetch):
    """Describe one clone with a matching remote, or None if it has none."""
    match = matching_remotes(repo, authority)
    if not match:
        return None
    # Compare with hpde's repository when the clone has it as a remote
    # (usually "upstream"), else with origin.
    upstream = next((n for n, (owner, _) in match.items()
                     if owner.lower() == "hpde"), None)
    remote = upstream or ("origin" if "origin" in match else sorted(match)[0])
    if fetch:
        fetched = git(repo, "fetch", "--quiet", remote)[0] == 0
    branch = default_branch(repo, remote)
    if not has_record(repo, rel, branch, remote):
        return {"path": repo, "qualifies": False, "why": "no %s in it" % rel}
    info = {"path": repo, "qualifies": True,
            "remotes": {n: u for n, (_, u) in match.items()},
            "default_branch": branch,
            "compare_with": "%s/%s" % (remote, branch),
            "current_branch": git(repo, "rev-parse", "--abbrev-ref", "HEAD")[1]}
    if fetch:
        info["fetched"] = fetched
    status = git(repo, "status", "--porcelain")[1].splitlines()
    info["changed_files"] = [l for l in status if not l.startswith("??")]
    info["untracked_files"] = [l[3:] for l in status if l.startswith("??")]
    code, out = git(repo, "rev-list", "--left-right", "--count",
                    "HEAD...%s/%s" % (remote, branch))
    if code == 0 and out:
        info["ahead"], info["behind"] = (int(x) for x in out.split())
    problems = []
    if fetch and not info["fetched"]:
        problems.append("git fetch from %s failed" % remote)
    if info["current_branch"] != branch:
        problems.append("on branch %s, not %s" % (info["current_branch"], branch))
    if info["changed_files"]:
        problems.append("%d file(s) with local changes" % len(info["changed_files"]))
    if info.get("behind"):
        problems.append("%d commit(s) behind %s" % (info["behind"], info["compare_with"]))
    if info.get("ahead") and info["current_branch"] == branch:
        problems.append("%d local commit(s) not in %s" % (info["ahead"], info["compare_with"]))
    info["problems"] = problems
    info["ready"] = not problems
    return info


def name_clash(name, rid, records_dir):
    """The ResourceID already stored in spase_records/<name>/, if different."""
    for f in ("author_candidates_enriched.json", "author_candidates.json"):
        p = os.path.join(records_dir, name, f)
        if os.path.isfile(p):
            try:
                rec = json.load(open(p, encoding="utf-8")).get("record")
            except (OSError, ValueError):
                return None
            rec = rec.get("resource_id") if isinstance(rec, dict) else rec
            return rec if rec and rec != rid else None
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("observatory", help="e.g. spase://SMWG/Observatory/GOLD")
    ap.add_argument("--clone", help="check this clone instead of searching")
    ap.add_argument("--fetch", action="store_true",
                    help="git fetch first, to check the clone is up to date")
    ap.add_argument("--records-dir", default="spase_records")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args()

    rid = args.observatory.strip()
    if not mission_names.is_observatory(rid):
        print("ERROR    not an Observatory ResourceID: %s (expected "
              "spase://<Authority>/Observatory/<Name>)" % rid, file=sys.stderr)
        return 4
    authority, _, rest = mission_names.parse(rid)
    name = mission_names.record_name(rid)
    slug = mission_names.branch_slug(rid)
    rel = "Observatory/%s.xml" % rest
    result = {"observatory": rid, "authority": authority, "record_name": name,
              "records_folder": os.path.join(args.records_dir, name),
              "record_file": rel,
              "branches": {"observatory": "author-enrichment-%s" % slug,
                           "registration": "instrument-registration-%s" % slug,
                           "instruments": "author-enrichment-%s-instruments" % slug}}

    clash = name_clash(name, rid, args.records_dir)
    if clash:
        result["error"] = ("%s/ already holds %s, a different Observatory "
                           "with the same name" % (result["records_folder"], clash))

    if args.clone:
        roots = [args.clone]
    elif os.environ.get("SPASE_CLONES"):
        roots = [r for r in os.environ["SPASE_CLONES"].split(os.pathsep) if r]
    else:
        roots = ["~"]
    result["searched"] = [os.path.expanduser(r) for r in roots]

    found, rejected = [], []
    for d in candidate_dirs(roots):
        info = inspect(d, authority, rel, args.fetch)
        if info:
            (found if info["qualifies"] else rejected).append(info)
    result["clones"] = found
    if rejected:
        result["not_used"] = [{"path": r["path"], "why": r["why"]} for r in rejected]

    if clash:
        status = 4
    elif not found:
        status = 2
    elif len(found) > 1:
        status = 3
    else:
        result["clone"] = found[0]["path"]
        status = 0 if found[0]["ready"] else 1

    if args.json:
        print(json.dumps(result, indent=2))
        return status

    print("Observatory:    %s" % rid)
    print("Authority:      %s" % authority)
    print("Record name:    %s   (folder %s/)" % (name, result["records_folder"]))
    print("Pull request:   from %s" % result["branches"]["instruments"])
    if clash:
        print("ERROR          %s. Choose a folder name by hand." % result["error"])
    if not found:
        print("Clone:          NOT FOUND under %s: no git clone with a remote "
              "named %s that holds %s." % (", ".join(result["searched"]),
                                           authority, rel))
        for r in rejected:
            print("                (%s has the remote but %s)" % (r["path"], r["why"]))
        print("                Clone your fork of github.com/hpde/%s, or set "
              "SPASE_CLONES to the folder that holds it." % authority)
    elif len(found) > 1:
        print("Clone:          MORE THAN ONE. Run again with --clone and the one to use:")
        for f in found:
            print("                %s" % f["path"])
    else:
        f = found[0]
        print("Clone:          %s" % f["path"])
        print("Remotes:        %s" % ", ".join(
            "%s %s" % kv for kv in sorted(f["remotes"].items())))
        print("Default branch: %s (compared with %s%s)" % (
            f["default_branch"], f["compare_with"],
            "" if args.fetch else "; add --fetch to check it is up to date"))
        print("Status:         %s" % ("READY" if f["ready"] else
                                      "NOT READY: " + "; ".join(f["problems"])))
        if f["untracked_files"]:
            print("                (%d untracked file(s), left alone)"
                  % len(f["untracked_files"]))
    return status


if __name__ == "__main__":
    sys.exit(main())

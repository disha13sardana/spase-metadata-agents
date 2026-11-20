"""One naming rule for a mission run, shared by every script in the pipeline.

A mission is named after its Observatory record, authority included, so that
Observatories with the same name under different authorities never clash:

    spase://SMWG/Observatory/GOLD       record name SMWG_GOLD       branch slug smwg-gold
    spase://SMWG/Observatory/GOES/16    record name SMWG_GOES_16    branch slug smwg-goes-16
    spase://NASA/Observatory/TRACERS/1  record name NASA_TRACERS_1  branch slug nasa-tracers-1

The record name is the mission's folder under spase_records/ (its instruments'
folders add _<acronym>). The branch slug names its branches:
author-enrichment-<slug>, instrument-registration-<slug> and
author-enrichment-<slug>-instruments. The writer, the registrar and the author
mapper all take the slug from the Observatory's ResourceID through this module,
so their branches always line up, whatever the folder is called.
"""
import re

RID_RE = re.compile(r"^spase://([^/]+)/([^/]+)/(.+?)/?$")


def parse(rid):
    """(authority, resource type, rest) of a ResourceID, or None."""
    m = RID_RE.match((rid or "").strip())
    return (m.group(1), m.group(2), m.group(3)) if m else None


def is_observatory(rid):
    p = parse(rid)
    return bool(p) and p[1] == "Observatory"


def record_name(observatory_id):
    """SMWG_GOES_16 for spase://SMWG/Observatory/GOES/16."""
    p = parse(observatory_id)
    if not p or p[1] != "Observatory":
        raise ValueError("not an Observatory ResourceID: %r" % observatory_id)
    return re.sub(r"[^A-Za-z0-9]+", "_", "%s/%s" % (p[0], p[2])).strip("_")


def branch_slug(observatory_id):
    """smwg-goes-16 for spase://SMWG/Observatory/GOES/16."""
    return re.sub(r"[^a-z0-9]+", "-", record_name(observatory_id).lower()).strip("-")

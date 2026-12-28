"""Explicit, reviewed DQE teaching editions. A pending exercise has no public lab."""
import json
from pathlib import Path
import re

REGISTRY = Path(__file__).with_suffix('.json')
FILES = ("index.html", "en/index.html", "notes.pdf", "resources.zip")


def resolve(rows):
    """Keep IDs and reader routes stable across corrections and late arrivals."""
    bundles, downloads = {}, {}
    numbers, sources = set(), set()
    for issue, row in rows.items():
        number, lid = row["number"], row["lecture_id"]
        source, href, digest = row["source"], row["href"], row["resources_sha256"]
        if (not re.fullmatch(r"\d{4}-\d{2}-\d{2}-daily-quantum-exercise(?:-[a-z0-9]+)*",issue)
                or not re.fullmatch(r"\d{4}-\d{2}-\d{2}-dqe-[a-z0-9-]+-notes-ko",lid)
                or not re.fullmatch(r"lectures/dqe-[a-z0-9-]+/",href)
                or not re.fullmatch(r"daily_research_review/(?:dqe-labs/units/[a-z0-9-]+|2026-12-28_dqe-lecture-wind)/dist",source)
                or not re.fullmatch(r"[0-9a-f]{64}",digest)
                or type(number) is not int or number < 1):
            raise ValueError(f"Invalid DQE registration for {issue}")
        if lid in bundles or href+"resources.zip" in downloads or number in numbers or source in sources:
            raise ValueError(f"Repeated DQE identity, route, number or source for {issue}")
        bundles[lid] = dict(source=source, href=href, dqe_issue=issue, files=FILES, number=number)
        downloads[href+"resources.zip"] = digest
        numbers.add(number)
        sources.add(source)
    return bundles, downloads


def reject_duplicates(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate DQE registration key")
    return result


def read_registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)


DQE_BUNDLES, DQE_ZIPS = resolve(read_registry())

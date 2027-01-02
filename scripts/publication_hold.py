"""Check temporary editorial holds against the exact previously public records."""
from pathlib import Path
import hashlib
import json
import re

try:
    from .publication_snapshot import read_json, SHA
except ImportError:
    from publication_snapshot import read_json, SHA


def hold_digest(snapshot, records):
    """Bind identities, URLs and every owned file (including archived editions)."""
    rows = [[group, key, snapshot[group][key]] for group, key in sorted(records)]
    paths = {p for _, _, row in rows for p in row.get("references", [])}
    data = [rows, {p: snapshot["files"][p] for p in paths}]
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def held_records(root, baseline, *, site=None, current=None):
    """Return only allowed missing identities and paths. Never permit replacements."""
    records, paths = set(), set()
    directory = Path(root) / "publication" / "holds"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("Invalid editorial hold directory")
    for file in sorted(directory.glob("*.json")):
        folder = file.stem
        entry = read_json(file)
        if (not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}_[A-Za-z0-9_-]+", folder)
                or not isinstance(entry, dict) or set(entry) != {"version", "reason", "archive_ids", "baseline_sha256"}
                or entry["version"] != 1 or not isinstance(entry["reason"], str) or not entry["reason"].strip()
                or not isinstance(entry["archive_ids"], list)
                or not isinstance(entry["baseline_sha256"], str) or not SHA.fullmatch(entry["baseline_sha256"])):
            raise ValueError("Invalid editorial hold: " + folder)
        ids = {("reviews", folder), ("publications", folder)}
        for doc in entry["archive_ids"]:
            if doc not in {folder.replace("_", "-") + "-" + lang for lang in ("ko", "en")}:
                raise ValueError("Unrelated archive on editorial hold: " + folder)
            ids.add(("archive", doc))
        if current is not None and any(k in current[g] for g, k in ids):
            raise ValueError("Editorial hold still active: " + folder)
        prefix = "reviews/" + folder + "/"
        if site is not None:
            for name in [prefix] + [p for key in entry["archive_ids"] for p in
                                    ("archive/files/" + key + ".pdf", "archive/editions/" + key)]:
                target = Path(site) / name
                if target.exists() or target.is_symlink():
                    raise ValueError("Held material in public staging: " + name)
        if not any(k in baseline[g] for g, k in ids):
            continue  # Already withdrawn from a prior release. Keep guarding against reappearance.
        if (not all(k in baseline[g] for g, k in ids)
                or hold_digest(baseline, ids) != entry["baseline_sha256"]):
            raise ValueError("Editorial hold does not match the published edition: " + folder)
        for group, key in ids:
            for path in baseline[group][key].get("references", []):
                if group == "reviews" and path.startswith(prefix):
                    paths.add(path)
                elif group == "archive" and (path == "archive/files/" + key + ".pdf"
                                              or path.startswith("archive/editions/" + key + "/")):
                    paths.add(path)
                else:
                    raise ValueError("Editorial hold cannot remove shared assets")
        records.update(ids)
    return records, paths

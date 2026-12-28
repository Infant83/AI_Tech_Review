"""Static, query-addressed MiniSearch delivery. The source of truth stays build_records."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/public_assets"
CONTROLLER = "site-search-v8.js"
ENGINE = "site-search-index.js"
DIRECTORY = "search-index"
SNAPSHOT = "publication/search-compatibility/v7-local-1b3fd727.bin"
CUTOVER = {"revision": "1b3fd727299d73818ffaf31f93813c19d90797f9", "records": 264, "bytes": 85283,
           "sha256": "99788597301bdd376f6e281b2fa8be167a0ceb45417be309a9e3f07b7c76c86e"}


def snapshot():
    path = ROOT / SNAPSHOT
    if not path.is_file() or path.is_symlink() or path.stat().st_size != CUTOVER["bytes"]:
        raise ValueError("Invalid local7 cutover snapshot")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != CUTOVER["sha256"]:
        raise ValueError("Changed local7 cutover snapshot")
    return raw


def _files(records):
    try:
        output = subprocess.run(["node", str(SOURCE / ENGINE)], cwd=ROOT, check=True,
                                input=json.dumps(records, ensure_ascii=False).encode(),
                                stdout=subprocess.PIPE, timeout=90).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("Static search index generation failed") from exc
    files = json.loads(output)
    if type(files) is not dict or "catalog.json" not in files:
        raise ValueError("Missing static search index catalog")
    for key, text in files.items():
        raw = text.encode("utf-8")
        if key != "catalog.json" and key != sha256(raw).hexdigest() + ".json":
            raise ValueError("Invalid static search segment")
        files[key] = raw
    return files


def _inventory(directory):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Invalid search index directory")
    names = set()
    for path in directory.iterdir():
        if (not re.fullmatch(r"(?:catalog|[a-f0-9]{64})\.json", path.name)
                or path.is_symlink() or not path.is_file()):
            raise ValueError("Unexpected static search segment")
        names.add(path.name)
    return names


def materialize(assets, records, *, write=False):
    """Regenerate from the 13 public fields for both creation and independent validation."""
    files = _files(records)
    directory = assets / DIRECTORY
    if write:
        directory.mkdir(exist_ok=True)
    present = _inventory(directory)
    if not write and present != set(files):
        raise ValueError("Static search index inventory differs")
    if write:
        for name in present - files.keys():
            prior = directory / name
            if name != sha256(prior.read_bytes()).hexdigest() + ".json":
                raise ValueError("Unexpected old search index file")
            prior.unlink()
    metadata = {"version": 1, "frozen_local": CUTOVER, "catalog": sha256(files["catalog.json"]).hexdigest(),
                "files": len(files)}
    for filename in (CONTROLLER, ENGINE):
        public = assets / filename
        if public.is_symlink() or (public.exists() and not public.is_file()):
            raise ValueError("Invalid search index script")
        files[filename] = (SOURCE / filename).read_bytes()
        metadata[filename] = sha256(files[filename]).hexdigest()
    for name, expected in files.items():
        path = (assets if name.endswith(".js") else directory) / name
        if write:
            path.write_bytes(expected)
        elif path.stat().st_size != len(expected) or path.read_bytes() != expected:
            raise ValueError("Static search index differs from canonical catalog: " + name)
    return metadata


def measure(assets, compressed):
    """Count every requested file including all cold query dependencies, not just a largest shard."""
    directory = assets / DIRECTORY
    names = _inventory(directory)
    sizes = {name: compressed(directory / name) for name in names}
    catalog = json.loads((directory / "catalog.json").read_bytes())
    runtime = compressed(assets / ENGINE) + compressed(assets / "site-search-runtime-v7-local.js")
    try:
        output = subprocess.run(["node", str(ROOT / "scripts/search_index_audit.cjs"), str(directory.resolve())],
                                check=True, stdout=subprocess.PIPE, cwd=ROOT, timeout=90).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("Static index query audit failed") from exc
    probes = []
    for sample in json.loads(output):
        cold, following = sample.pop("cold"), sample.pop("next")
        probes.append(dict(sample, cold_bytes=runtime + sum(sizes[n] for n in cold),
                           next_bytes=sum(sizes[n] for n in following), cold_requests=len(cold) + 2))
    return {"delivery": "static-index-v1", "records": len(catalog["rows"]),
            "catalog_bytes": sizes["catalog.json"], "engine_bytes": runtime,
            "all_files_bytes": runtime + sum(sizes.values()), "files": len(names) + 2,
            "max_segment_bytes": max((n for key, n in sizes.items() if key != "catalog.json"), default=0),
            "max_sample_cold_bytes": max(row["cold_bytes"] for row in probes),
            "max_sample_next_bytes": max(row["next_bytes"] for row in probes), "samples": probes}

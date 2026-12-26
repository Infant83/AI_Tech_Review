"""Select the tracked normal search profile or isolated explicit CI validation.

This module never prepares, decodes, deploys or notifies. Admission precedes the
normal pipeline; the final report binds its selected profile to the sealed files
after the pipeline's separate whole-artifact validation step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re


DEFAULT_PROFILE = "main-four-binary-v1"
LOCAL_PROFILE = "main-four-binary-local-byte-v1"
# The legacy layout/caller default remains distinct from normal CI delivery.
# This normal selection is tracked source policy, never a provider variable.
NORMAL_PROFILE = LOCAL_PROFILE
PROFILES = (DEFAULT_PROFILE, LOCAL_PROFILE)
SHA = re.compile(r"[0-9a-f]{40}\Z")
INPUT_KEYS = {"validation_only", "search_profile", "expected_source_sha"}
ADMISSION_KEYS = {"version", "validation_only", "search_profile", "source_revision",
                  "release_writes_allowed", "event_name", "ref"}
BINARY_PATHS = {
    DEFAULT_PROFILE: ("assets/search-records-v7.bin",),
    LOCAL_PROFILE: ("assets/search-records-v7.bin", "assets/search-records-v7-local.bin"),
}


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate CI profile JSON key")
        result[key] = value
    return result


def _json(raw: str):
    def nonfinite(_value):
        raise ValueError("Nonfinite CI profile JSON value")
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=nonfinite)


def _full_sha(value):
    return type(value) is str and SHA.fullmatch(value) is not None


def _valid_ref(value):
    if type(value) is not str or len(value) > 1024:
        return False
    if re.fullmatch(r"refs/pull/[1-9][0-9]*/(?:merge|head)", value):
        return True
    if not re.fullmatch(r"refs/(?:heads|tags)/[A-Za-z0-9][A-Za-z0-9._/-]*", value):
        return False
    return all(part and not part.startswith(".") and not part.endswith((".", ".lock"))
               and ".." not in part for part in value.split("/"))


def admit_profile(*, event_name: str, ref: str, sha: str, head_sha: str,
                  inputs: dict) -> dict:
    """Return a closed decision, rejecting invalid input before any file writes."""
    if type(event_name) is not str or event_name not in {"push", "pull_request", "workflow_dispatch"}:
        raise ValueError("Unsupported publication CI event")
    if not _valid_ref(ref):
        raise ValueError("Invalid publication CI ref")
    if not _full_sha(sha) or not _full_sha(head_sha) or sha != head_sha:
        raise ValueError("Publication CI source must match its exact checked-out SHA")
    if type(inputs) is not dict or set(inputs) - INPUT_KEYS:
        raise ValueError("Invalid publication CI input keys")
    if event_name != "workflow_dispatch" and inputs:
        raise ValueError("Only workflow_dispatch accepts publication CI inputs")
    validation_only = inputs.get("validation_only", False)
    if type(validation_only) is not bool:
        raise ValueError("validation_only must be a Boolean")
    profile = inputs.get("search_profile", DEFAULT_PROFILE if validation_only else NORMAL_PROFILE)
    expected = inputs.get("expected_source_sha", "")
    if type(profile) is not str or profile not in PROFILES:
        raise ValueError("Unknown publication CI search profile")
    if type(expected) is not str:
        raise ValueError("expected_source_sha must be a string")
    if validation_only:
        if (event_name != "workflow_dispatch" or not ref.startswith("refs/heads/")
                or ref == "refs/heads/main" or not _full_sha(expected) or expected != sha):
            raise ValueError("Validation-only CI requires a non-main branch and matching full source SHA")
    elif profile != NORMAL_PROFILE or expected:
        raise ValueError("Normal publication requires the tracked profile without a source override")
    return {"version": 1, "validation_only": validation_only,
            "search_profile": profile, "source_revision": sha,
            "release_writes_allowed": not validation_only and ref == "refs/heads/main",
            "event_name": event_name, "ref": ref}


def _read_file(root: Path, relative: str, *, limit=5_000_000) -> bytes:
    root = Path(root)
    path = root / relative
    if root.is_symlink() or not path.is_file() or path.is_symlink():
        raise ValueError("CI profile report requires regular files")
    for parent in path.parents:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError("CI profile report rejects linked file parents")
    if not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size > limit:
        raise ValueError("CI profile report file boundary")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("CI profile report growing file limit")
    return raw


def _digest(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def record_profile_artifact(admission: dict, site: Path, prepare_report: dict,
                            *, head_sha: str) -> dict:
    """Bind profile/file hashes; this does not replace native artifact validation."""
    site = Path(site)
    if type(admission) is not dict or set(admission) != ADMISSION_KEYS:
        raise ValueError("Invalid CI profile admission report")
    # A normal report is reconstructed from the same tracked NORMAL_PROFILE,
    # rather than accepting the profile claimed by the report itself.
    expected = admit_profile(event_name=admission["event_name"], ref=admission["ref"],
        sha=admission["source_revision"], head_sha=head_sha,
        inputs=({"validation_only": True, "search_profile": admission["search_profile"],
                 "expected_source_sha": admission["source_revision"]}
                if admission["validation_only"] is True else {}))
    if (type(admission["version"]) is not int or admission["version"] != 1
            or type(admission["validation_only"]) is not bool
            or type(admission["release_writes_allowed"]) is not bool or admission != expected):
        raise ValueError("Changed CI profile admission decision")
    revision, profile = admission["source_revision"], admission["search_profile"]
    if type(prepare_report) is not dict or prepare_report.get("revision") != revision:
        raise ValueError("Prepared candidate revision differs from CI source")
    manifest_raw = _read_file(site, "assets/search-assets.json")
    manifest = _json(manifest_raw.decode("utf-8"))
    if type(manifest) is not dict or manifest.get("runtime_profile") != profile:
        raise ValueError("Artifact search profile differs from admitted CI profile")
    files = manifest.get("files")
    if type(files) is not dict:
        raise ValueError("Artifact search manifest has no file bindings")
    paths = BINARY_PATHS[profile]
    actual_bins = tuple(sorted(path.relative_to(site).as_posix()
                              for path in (site / "assets").rglob("*.bin")))
    if len(actual_bins) != len(paths) or set(actual_bins) != set(paths):
        raise ValueError("Artifact binary paths differ from admitted CI profile")
    seal_raw = _read_file(site, "publication-release.json")
    seal = _json(seal_raw.decode("utf-8"))
    if type(seal) is not dict or seal.get("revision") != revision:
        raise ValueError("Artifact seal revision differs from CI source")
    sealed_files = seal.get("artifact_files")
    if type(sealed_files) is not dict:
        raise ValueError("Artifact seal has no file bindings")
    bindings = {"assets/search-assets.json": _digest(manifest_raw)}
    for relative in paths:
        bindings[relative] = _digest(_read_file(site, relative))
        if files.get(Path(relative).name) != bindings[relative]["sha256"]:
            raise ValueError("Artifact binary differs from its search manifest")
    for relative, digest in bindings.items():
        sealed = sealed_files.get(relative)
        if (type(sealed) is not dict or set(sealed) != {"bytes", "sha256"}
                or type(sealed["bytes"]) is not int or sealed != digest):
            raise ValueError("Artifact search files differ from its revision seal")
    return {"version": 1, "source_revision": revision,
            "validation_only": admission["validation_only"], "search_profile": profile,
            "release_writes_allowed": admission["release_writes_allowed"],
            "binary_paths": list(paths), "search_files": bindings,
            "publication_release": _digest(seal_raw),
            "scope": "profile-and-seal binding after separate required whole-artifact validation",
            "production_activation_proof": False}


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    admit = commands.add_parser("admit")
    admit.add_argument("--head-sha", required=True)
    admit.add_argument("--output", required=True, type=Path)
    admit.add_argument("--github-output", type=Path)
    report = commands.add_parser("report")
    report.add_argument("--admission", required=True, type=Path)
    report.add_argument("--site", required=True, type=Path)
    report.add_argument("--prepare-report", required=True, type=Path)
    report.add_argument("--head-sha", required=True)
    report.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "admit":
            inputs = _json(os.environ.get("PUBLICATION_CI_INPUTS_JSON", "{}"))
            result = admit_profile(event_name=os.environ.get("GITHUB_EVENT_NAME", ""),
                ref=os.environ.get("GITHUB_REF", ""), sha=os.environ.get("GITHUB_SHA", ""),
                head_sha=args.head_sha, inputs=inputs)
            _write_json(args.output, result)
            if args.github_output:
                with args.github_output.open("a", encoding="utf-8") as stream:
                    for key in ("validation_only", "search_profile", "release_writes_allowed"):
                        value = result[key]
                        stream.write(key + "=" + (str(value).lower() if type(value) is bool else value) + "\n")
        else:
            admission = _json(_read_file(args.admission.parent, args.admission.name).decode("utf-8"))
            prepared = _json(_read_file(args.prepare_report.parent, args.prepare_report.name).decode("utf-8"))
            result = record_profile_artifact(admission, args.site, prepared, head_sha=args.head_sha)
            _write_json(args.output, result)
    except (ValueError, OSError, UnicodeError) as exc:
        # Do not echo raw workflow inputs or event payloads into CI logs.
        parser.exit(1, "publication CI profile rejected: " + type(exc).__name__ + "\n")
    print(json.dumps({"search_profile": result["search_profile"],
                      "validation_only": result["validation_only"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

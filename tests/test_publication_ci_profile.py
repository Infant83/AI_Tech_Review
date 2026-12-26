from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import publication_ci_profile as profile


SOURCE_SHA = "0123456789abcdef0123456789abcdef01234567"
OTHER_SHA = "f" * 40
DEFAULT_PROFILE = "main-four-binary-v1"
LOCAL_PROFILE = "main-four-binary-local-byte-v1"
FEATURE_REF = "refs/heads/codex/search-validation"


class PublicationCIProfileAdmissionTests(unittest.TestCase):
    def select(self, inputs, **context):
        selected = {
            "event_name": "workflow_dispatch",
            "ref": FEATURE_REF,
            "sha": SOURCE_SHA,
            "head_sha": SOURCE_SHA,
            "inputs": inputs,
        }
        selected.update(context)
        return profile.admit_profile(**selected)

    def validation_inputs(self, selected=LOCAL_PROFILE):
        return {
            "validation_only": True,
            "search_profile": selected,
            "expected_source_sha": SOURCE_SHA,
        }

    def test_normal_events_use_tracked_S_profile_and_keep_release_ref_boundary(self):
        self.assertEqual(profile.DEFAULT_PROFILE, DEFAULT_PROFILE)
        self.assertEqual(profile.NORMAL_PROFILE, LOCAL_PROFILE)
        cases = [
            ("push", "refs/heads/main", {}),
            ("pull_request", "refs/pull/17/merge", {}),
            ("workflow_dispatch", "refs/heads/main", {}),
            ("workflow_dispatch", FEATURE_REF, {}),
            ("workflow_dispatch", "refs/heads/main", {
                "validation_only": False,
                "search_profile": LOCAL_PROFILE,
                "expected_source_sha": "",
            }),
            ("workflow_dispatch", FEATURE_REF, {
                "validation_only": False,
                "search_profile": LOCAL_PROFILE,
                "expected_source_sha": "",
            }),
            ("workflow_dispatch", "refs/heads/main", {"search_profile": LOCAL_PROFILE}),
        ]
        for event_name, ref, inputs in cases:
            with self.subTest(event=event_name, ref=ref, inputs=inputs):
                result = self.select(inputs, event_name=event_name, ref=ref)
                self.assertEqual(result["search_profile"], LOCAL_PROFILE)
                self.assertIs(result["validation_only"], False)
                self.assertEqual(result["source_revision"], SOURCE_SHA)
                self.assertIs(result["release_writes_allowed"], ref == "refs/heads/main")

    def test_explicit_feature_validation_pins_source_and_disables_release_writes(self):
        for selected in (DEFAULT_PROFILE, LOCAL_PROFILE):
            with self.subTest(profile=selected):
                result = self.select(self.validation_inputs(selected))
                self.assertEqual(result["search_profile"], selected)
                self.assertEqual(result["source_revision"], SOURCE_SHA)
                self.assertIs(result["validation_only"], True)
                self.assertIs(result["release_writes_allowed"], False)
        # Preserve the direct validation API's legacy fallback. The workflow's
        # separately declared choice default is S, and both explicit choices work.
        result = self.select({"validation_only": True, "expected_source_sha": SOURCE_SHA})
        self.assertEqual(result["search_profile"], DEFAULT_PROFILE)
        self.assertIs(result["release_writes_allowed"], False)

    def test_normal_policy_rejects_legacy_override_and_reserved_validation_inputs(self):
        cases = [
            ("push", "refs/heads/main", self.validation_inputs()),
            ("pull_request", "refs/pull/17/merge", self.validation_inputs()),
            ("workflow_dispatch", FEATURE_REF, {"search_profile": DEFAULT_PROFILE}),
            ("workflow_dispatch", "refs/heads/main", {
                "validation_only": False,
                "search_profile": DEFAULT_PROFILE,
                "expected_source_sha": "",
            }),
            ("workflow_dispatch", FEATURE_REF, {
                "validation_only": False,
                "search_profile": LOCAL_PROFILE,
                "expected_source_sha": SOURCE_SHA,
            }),
            ("workflow_dispatch", "refs/heads/main", {"expected_source_sha": SOURCE_SHA}),
            ("schedule", FEATURE_REF, {}),
            ("", FEATURE_REF, {}),
            ("push", "refs/heads/main", {"search_profile": DEFAULT_PROFILE}),
        ]
        for event_name, ref, inputs in cases:
            with self.subTest(event=event_name, ref=ref, inputs=inputs):
                with self.assertRaises(ValueError):
                    self.select(inputs, event_name=event_name, ref=ref)

    def test_validation_rejects_main_tags_pull_refs_and_unsafe_branch_names(self):
        refs = [
            "refs/heads/main",
            "refs/tags/search-validation",
            "refs/pull/17/merge",
            "main",
            "refs/heads/",
            "refs/heads/search\nvalidation",
            "refs/heads/search;echo-injected",
            "refs/heads/$(echo-injected)",
            "refs/heads/../main",
            "refs/heads/search//validation",
            "refs/heads/search@{validation}",
        ]
        for ref in refs:
            with self.subTest(ref=ref):
                with self.assertRaises(ValueError):
                    self.select(self.validation_inputs(), ref=ref)

    def test_inputs_are_closed_and_preserve_boolean_and_string_types(self):
        invalid_inputs = [None, [], "{}", False]
        invalid_inputs.extend(
            {**self.validation_inputs(), "validation_only": value}
            for value in ("true", "false", 0, 1, None, [], {})
        )
        invalid_inputs.extend(
            {**self.validation_inputs(), "search_profile": value}
            for value in (True, None, [], "unknown", LOCAL_PROFILE + "\n", "$(echo-injected)")
        )
        invalid_inputs.extend(
            {**self.validation_inputs(), "expected_source_sha": value}
            for value in (True, None, [], 1)
        )
        invalid_inputs.append({**self.validation_inputs(), "allow_deploy": True})
        invalid_inputs.extend([
            {"validation_only": "false", "search_profile": LOCAL_PROFILE},
            {"validation_only": False, "search_profile": None},
            {"validation_only": False, "search_profile": "unknown"},
        ])
        for inputs in invalid_inputs:
            with self.subTest(inputs=inputs):
                with self.assertRaises(ValueError):
                    self.select(inputs)

    def test_full_lowercase_sha_and_checked_out_head_are_bound_together(self):
        malformed = ["", "HEAD", SOURCE_SHA[:12], SOURCE_SHA + "0", SOURCE_SHA.upper(),
                     SOURCE_SHA + "\n", "$(echo-injected)", "g" * 40]
        for value in malformed:
            with self.subTest(field="expected_source_sha", value=value):
                with self.assertRaises(ValueError):
                    self.select({**self.validation_inputs(), "expected_source_sha": value})
        for changed in ({"sha": OTHER_SHA}, {"head_sha": OTHER_SHA},
                        {"sha": SOURCE_SHA.upper()}, {"head_sha": SOURCE_SHA[:12]}):
            for inputs in (self.validation_inputs(), {}):
                with self.subTest(context=changed, inputs=inputs):
                    with self.assertRaises(ValueError):
                        self.select(inputs, **changed)
        with self.assertRaises(ValueError):
            self.select({"validation_only": True, "search_profile": LOCAL_PROFILE})

    def cli_environment(self, inputs_json):
        environment = os.environ.copy()
        environment.update({
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": FEATURE_REF,
            "GITHUB_SHA": SOURCE_SHA,
            "PUBLICATION_CI_INPUTS_JSON": inputs_json,
        })
        return environment

    def run_admission_cli(self, root, inputs_json, **environment_updates):
        report = root / "admission.json"
        github_output = root / "github-output.txt"
        github_output.write_bytes(b"preserved-output=before\n")
        environment = self.cli_environment(inputs_json)
        environment.update(environment_updates)
        completed = subprocess.run(
            [sys.executable, str(Path(profile.__file__).resolve()), "admit",
             "--head-sha", SOURCE_SHA, "--output", str(report),
             "--github-output", str(github_output)],
            cwd=root, env=environment, capture_output=True, text=True, timeout=15,
            check=False,
        )
        return completed, report, github_output

    def test_cli_rejects_forged_inputs_before_any_admission_output(self):
        duplicate = (
            '{"validation_only":false,"validation_only":true,'
            '"search_profile":"' + LOCAL_PROFILE + '",'
            '"expected_source_sha":"' + SOURCE_SHA + '"}'
        )
        cases = [
            (duplicate, {}),
            ("null", {}),
            ("[]", {}),
            ('{"validation_only":NaN}', {}),
            (json.dumps({**self.validation_inputs(), "validation_only": "true"}), {}),
            (json.dumps({**self.validation_inputs(), "unknown": "value"}), {}),
            (json.dumps(self.validation_inputs()), {"GITHUB_REF": "refs/heads/main"}),
            (json.dumps(self.validation_inputs()), {"GITHUB_SHA": OTHER_SHA}),
            (json.dumps({"validation_only": False, "search_profile": DEFAULT_PROFILE,
                         "expected_source_sha": ""}), {}),
            (json.dumps({"validation_only": False, "search_profile": LOCAL_PROFILE,
                         "expected_source_sha": SOURCE_SHA}), {}),
        ]
        for index, (inputs_json, environment) in enumerate(cases):
            with self.subTest(case=index):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    completed, report, github_output = self.run_admission_cli(
                        root, inputs_json, **environment)
                    self.assertNotEqual(completed.returncode, 0)
                    self.assertFalse(report.exists())
                    self.assertEqual(github_output.read_bytes(), b"preserved-output=before\n")
                    self.assertEqual(sorted(path.name for path in root.iterdir()),
                                     ["github-output.txt"])

    def test_cli_records_normal_policy_and_true_validation_without_preparation(self):
        cases = [
            ({}, {"GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/heads/main",
                  "SEARCH_PROFILE": DEFAULT_PROFILE}, LOCAL_PROFILE, False, True),
            ({"validation_only": False, "search_profile": LOCAL_PROFILE,
              "expected_source_sha": ""}, {"GITHUB_REF": "refs/heads/main"},
             LOCAL_PROFILE, False, True),
            (self.validation_inputs(DEFAULT_PROFILE), {}, DEFAULT_PROFILE, True, False),
            (self.validation_inputs(LOCAL_PROFILE), {}, LOCAL_PROFILE, True, False),
        ]
        for inputs, environment, selected, validation_only, writes_allowed in cases:
            with self.subTest(inputs=inputs, environment=environment):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    completed, report, github_output = self.run_admission_cli(
                        root, json.dumps(inputs), **environment)
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    result = json.loads(report.read_text(encoding="utf-8"))
                    self.assertEqual(result["search_profile"], selected)
                    self.assertEqual(result["source_revision"], SOURCE_SHA)
                    self.assertIs(result["validation_only"], validation_only)
                    self.assertIs(result["release_writes_allowed"], writes_allowed)
                    self.assertTrue(github_output.read_bytes().startswith(b"preserved-output=before\n"))
                    self.assertEqual(sorted(path.name for path in root.iterdir()),
                                     ["admission.json", "github-output.txt"])

    def file_digest(self, path):
        raw = path.read_bytes()
        return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    def write_synthetic_profile_binding(self, root, selected):
        # These one-byte opaque packets are deliberately not search transports.
        # They exercise the report's file binding after a separate validation,
        # and establish neither a native decoder PASS nor a whole S artifact PASS.
        site = root / "site"
        assets = site / "assets"
        assets.mkdir(parents=True)
        paths = ["assets/search-records-v7.bin"]
        (assets / "search-records-v7.bin").write_bytes(b"o")
        if selected == LOCAL_PROFILE:
            paths.append("assets/search-records-v7-local.bin")
            (assets / "search-records-v7-local.bin").write_bytes(b"s")
        manifest = {
            "runtime_profile": selected,
            "files": {Path(path).name: self.file_digest(site / path)["sha256"]
                      for path in paths},
        }
        manifest_path = assets / "search-assets.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        bindings = {path: self.file_digest(site / path)
                    for path in ["assets/search-assets.json", *paths]}
        seal = {"revision": SOURCE_SHA, "artifact_files": bindings}
        seal_path = site / "publication-release.json"
        seal_path.write_text(json.dumps(seal), encoding="utf-8")
        return site, paths, manifest_path, manifest, seal_path, seal

    def test_normal_and_true_validation_reports_roundtrip_without_native_claim(self):
        admissions = [
            self.select({}, event_name="push", ref="refs/heads/main"),
            self.select({"validation_only": False, "search_profile": LOCAL_PROFILE,
                         "expected_source_sha": ""}, ref="refs/heads/main"),
            self.select(self.validation_inputs(DEFAULT_PROFILE)),
            self.select(self.validation_inputs()),
        ]
        for admission in admissions:
            selected = admission["search_profile"]
            with self.subTest(profile=selected):
                with tempfile.TemporaryDirectory() as directory:
                    site, paths, manifest_path, _, seal_path, _ = (
                        self.write_synthetic_profile_binding(Path(directory), selected))
                    result = profile.record_profile_artifact(
                        admission, site, {"revision": SOURCE_SHA}, head_sha=SOURCE_SHA)
                    self.assertEqual(result["search_profile"], selected)
                    self.assertEqual(result["source_revision"], SOURCE_SHA)
                    self.assertIs(result["validation_only"], admission["validation_only"])
                    self.assertIs(result["release_writes_allowed"], admission["release_writes_allowed"])
                    self.assertEqual(result["binary_paths"], paths)
                    self.assertEqual(result["search_files"], {
                        path: self.file_digest(site / path)
                        for path in ["assets/search-assets.json", *paths]
                    })
                    self.assertEqual(result["search_files"]["assets/search-assets.json"],
                                     self.file_digest(manifest_path))
                    self.assertEqual(result["publication_release"], self.file_digest(seal_path))
                    self.assertIn("profile-and-seal binding", result["scope"])
                    self.assertIn("separate required whole-artifact validation", result["scope"])
                    self.assertIs(result["production_activation_proof"], False)

    def test_profile_report_rejects_changed_identity_inventory_and_typed_hash_pins(self):
        original_admission = self.select(self.validation_inputs())
        normal_admission = self.select({}, event_name="push", ref="refs/heads/main")
        cases = [
            "selected-profile", "admission-validation-int", "admission-release-int",
            "admission-version-bool", "changed-head", "prepare-revision",
            "missing-bin", "extra-bin", "linked-bin", "binary-hash",
            "seal-hash", "seal-byte-bool", "seal-byte-float", "duplicate-manifest",
            "normal-legacy-admission", "normal-legacy-artifact",
        ]
        for case in cases:
            with self.subTest(case=case):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    site, paths, manifest_path, manifest, seal_path, seal = (
                        self.write_synthetic_profile_binding(root, LOCAL_PROFILE))
                    admission = copy.deepcopy(original_admission)
                    prepared = {"revision": SOURCE_SHA}
                    head_sha = SOURCE_SHA
                    error = None
                    local_packet = site / "assets/search-records-v7-local.bin"
                    if case == "selected-profile":
                        manifest["runtime_profile"] = DEFAULT_PROFILE
                        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                        seal["artifact_files"]["assets/search-assets.json"] = self.file_digest(manifest_path)
                        seal_path.write_text(json.dumps(seal), encoding="utf-8")
                    elif case == "admission-validation-int":
                        admission["validation_only"] = 1
                    elif case == "admission-release-int":
                        admission["release_writes_allowed"] = 0
                    elif case == "admission-version-bool":
                        admission["version"] = True
                    elif case == "changed-head":
                        head_sha = OTHER_SHA
                    elif case == "prepare-revision":
                        prepared["revision"] = OTHER_SHA
                    elif case == "missing-bin":
                        local_packet.unlink()
                    elif case == "extra-bin":
                        (site / "assets/unapproved.bin").write_bytes(b"x")
                    elif case == "linked-bin":
                        outside = root / "same-byte.bin"
                        outside.write_bytes(local_packet.read_bytes())
                        local_packet.unlink()
                        local_packet.symlink_to(outside)
                    elif case == "binary-hash":
                        local_packet.write_bytes(b"changed opaque fixture")
                    elif case == "seal-hash":
                        seal["artifact_files"][paths[0]]["sha256"] = "0" * 64
                        seal_path.write_text(json.dumps(seal), encoding="utf-8")
                    elif case in {"seal-byte-bool", "seal-byte-float"}:
                        # A one-byte fixture distinguishes strict type checking
                        # from Python's True == 1 and 1.0 == 1 equality.
                        seal["artifact_files"][paths[0]]["bytes"] = (
                            True if case == "seal-byte-bool" else 1.0)
                        seal_path.write_text(json.dumps(seal), encoding="utf-8")
                    elif case == "duplicate-manifest":
                        duplicate = ('{"runtime_profile":"' + LOCAL_PROFILE + '",'
                                     '"runtime_profile":"' + LOCAL_PROFILE + '","files":' +
                                     json.dumps(manifest["files"]) + '}')
                        manifest_path.write_text(duplicate, encoding="utf-8")
                        seal["artifact_files"]["assets/search-assets.json"] = self.file_digest(manifest_path)
                        seal_path.write_text(json.dumps(seal), encoding="utf-8")
                    elif case == "normal-legacy-admission":
                        admission = copy.deepcopy(normal_admission)
                        admission["search_profile"] = DEFAULT_PROFILE
                        error = "Changed CI profile admission decision"
                    elif case == "normal-legacy-artifact":
                        admission = copy.deepcopy(normal_admission)
                        manifest["runtime_profile"] = DEFAULT_PROFILE
                        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                        seal["artifact_files"]["assets/search-assets.json"] = self.file_digest(manifest_path)
                        seal_path.write_text(json.dumps(seal), encoding="utf-8")
                        error = "Artifact search profile differs from admitted CI profile"
                    assertion = self.assertRaisesRegex(ValueError, error) if error else self.assertRaises(ValueError)
                    with assertion:
                        profile.record_profile_artifact(
                            admission, site, prepared, head_sha=head_sha)


if __name__ == "__main__":
    unittest.main()

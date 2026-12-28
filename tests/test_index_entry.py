"""Publication entry points select indexed delivery without changing legacy builds."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import prepare_publication as prepare
from scripts import publish_public_site as publisher
from scripts import site_search as search


class IndexedSearchEntryTests(unittest.TestCase):
    def test_publisher_preserves_legacy_calls_and_forwards_explicit_index(self):
        local = ["--search-profile", search.LOCAL_PROFILE]
        for switches, options in [
            ([], {}),
            (["--search-profile", search.DEFAULT_PROFILE], {}),
            (local, {"profile": search.LOCAL_PROFILE}),
            (local + ["--indexed-search"], {"profile": search.LOCAL_PROFILE, "indexed": True}),
        ]:
            with self.subTest(switches=switches), patch.object(search, "build_search") as build:
                publisher.build_public_search(Path("candidate"), publisher.parse_args(switches))
                build.assert_called_once_with(Path("candidate"), **options)

    def test_preparation_cli_forwards_index_choice(self):
        revision = "a" * 40
        report = dict(revision=revision, reviews=0, archive_documents=0, status="candidate")
        with patch.object(prepare, "prepare_candidate", return_value=report) as candidate, redirect_stdout(io.StringIO()):
            result = prepare.main(["--output", "candidate", "--revision", revision,
                                   "--baseline-site", "seed", "--search-profile", search.LOCAL_PROFILE,
                                   "--indexed-search"])
        self.assertEqual(result, 0)
        self.assertEqual(candidate.call_args.kwargs["search_profile"], search.LOCAL_PROFILE)
        self.assertIs(candidate.call_args.kwargs["indexed_search"], True)

    def test_wrong_profile_fails_before_baseline_or_staging(self):
        with patch.object(prepare, "prepare_candidate") as candidate, \
                patch.object(prepare.subprocess, "check_output") as revision, redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                prepare.main(["--output", "candidate", "--indexed-search"])
            self.assertEqual(error.exception.code, 2)
            candidate.assert_not_called()
            revision.assert_not_called()
        for profile, indexed in [(search.DEFAULT_PROFILE, True), (search.LOCAL_PROFILE, 1)]:
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "indexed"):
                prepare.prepare_candidate(Path("candidate"), revision="a" * 40,
                                          search_profile=profile, indexed_search=indexed)

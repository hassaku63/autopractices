"""Site ledger and llms.txt terms detection (ADR 0003, #241)."""

from __future__ import annotations

import json
import re
import unittest
from unittest import mock

import jsonschema

from tests.test_freshness import PAGE, FakeResponse, fetcher_mod, make_fetcher

CLEAN_LLMS = "# Example Docs\n\n> Docs for the Example library.\n\n## Guides\n\n- [Start](https://example.com/start.md)\n"
TERMS_LLMS = ("# Example Docs\n\n> Docs for the Example library.\n\n"
              "Use of this content is subject to our Terms of Use: https://example.com/terms\n\n"
              "## Guides\n\n- [Start](https://example.com/start.md)\n")


def text_response(body: str) -> FakeResponse:
    return FakeResponse(200, body, {"Content-Type": "text/plain; charset=utf-8"})


class LedgerTest(unittest.TestCase):
    def test_ledger_matches_its_schema(self) -> None:
        schema = json.loads((fetcher_mod.ROOT / "schema" / "sites.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(
            {"sites": fetcher_mod.load_sites()})

    def test_hosts_are_unique_and_paths_compile(self) -> None:
        hosts = [s["host"] for s in fetcher_mod.SITES]
        self.assertEqual(len(hosts), len(set(hosts)))
        for site in fetcher_mod.SITES:
            for pattern in site.get("paths", []):
                re.compile(pattern)

    def test_longest_host_wins(self) -> None:
        self.assertEqual(fetcher_mod.site_entry("docs.github.com")["host"], "docs.github.com")
        self.assertEqual(fetcher_mod.site_entry("api.github.com")["host"], "github.com")
        self.assertIsNone(fetcher_mod.site_entry("notgithub.com"))

    def test_fetcher_hard_codes_no_site_rules(self) -> None:
        source = (fetcher_mod.ROOT / "scripts" / "fetcher.py").read_text(encoding="utf-8")
        for site in fetcher_mod.SITES:
            if site["host"] != "aws.amazon.com":  # docs.aws.amazon.com routes to the MCP server
                self.assertNotIn(f'"{site["host"]}"', source, site["host"])


class LlmsTermsTest(unittest.TestCase):
    def test_preamble_without_terms(self) -> None:
        self.assertEqual(fetcher_mod.llms_terms(CLEAN_LLMS), "none")

    def test_preamble_with_terms(self) -> None:
        self.assertRegex(fetcher_mod.llms_terms(TERMS_LLMS), "^[0-9a-f]{64}$")

    def test_lines_after_the_first_section_are_ignored(self) -> None:
        self.assertEqual(fetcher_mod.llms_terms(CLEAN_LLMS + "- [License](https://example.com/license)\n"), "none")


class TermsDetectionTest(unittest.TestCase):
    def test_unrecorded_terms_refuse_the_host(self) -> None:
        f, _ = make_fetcher({"https://example.com/llms.txt": text_response(TERMS_LLMS),
                             "https://example.com/doc": FakeResponse(200, PAGE),
                             "https://other.example/doc": FakeResponse(200, PAGE)})
        result = f.fetch("https://example.com/llms.txt")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertIn(fetcher_mod.TERMS_CHANGED, result.reason)
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "not-fetchable")
        self.assertEqual(f.fetch("https://other.example/doc").outcome, "ok")

    def test_llms_txt_without_terms_passes(self) -> None:
        f, _ = make_fetcher({"https://example.com/llms.txt": text_response(CLEAN_LLMS),
                             "https://example.com/doc": FakeResponse(200, PAGE)})
        self.assertEqual(f.fetch("https://example.com/llms.txt").outcome, "ok")
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")

    def test_recorded_terms_pass(self) -> None:
        sites = [{"host": "example.com", "verdict": "allowed", "reason": "test", "decided": "#241",
                  "llms_txt_terms": fetcher_mod.llms_terms(TERMS_LLMS)}]
        with mock.patch.object(fetcher_mod, "SITES", sites):
            f, _ = make_fetcher({"https://example.com/llms.txt": text_response(TERMS_LLMS),
                                 "https://example.com/doc": FakeResponse(200, PAGE)})
            self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")

    def test_recorded_host_gets_llms_txt_read_first(self) -> None:
        f, opener = make_fetcher({"https://react.dev/llms.txt": text_response(TERMS_LLMS),
                                  "https://react.dev/learn.md": FakeResponse(200, PAGE)})
        result = f.fetch("https://react.dev/learn.md")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertIn(fetcher_mod.TERMS_CHANGED, result.reason)
        self.assertNotIn("https://react.dev/learn.md", [u for u, _ in opener.requests])

    def test_recorded_host_with_unchanged_llms_txt_is_read_once(self) -> None:
        f, opener = make_fetcher({"https://react.dev/llms.txt": text_response(CLEAN_LLMS),
                                  "https://react.dev/learn.md": FakeResponse(200, PAGE),
                                  "https://react.dev/reference.md": FakeResponse(200, PAGE)})
        self.assertEqual(f.fetch("https://react.dev/learn.md").outcome, "ok")
        self.assertEqual(f.fetch("https://react.dev/reference.md").outcome, "ok")
        self.assertEqual([u for u, _ in opener.requests].count("https://react.dev/llms.txt"), 1)


if __name__ == "__main__":
    unittest.main()

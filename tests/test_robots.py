"""Tests for scripts/robots.py and the fetcher's robots.txt handling (RFC 9309; #433, #436). No network access.

Each class follows one section of RFC 9309. The owner's requirement (#436) is that a URL robots.txt disallows is never
treated as allowed, so most cases assert a refusal, and the lenient and ambiguous cases assert that every reading
must allow.
"""

from __future__ import annotations

import http.client
import random
import re
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import fetcher as fetcher_mod  # noqa: E402
import robots as robots_mod  # noqa: E402
from protego import Protego  # noqa: E402
from tests.test_freshness import PAGE, FakeOpener, FakeResponse, make_fetcher  # noqa: E402

TOKEN = "foobot"


def allows(robots: str | bytes, path: str, token: str = TOKEN) -> bool:
    return robots_mod.Robots.parse(robots, token).allows("https://example.com" + path)


# RFC 9309 section 5.1, verbatim.
EXAMPLE_5_1 = """User-Agent: *
Disallow: *.gif$
Disallow: /example/
Allow: /publications/

User-Agent: foobot
Disallow:/
Allow:/example/page.html
Allow:/example/allowed.gif

User-Agent: barbot
User-Agent: bazbot
Disallow: /example/page.html

User-Agent: quxbot

EOF
"""


class ExamplesTest(unittest.TestCase):
    """RFC 9309 section 5."""

    def test_simple_example_star_group(self) -> None:
        for path in ("/a.gif", "/x/y/z.gif", "/example/", "/example/page.html"):
            self.assertFalse(allows(EXAMPLE_5_1, path, "otherbot"), path)
        for path in ("/publications/x", "/a.gif.html", "/"):
            self.assertTrue(allows(EXAMPLE_5_1, path, "otherbot"), path)

    def test_simple_example_foobot(self) -> None:
        self.assertTrue(allows(EXAMPLE_5_1, "/example/page.html"))
        self.assertTrue(allows(EXAMPLE_5_1, "/example/allowed.gif"))
        for path in ("/", "/example/", "/example/other.html", "/publications/x", "/a.gif"):
            self.assertFalse(allows(EXAMPLE_5_1, path), path)

    def test_simple_example_barbot_and_bazbot(self) -> None:
        for token in ("barbot", "bazbot"):
            self.assertFalse(allows(EXAMPLE_5_1, "/example/page.html", token))
            self.assertFalse(allows(EXAMPLE_5_1, "/example/page.html.bak", token))
            self.assertTrue(allows(EXAMPLE_5_1, "/example/other.html", token))
            self.assertTrue(allows(EXAMPLE_5_1, "/a.gif", token))

    def test_simple_example_quxbot_empty_last_group(self) -> None:
        for path in ("/", "/example/page.html", "/a.gif"):
            self.assertTrue(allows(EXAMPLE_5_1, path, "quxbot"), path)

    def test_longest_match(self) -> None:
        robots = "User-Agent: foobot\nAllow: /example/page/\nDisallow: /example/page/disallowed.gif\n"
        self.assertFalse(allows(robots, "/example/page/disallowed.gif"))
        self.assertTrue(allows(robots, "/example/page/other.gif"))


class GroupsTest(unittest.TestCase):
    """RFC 9309 2.1 and 2.2.1."""

    def test_group_ends_at_next_user_agent_line(self) -> None:
        robots = "User-agent: foobot\nDisallow: /a\nUser-agent: other\nDisallow: /b\n"
        self.assertFalse(allows(robots, "/a"))
        self.assertTrue(allows(robots, "/b"))

    def test_several_user_agent_lines_form_one_group(self) -> None:
        robots = "User-agent: other\nUser-agent: foobot\nDisallow: /a\n"
        self.assertFalse(allows(robots, "/a"))

    def test_blank_lines_do_not_end_a_group(self) -> None:
        self.assertFalse(allows("User-agent: foobot\n\nDisallow: /a\n", "/a"))
        self.assertFalse(allows("User-agent: other\n\nUser-agent: foobot\n\nDisallow: /a\n", "/a"))

    def test_groups_for_the_same_token_are_merged(self) -> None:
        # Figure 2.
        robots = "user-agent: ExampleBot\ndisallow: /foo\ndisallow: /bar\n\nuser-agent: ExampleBot\ndisallow: /baz\n"
        for path in ("/foo", "/bar", "/baz"):
            self.assertFalse(allows(robots, path, "examplebot"), path)

    def test_star_group_when_no_group_matches(self) -> None:
        # Figure 3.
        robots = "user-agent: *\ndisallow: /foo\ndisallow: /bar\n\nuser-agent: BazBot\ndisallow: /baz\n"
        self.assertFalse(allows(robots, "/foo", "examplebot"))
        self.assertFalse(allows(robots, "/bar", "examplebot"))
        self.assertTrue(allows(robots, "/baz", "examplebot"))

    def test_star_groups_are_merged_too(self) -> None:
        robots = "User-agent: *\nDisallow: /a\n\nUser-agent: other\nDisallow: /\n\nUser-agent: *\nDisallow: /b\n"
        self.assertFalse(allows(robots, "/a"))
        self.assertFalse(allows(robots, "/b"))
        self.assertTrue(allows(robots, "/c"))

    def test_own_group_replaces_star(self) -> None:
        robots = "User-agent: *\nDisallow: /\n\nUser-agent: foobot\nDisallow: /private\n"
        self.assertTrue(allows(robots, "/public"))
        self.assertFalse(allows(robots, "/private"))

    def test_no_matching_group_and_no_star_allows(self) -> None:
        self.assertTrue(allows("User-agent: other\nDisallow: /\n", "/x"))
        self.assertTrue(allows("", "/x"))
        self.assertTrue(allows("# only a comment\n", "/x"))

    def test_token_match_is_case_insensitive(self) -> None:
        self.assertFalse(allows("User-agent: FooBot\nDisallow: /\n", "/x"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /\n", "/x", "FOOBOT"))

    def test_token_is_not_matched_as_a_substring(self) -> None:
        # "foo" is not foobot's product token, so foobot obeys the * group, which is stricter here.
        self.assertFalse(allows("User-agent: foo\nAllow: /\n\nUser-agent: *\nDisallow: /\n", "/x"))


class SyntaxTest(unittest.TestCase):
    """RFC 9309 2.2 (formal syntax)."""

    def test_whitespace_around_the_colon_is_optional(self) -> None:
        for robots in ("User-agent:foobot\nDisallow:/a\n", "User-agent : foobot\nDisallow : /a\n",
                       "  User-agent:\tfoobot\n\tDisallow:\t/a  \n"):
            self.assertFalse(allows(robots, "/a"), robots)

    def test_record_names_are_case_insensitive(self) -> None:
        self.assertFalse(allows("USER-AGENT: foobot\nDISALLOW: /a\n", "/a"))
        self.assertFalse(allows("user-Agent: foobot\ndisAllow: /a\n", "/a"))

    def test_comments(self) -> None:
        robots = "# comment\nUser-agent: foobot # trailing\nDisallow: /a # trailing\n# Disallow: /b\n"
        self.assertFalse(allows(robots, "/a"))
        self.assertTrue(allows(robots, "/b"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a#b\n", "/a"))

    def test_line_endings(self) -> None:
        for newline in ("\n", "\r\n", "\r"):
            robots = newline.join(["User-agent: foobot", "Disallow: /a", "Allow: /a/b", ""])
            self.assertFalse(allows(robots, "/a/x"), repr(newline))
            self.assertTrue(allows(robots, "/a/b"), repr(newline))

    def test_empty_rule_matches_nothing(self) -> None:
        self.assertTrue(allows("User-agent: foobot\nDisallow:\n", "/a"))
        self.assertFalse(allows("User-agent: foobot\nAllow:\nDisallow: /a\n", "/a"))

    def test_unparseable_lines_are_skipped(self) -> None:
        # RFC 9309 2.3.1.5: parse each line and use the parseable rules.
        robots = "<html>\nnot a record\nUser-agent: foobot\n\x00\x01\nDisallow: /a\n"
        self.assertFalse(allows(robots, "/a"))


class MatchingTest(unittest.TestCase):
    """RFC 9309 2.2.2."""

    def test_match_starts_at_the_first_octet(self) -> None:
        self.assertTrue(allows("User-agent: foobot\nDisallow: /b\n", "/ab"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /b\n", "/bc"))

    def test_most_specific_match_wins(self) -> None:
        robots = "User-agent: foobot\nDisallow: /\nAllow: /docs/\nDisallow: /docs/private\n"
        self.assertTrue(allows(robots, "/docs/a"))
        self.assertFalse(allows(robots, "/other"))
        self.assertFalse(allows(robots, "/docs/private/a"))

    def test_rule_order_does_not_matter(self) -> None:
        self.assertTrue(allows("User-agent: foobot\nAllow: /docs/\nDisallow: /\n", "/docs/a"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /docs/private\nAllow: /docs/\n", "/docs/private"))

    def test_allow_wins_between_equivalent_rules(self) -> None:
        self.assertTrue(allows("User-agent: foobot\nDisallow: /page\nAllow: /page\n", "/page"))
        self.assertTrue(allows("User-agent: foobot\nDisallow: /p%61ge\nAllow: /page\n", "/page"))

    def test_equal_length_rules_that_are_not_equivalent_refuse(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nAllow: /a*\nDisallow: /ab\n", "/abc"))
        self.assertFalse(allows("User-agent: foobot\nAllow: /ab\nDisallow: /a*\n", "/abc"))

    def test_no_match_allows(self) -> None:
        self.assertTrue(allows("User-agent: foobot\nDisallow: /a\n", "/b"))

    def test_robots_txt_is_implicitly_allowed(self) -> None:
        self.assertTrue(allows("User-agent: foobot\nDisallow: /\n", "/robots.txt"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /\n", "/robots.txt.bak"))

    def test_query_is_part_of_the_path(self) -> None:
        robots = "User-agent: foobot\nDisallow: /search?q=\nDisallow: /TR/?\n"
        self.assertFalse(allows(robots, "/search?q=x"))
        self.assertTrue(allows(robots, "/search"))
        self.assertTrue(allows(robots, "/TR/trace-context/"))
        self.assertFalse(allows(robots, "/TR/?a=1"))
        self.assertFalse(allows(robots, "/TR/?"))

    def test_fragment_is_not_part_of_the_path(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a$\n", "/a#section"))

    def test_percent_encoding_figure_4(self) -> None:
        cases = [
            ("/foo/bar?baz=quz", "/foo/bar?baz=quz"),
            ("/foo/bar?baz=https://foo.bar", "/foo/bar?baz=https%3A%2F%2Ffoo.bar"),
            ("/foo/bar?baz=https%3A%2F%2Ffoo.bar", "/foo/bar?baz=https://foo.bar"),
            ("/foo/bar/ツ", "/foo/bar/%E3%83%84"),
            ("/foo/bar/%E3%83%84", "/foo/bar/ツ"),
            ("/foo/bar/%e3%83%84", "/foo/bar/%E3%83%84"),
            ("/foo/bar/%62%61%7A", "/foo/bar/baz"),
            ("/foo/bar/baz", "/foo/bar/%62%61%7A"),
        ]
        for rule, path in cases:
            self.assertFalse(allows(f"User-agent: foobot\nDisallow: {rule}\n", path), (rule, path))

    def test_encoded_slash_in_either_place(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a%2Fb\n", "/a/b"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a/b\n", "/a%2fb"))

    def test_case_is_matched_both_ways(self) -> None:
        # RFC 9309 2.2.2 says matching SHOULD be case-sensitive; the case-insensitive reading also refuses (#436).
        self.assertFalse(allows("User-agent: foobot\nDisallow: /Private\n", "/private"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /private\n", "/PRIVATE/x"))


class SpecialCharactersTest(unittest.TestCase):
    """RFC 9309 2.2.3."""

    def test_star(self) -> None:
        robots = "User-agent: foobot\nDisallow: /this/*/exactly\n"
        self.assertFalse(allows(robots, "/this/a/b/exactly"))
        self.assertFalse(allows(robots, "/this//exactly/more"))
        self.assertTrue(allows(robots, "/this/exactly"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: *.gif$\n", "/a/b.gif"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a**b\n", "/a-b"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: *\n", "/any"))

    def test_dollar_ends_the_match(self) -> None:
        robots = "User-agent: foobot\nDisallow: /this/path/exactly$\n"
        self.assertFalse(allows(robots, "/this/path/exactly"))
        self.assertTrue(allows(robots, "/this/path/exactly/more"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a*b*c$\n", "/a-b-b-c"))
        self.assertTrue(allows("User-agent: foobot\nDisallow: /a*bc$\n", "/abc-d"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /ab*b$\n", "/ab/b"))
        self.assertTrue(allows("User-agent: foobot\nDisallow: /ab*b$\n", "/ab"))

    def test_dollar_is_also_read_as_a_literal(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nDisallow: /price$\n", "/price$list"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /a$b\n", "/a$b"))

    def test_percent_encoded_special_characters_figure_6(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nDisallow: /path/file-with-a-%2A.html\n",
                                "/path/file-with-a-*.html"))
        self.assertFalse(allows("User-agent: foobot\nDisallow: /path/foo-%24\n", "/path/foo-$"))
        self.assertTrue(allows("User-agent: foobot\nDisallow: /path/file-with-a-%2A.html\n",
                               "/path/file-with-a-b.html"))

    def test_hostile_pattern_is_fast(self) -> None:
        robots = "User-agent: foobot\nDisallow: /" + "*a" * 50 + "*b\n"
        start = time.monotonic()
        self.assertTrue(robots_mod.Robots.parse(robots, TOKEN).allows_by_own_rules("https://e.com/" + "a" * 2000))
        self.assertLess(time.monotonic() - start, 2)


class OtherRecordsTest(unittest.TestCase):
    """RFC 9309 2.2.4."""

    def test_sitemap_does_not_end_a_group(self) -> None:
        robots = "User-agent: other\nSitemap: https://example.com/s.xml\nUser-agent: foobot\nDisallow: /a\n"
        self.assertFalse(allows(robots, "/a"))
        self.assertFalse(allows(robots, "/a", "other"))
        robots = "User-agent: foobot\nDisallow: /a\nSitemap: https://example.com/s.xml\nDisallow: /b\n"
        self.assertFalse(allows(robots, "/b"))

    def test_unknown_records_do_not_end_a_group(self) -> None:
        robots = "User-agent: foobot\nCrawl-delay: 10\nHost: example.com\nDisallow: /a\n"
        self.assertFalse(allows(robots, "/a"))

    def test_misspelled_records(self) -> None:
        for name in ("Dissallow", "Disalow", "dissalow", "Diasllow", "disallaw"):
            self.assertFalse(allows(f"User-agent: foobot\n{name}: /a\n", "/a"), name)
        for name in ("Useragent", "User agent"):
            self.assertFalse(allows(f"{name}: foobot\nDisallow: /a\n", "/a"), name)


class LenientReadingsTest(unittest.TestCase):
    """Readings beyond the strict syntax: each one can only add refusals (#436)."""

    def test_missing_colon(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nDisallow /a\n", "/a"))
        self.assertFalse(allows("User-agent foobot\nDisallow: /a\n", "/a"))

    def test_misspelled_user_agent_line_does_not_unlock_another_group(self) -> None:
        robots = "User-agent: *\nDisallow: /\nUser-agent foobot\nAllow: /\n"
        self.assertFalse(allows(robots, "/x", "otherbot"))

    def test_product_token_with_version(self) -> None:
        self.assertFalse(allows("User-agent: foobot/1.0\nDisallow: /a\n", "/a"))
        self.assertFalse(allows("User-agent: FooBot (+https://example.com)\nDisallow: /a\n", "/a"))

    def test_star_group_still_counts_when_own_group_is_written_with_a_version(self) -> None:
        robots = "User-agent: foobot/1.0\nAllow: /\n\nUser-agent: *\nDisallow: /\n"
        self.assertFalse(allows(robots, "/a"))

    def test_rule_without_leading_slash(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nDisallow: private\n", "/private/x"))

    def test_rule_written_as_an_absolute_url(self) -> None:
        robots = "User-agent: foobot\nDisallow: https://example.com/private\n"
        self.assertFalse(allows(robots, "/private"))
        self.assertFalse(allows(robots, "/https://example.com/private"))

    def test_rules_before_the_first_group(self) -> None:
        self.assertFalse(allows("Disallow: /private\nUser-agent: *\nAllow: /x\n", "/private"))
        self.assertTrue(allows("Disallow: /private\nUser-agent: *\nAllow: /x\n", "/y"))

    def test_wildcard_user_agent(self) -> None:
        self.assertFalse(allows("User-agent: foo*\nDisallow: /a\n", "/a"))
        self.assertFalse(allows("User-agent: *bot\nDisallow: /a\n", "/a"))

    def test_leniency_never_widens_an_allow_rule(self) -> None:
        # Found by the differential test: "Allow: a" must not be read as "Allow: /a", nor be taken from before the
        # first group.
        self.assertFalse(allows("User-agent: FooBot\rUseragent: FooBot\rDissallow: /\rAllow: a\r\n", "/a"))
        self.assertFalse(allows("Allow: /\nUser-agent: foobot\nDisallow: /\n", "/a"))

    def test_any_one_loosely_matching_group_may_apply(self) -> None:
        # Found by the differential test: a parser that picks the best single group reads "foo*" alone here.
        robots = "User-agent: foo*\nDisallow: *\n\nUser-agent: foobot/1.0\nAllow: *a\n"
        self.assertFalse(allows(robots, "/a"))

    def test_other_line_breaks(self) -> None:
        self.assertFalse(allows("User-agent: foobot\nAllow: /a Disallow: /b\n", "/b"))


class EncodingTest(unittest.TestCase):
    """RFC 9309 2.3 (UTF-8) and 2.2.2 (bridging encoding mismatches)."""

    def test_byte_order_mark(self) -> None:
        self.assertFalse(allows(b"\xef\xbb\xbfUser-agent: *\nDisallow: /private\n", "/private"))
        self.assertFalse(allows("﻿User-agent: *\nDisallow: /private\n", "/private"))

    def test_latin_1_robots_txt(self) -> None:
        robots = b"User-agent: foobot\nDisallow: /caf\xe9\n"
        self.assertFalse(allows(robots, "/caf%C3%A9"))
        self.assertFalse(allows(robots, "/café"))

    def test_invalid_utf8_does_not_break_other_rules(self) -> None:
        self.assertFalse(allows(b"User-agent: foobot\nDisallow: /\xff\xfe\nDisallow: /a\n", "/a"))


class SecondParserTest(unittest.TestCase):
    """The fetcher also asks Protego, and refuses when it refuses."""

    def test_second_parser_can_refuse(self) -> None:
        class Refusing:
            def can_fetch(self, url: str, user_agent: str) -> bool:
                return False

        robots = robots_mod.Robots.parse("User-agent: *\nAllow: /\n", TOKEN)
        self.assertTrue(robots.allows("https://example.com/a"))
        robots.protego = Refusing()
        self.assertTrue(robots.allows_by_own_rules("https://example.com/a"))
        self.assertFalse(robots.allows("https://example.com/a"))

    def test_unreadable_by_second_parser_refuses(self) -> None:
        original = robots_mod.Protego.parse
        robots_mod.Protego.parse = classmethod(lambda cls, content: (_ for _ in ()).throw(ValueError("x")))
        try:
            self.assertFalse(allows("User-agent: *\nAllow: /\n", "/a"))
        finally:
            robots_mod.Protego.parse = original


class ContentSignalTest(unittest.TestCase):
    def test_no_in_any_reading_wins(self) -> None:
        robots = robots_mod.Robots.parse("User-agent: foobot/1.0\nContent-Signal: ai-input=no\n\n"
                                         "User-agent: *\nContent-Signal: ai-input=yes\n", TOKEN)
        self.assertEqual(robots.signals.get("ai-input"), "no")

    def test_signal_does_not_end_the_user_agent_lines(self) -> None:
        robots = robots_mod.Robots.parse("User-agent: other\nContent-Signal: ai-input=no\nUser-agent: foobot\n"
                                         "Disallow: /a\n", TOKEN)
        self.assertEqual(robots.signals.get("ai-input"), "no")
        self.assertFalse(robots.allows("https://example.com/a"))


def _regex_oracle(pattern: str, target: str) -> bool:
    """RFC 9309 2.2.3 pattern matching by regular expression, independent of match_pattern (small inputs only)."""
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    regex = "".join(".*" if c == "*" else re.escape(c) for c in body) + (r"\Z" if anchored else "")
    return re.match(regex, target, re.S) is not None


class DifferentialTest(unittest.TestCase):
    """Generated cases compared with independent implementations."""

    def test_match_pattern_agrees_with_a_regex_oracle(self) -> None:
        rng = random.Random(9309)
        for _ in range(20000):
            pattern = "/" + "".join(rng.choice("ab/*") for _ in range(rng.randint(0, 6))) + rng.choice(["", "$"])
            target = "/" + "".join(rng.choice("ab/") for _ in range(rng.randint(0, 8)))
            anchored = pattern.endswith("$")
            parts = tuple((pattern[:-1] if anchored else pattern).split("*"))
            self.assertEqual(robots_mod.match_pattern(parts, anchored, target), _regex_oracle(pattern, target),
                             (pattern, target))

    def test_every_refusal_by_protego_is_a_refusal_by_our_readings(self) -> None:
        # A wide generator: misspelled and colon-less records, wildcard user agents, encodings, "$", line endings, a
        # byte-order mark, rules before the first group. 230,000 cases with other seeds also found no miss (#436).
        rng = random.Random(436)
        alphabet = ["a", "b", "/", "*", "%61", "%2F", "%2f", "?", "=", "\u30c4", "%E3%83%84", "A", "$", "%24", "%2A",
                    " ", ":", "index.html", "#", "\t"]
        agents = ["foobot", "FooBot", "*", "other", "foobot/1.0", "foo*", "foobot-x", " foobot "]
        keys = ["Allow:", "Disallow:", "allow :", "DISALLOW:", "Disallow", "Allow", "Dissallow:", "disalow",
                "Useragent:", "User agent", "Sitemap:", "Crawl-delay:", "Host:"]
        for _ in range(4000):
            lines = [f"Disallow: /{rng.choice('ab')}"] if rng.random() < 0.2 else []
            for _ in range(rng.randint(1, 3)):
                lines.extend(f"{rng.choice(['User-agent:', 'user-agent :', 'User-agent', 'Useragent:'])} "
                             f"{rng.choice(agents)}" for _ in range(rng.randint(1, 2)))
                for _ in range(rng.randint(0, 4)):
                    value = rng.choice(["/", "", "*", "a"]) + "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
                    lines.append(f"{rng.choice(keys)} {value}")
                if rng.random() < 0.2:
                    lines.append("")
            text = rng.choice(["\n", "\r\n", "\r"]).join(lines) + "\n"
            if rng.random() < 0.1:
                text = "\ufeff" + text
            robots = robots_mod.Robots.parse(text, TOKEN)
            protego = Protego.parse(text.removeprefix("\ufeff"))
            for _ in range(6):
                path = "/" + "".join(rng.choice(alphabet[:15]) for _ in range(rng.randint(0, 6)))
                url = "https://example.com" + path
                if not protego.can_fetch(url, TOKEN):
                    self.assertFalse(robots.allows_by_own_rules(url), (text, path))

class FetcherRobotsTest(unittest.TestCase):
    """RFC 9309 2.3 to 2.5, through the fetcher."""

    def fetch(self, routes: dict[str, FakeResponse], url: str = "https://example.com/doc") -> str:
        routes.setdefault(url, FakeResponse(200, PAGE))
        f, _ = make_fetcher(routes)
        return f.fetch(url).outcome

    def test_success_rules_are_followed(self) -> None:
        robots = FakeResponse(200, "User-agent: *\nDisallow: /doc\n")
        self.assertEqual(self.fetch({"https://example.com/robots.txt": robots}), "not-fetchable")

    def test_redirects_up_to_five_are_followed_in_the_initial_context(self) -> None:
        routes = {f"https://example.com/r{i}": FakeResponse(301, "", {"Location": f"https://example.com/r{i + 1}"})
                  for i in range(1, 5)}
        routes["https://example.com/robots.txt"] = FakeResponse(301, "", {"Location": "https://example.com/r1"})
        routes["https://example.com/r5"] = FakeResponse(301, "", {"Location": "https://other.example/robots.txt"})
        routes["https://other.example/robots.txt"] = FakeResponse(200, "User-agent: *\nDisallow: /doc\n")
        self.assertEqual(self.fetch(routes), "not-fetchable")

    def test_more_than_five_redirects_refuse(self) -> None:
        routes = {f"https://example.com/r{i}": FakeResponse(301, "", {"Location": f"https://example.com/r{i + 1}"})
                  for i in range(1, 10)}
        routes["https://example.com/robots.txt"] = FakeResponse(301, "", {"Location": "https://example.com/r1"})
        self.assertEqual(self.fetch(routes), "not-fetchable")

    def test_redirect_without_location_refuses(self) -> None:
        self.assertEqual(self.fetch({"https://example.com/robots.txt": FakeResponse(302)}), "not-fetchable")

    def test_unavailable_allows(self) -> None:
        for status in (400, 404, 410):
            self.assertEqual(self.fetch({"https://example.com/robots.txt": FakeResponse(status)}), "ok", status)

    def test_refusing_statuses_refuse(self) -> None:
        for status in (401, 403, 407, 429):
            self.assertEqual(self.fetch({"https://example.com/robots.txt": FakeResponse(status)}), "not-fetchable",
                             status)

    def test_unreachable_refuses(self) -> None:
        for status in (500, 502, 503, 504):
            self.assertEqual(self.fetch({"https://example.com/robots.txt": FakeResponse(status)}), "not-fetchable",
                             status)

    def test_any_read_failure_refuses(self) -> None:
        class Failing(FakeOpener):
            def open(self, request, timeout=None):
                if request.full_url.endswith("/robots.txt"):
                    raise http.client.IncompleteRead(b"partial")
                return super().open(request, timeout)

        f = fetcher_mod.Fetcher(opener=Failing({"https://example.com/doc": FakeResponse(200, PAGE)}),
                                sleep=lambda s: None)
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "not-fetchable")

    def test_byte_order_mark_through_the_fetcher(self) -> None:
        robots = FakeResponse(200, "﻿User-agent: *\nDisallow: /doc\n")
        self.assertEqual(self.fetch({"https://example.com/robots.txt": robots}), "not-fetchable")

    def test_cache_is_used_for_at_most_24_hours(self) -> None:
        now = [0.0]
        opener = FakeOpener({"https://example.com/robots.txt": FakeResponse(200, "User-agent: *\nAllow: /\n"),
                             "https://example.com/doc": FakeResponse(200, PAGE)})
        f = fetcher_mod.Fetcher(opener=opener, sleep=lambda s: None, clock=lambda: now[0])
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")
        opener.routes["https://example.com/robots.txt"] = FakeResponse(200, "User-agent: *\nDisallow: /\n")
        now[0] += fetcher_mod.ROBOTS_CACHE_SECONDS - 1
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")
        now[0] += 2
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "not-fetchable")

    def test_parsing_limit_is_at_least_500_kib(self) -> None:
        self.assertGreaterEqual(fetcher_mod.ROBOTS_MAX_BYTES, 500 * 1024)
        padding = "# " + "x" * 1000 + "\n"
        robots = "User-agent: *\n" + padding * 600 + "Disallow: /doc\n"
        self.assertEqual(self.fetch({"https://example.com/robots.txt": FakeResponse(200, robots)}), "not-fetchable")

    def test_larger_than_the_limit_refuses(self) -> None:
        original = fetcher_mod.ROBOTS_MAX_BYTES
        fetcher_mod.ROBOTS_MAX_BYTES = 20
        try:
            robots = FakeResponse(200, "User-agent: *\nAllow: /\n# padding\n")
            self.assertEqual(self.fetch({"https://example.com/robots.txt": robots}), "not-fetchable")
        finally:
            fetcher_mod.ROBOTS_MAX_BYTES = original


if __name__ == "__main__":
    unittest.main()

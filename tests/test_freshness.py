"""Tests for scripts/fetcher.py and scripts/freshness.py. No network access."""

from __future__ import annotations

import contextlib
import datetime as dt
import email.message
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import fetcher as fetcher_mod  # noqa: E402
import freshness  # noqa: E402
from tests.test_validate import VALID_META, make_root, write_item  # noqa: E402

TODAY = dt.date(2026, 12, 5)


class FakeResponse:
    def __init__(self, status: int, body: str = "", headers: dict[str, str] | None = None):
        self.status = status
        self._body = body.encode()
        self.headers = email.message.Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"
        for key, value in (headers or {}).items():
            self.headers[key] = value

    def getcode(self) -> int:
        return self.status

    def read(self, limit: int = -1) -> bytes:
        return self._body


class FakeOpener:
    """Maps URL -> FakeResponse. Records requests."""

    def __init__(self, routes: dict[str, FakeResponse]):
        self.routes = routes
        self.requests: list[tuple[str, dict]] = []

    def open(self, request, timeout=None):
        self.requests.append((request.full_url, dict(request.header_items())))
        return self.routes.get(request.full_url, FakeResponse(404))


def make_fetcher(routes: dict[str, FakeResponse]) -> tuple[fetcher_mod.Fetcher, FakeOpener]:
    opener = FakeOpener(routes)
    return fetcher_mod.Fetcher(opener=opener, sleep=lambda s: None), opener


PAGE = "<html><body><p>Always do the <b>safe</b> thing.</p><script>var x='ignored';</script></body></html>"


def minimal_pdf(text: str) -> str:
    """A one-page PDF whose content stream shows `text`, with a correct cross-reference table."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
               f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = "%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    return out + f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
MARKDOWN_PAGE = "# Guide\n\n```vue-html\n<div>{{ msg }}</div>\n```\n\nDo not render a `<script>` tag.\n\nNever mount Vue on such nodes.\n"


class FakeMcp:
    """Stands in for the AWS Documentation MCP server: returns a canned answer or raises."""

    def __init__(self, answer: str | Exception):
        self.answer, self.calls = answer, []

    def call_tool(self, name: str, arguments: dict) -> str:
        self.calls.append((name, arguments))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


AWS_URL = "https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.md"


class AwsDocsChannelTest(unittest.TestCase):
    def fetch(self, answer):
        opener = FakeOpener({})
        mcp = FakeMcp(answer)
        result = fetcher_mod.Fetcher(opener=opener, sleep=lambda s: None, aws_docs=mcp).fetch(AWS_URL)
        self.assertEqual(opener.requests, [], "AWS documentation must not be fetched directly, robots.txt included")
        return result, mcp

    def test_page_is_read_through_the_mcp_server(self) -> None:
        result, mcp = self.fetch(f"AWS Documentation from {AWS_URL}:\n\n# Drift\n\nUsers can change resources.")
        self.assertEqual(result.outcome, "ok")
        self.assertEqual(result.text, "# Drift\n\nUsers can change resources.")
        self.assertFalse(result.permanently_moved)
        self.assertEqual(mcp.calls[0][0], "read_documentation")
        self.assertEqual(mcp.calls[0][1]["url"], AWS_URL)

    def test_substituted_page_is_reported_as_moved(self) -> None:
        served = "https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/detect-drift.md"
        result, _ = self.fetch(f"<e>Requested {AWS_URL}; served {served}.</e>\n\nAWS Documentation from {served}:\n\nText")
        self.assertEqual((result.outcome, result.final_url, result.text), ("ok", served, "Text"))
        self.assertTrue(result.permanently_moved)

    def test_missing_page_is_broken(self) -> None:
        index = "https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/"
        result, _ = self.fetch(fetcher_mod.ChannelError(
            f"Error executing tool read_documentation: Requested {AWS_URL}; served {index}. {index} could not be read"))
        self.assertEqual((result.outcome, result.final_url), ("broken", index))
        result, _ = self.fetch(fetcher_mod.ChannelError(f"Failed to fetch {AWS_URL} - status code 404."))
        self.assertEqual((result.outcome, result.status), ("broken", 404))

    def test_other_failures_are_errors(self) -> None:
        result, _ = self.fetch(fetcher_mod.ChannelError("the MCP server exited"))
        self.assertEqual(result.outcome, "error")
        result, _ = self.fetch(f"AWS Documentation from {AWS_URL}:\n\nText\n\n<e>Content truncated. Call again.</e>")
        self.assertEqual(result.outcome, "error")

    def test_stdio_client_speaks_json_rpc(self) -> None:
        server = """
import json, sys
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    if msg["method"] == "initialize":
        result = {"protocolVersion": msg["params"]["protocolVersion"], "capabilities": {}, "serverInfo": {"name": "fake"}}
    elif msg["params"]["arguments"].get("fail"):
        result = {"isError": True, "content": [{"type": "text", "text": "boom"}]}
    else:
        print(json.dumps({"jsonrpc": "2.0", "method": "notifications/message", "params": {}}), flush=True)
        result = {"content": [{"type": "text", "text": "hello " + msg["params"]["name"]}]}
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}), flush=True)
"""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "server.py"
            script.write_text(server)
            client = fetcher_mod.McpStdioClient([sys.executable, "-I", str(script)], timeout=10)
            try:
                self.assertEqual(client.call_tool("read_documentation", {}), "hello read_documentation")
                with self.assertRaises(fetcher_mod.ChannelError):
                    client.call_tool("read_documentation", {"fail": True})
            finally:
                client.close()
        missing = fetcher_mod.McpStdioClient([str(Path(tmp) / "no-such-server")], timeout=1)
        with self.assertRaises(fetcher_mod.ChannelError):
            missing.call_tool("x", {})

    def test_server_identifies_the_fetcher(self) -> None:
        client = fetcher_mod.aws_docs_client()
        self.assertEqual(client._env["MCP_USER_AGENT"], fetcher_mod.USER_AGENT)
        self.assertIn("--locked", client._command)

    def test_session_config_matches_the_fetcher(self) -> None:
        import json
        server = json.loads((fetcher_mod.ROOT / ".mcp.json").read_text())["mcpServers"]["aws-docs"]
        self.assertEqual(server["args"], fetcher_mod.AWS_DOCS_COMMAND[1:])
        self.assertEqual(server["env"]["MCP_USER_AGENT"], fetcher_mod.USER_AGENT)


class FetcherTest(unittest.TestCase):
    def test_site_rules_refuse_before_any_request(self) -> None:
        f, opener = make_fetcher({})
        for url in ("https://github.com/actions/checkout", "https://raw.githubusercontent.com/a/b/main/README.md",
                    "https://rhysd.github.io/actionlint/", "https://docs.github.com/en/actions",
                    "https://github.blog/changelog/2026-01-01-x/", "https://docs.docker.com/reference/dockerfile/",
                    "https://docs.npmjs.com/cli/v11/configuring-npm/package-json",
                    "https://aws.amazon.com/blogs/security/feed/", "https://www.docker.com/legal/",
                    "https://code.claude.com/docs/en/memory.md", "https://www.anthropic.com/engineering/x",
                    "https://learn.chatgpt.com/docs/x.md", "https://openai.com/index/x/",
                    "https://learn.microsoft.com/en-us/x", "https://www.typescriptlang.org/tsconfig/",
                    "https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/",
                    "https://arxiv.org/abs/2501.00001", "https://trivy.dev/docs/latest/"):
            result = f.fetch(url)
            self.assertEqual(result.outcome, "not-fetchable", url)
            self.assertTrue(result.reason.startswith(fetcher_mod.SITE_POLICY), url)
        self.assertEqual(opener.requests, [])
        for url in ("https://docs.github.com/api/article/body?pathname=/en/actions", "https://docs.github.com/llms.txt",
                    "https://blog.github.com/changelog/feed/", "https://go.dev/doc/go1.25",
                    "https://devblogs.microsoft.com/typescript/feed/", "https://notanthropic.com/x",
                    "https://docs.docker.com/reference/dockerfile.md", "https://docs.docker.com/llms-full.txt"):
            self.assertIsNone(fetcher_mod.site_refusal(url), url)
        # docs.aws.amazon.com is never fetched directly, only through the AWS Documentation MCP server.
        self.assertIsNotNone(fetcher_mod.site_refusal("https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/llms.txt"))

    def test_robots_txt_redirect_is_followed(self) -> None:
        routes = {"https://example.com/robots.txt": FakeResponse(301, "", {"Location": "https://www.example.com/robots.txt"}),
                  "https://www.example.com/robots.txt": FakeResponse(200, "User-agent: *\nDisallow: /private\n", {"Content-Type": "text/plain"}),
                  "https://example.com/doc": FakeResponse(200, PAGE)}
        f, _ = make_fetcher(routes)
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")
        self.assertEqual(f.fetch("https://example.com/private/x").outcome, "not-fetchable")

    def test_site_rules_apply_after_a_redirect(self) -> None:
        f, _ = make_fetcher({"https://example.com/moved": FakeResponse(301, "", {"Location": "https://github.com/a/b"})})
        result = f.fetch("https://example.com/moved")
        self.assertEqual((result.outcome, result.final_url), ("not-fetchable", "https://github.com/a/b"))

    def test_identifies_itself(self) -> None:
        f, opener = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
        f.fetch("https://example.com/doc")
        self.assertTrue(all("autopractices-fetcher" in headers["User-agent"] for _, headers in opener.requests))

    def test_robots_disallow(self) -> None:
        routes = {"https://example.com/robots.txt": FakeResponse(200, "User-agent: *\nDisallow: /private\n")}
        f, opener = make_fetcher(routes)
        result = f.fetch("https://example.com/private/page")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertNotIn("https://example.com/private/page", [u for u, _ in opener.requests])

    def test_content_signal_ai_input_no_refuses(self) -> None:
        robots = "User-agent: *\nAllow: /\nContent-Signal: search=yes, ai-input=no\n"
        f, opener = make_fetcher({"https://example.com/robots.txt": FakeResponse(200, robots),
                                  "https://example.com/doc": FakeResponse(200, PAGE)})
        result = f.fetch("https://example.com/doc")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertIn("ai-input=no", result.reason)
        self.assertNotIn("https://example.com/doc", [u for u, _ in opener.requests])

    def test_content_signal_ai_input_yes_allows(self) -> None:
        robots = "User-agent: *\nAllow: /\nContent-Signal: ai-train=yes, search=yes, ai-input=yes\n"
        f, _ = make_fetcher({"https://example.com/robots.txt": FakeResponse(200, robots),
                             "https://example.com/doc": FakeResponse(200, PAGE)})
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")

    def test_content_signal_own_group_wins(self) -> None:
        lines = ["User-agent: *", "Content-Signal: ai-input=no", "",
                 "User-agent: autopractices-fetcher", "Allow: /", "Content-Signal: ai-input=yes"]
        self.assertEqual(fetcher_mod.content_signals(lines), {"ai-input": "yes"})
        self.assertEqual(fetcher_mod.content_signals(["User-agent: other", "Content-Signal: ai-input=no"]), {})
        self.assertEqual(fetcher_mod.content_signals(["User-agent: a", "User-agent: *", "Content-Signal: ai-train=no # c"]),
                         {"ai-train": "no"})

    def test_robots_unreachable_disallows(self) -> None:
        f, _ = make_fetcher({"https://example.com/robots.txt": FakeResponse(503)})
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "not-fetchable")

    def test_robots_missing_allows(self) -> None:
        f, _ = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "ok")

    def test_robots_wildcard_disallow_is_not_requested(self) -> None:
        routes = {"https://example.com/robots.txt": FakeResponse(200, "User-agent: *\nDisallow: /*.pdf$\n"),
                  "https://example.com/a.pdf": FakeResponse(200, PAGE)}
        f, opener = make_fetcher(routes)
        self.assertEqual(f.fetch("https://example.com/a.pdf").outcome, "not-fetchable")
        self.assertNotIn("https://example.com/a.pdf", [u for u, _ in opener.requests])

    def test_refusal_is_not_worked_around(self) -> None:
        f, opener = make_fetcher({"https://example.com/doc": FakeResponse(403)})
        result = f.fetch("https://example.com/doc")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertEqual([u for u, _ in opener.requests].count("https://example.com/doc"), 1)

    def test_broken(self) -> None:
        f, _ = make_fetcher({"https://example.com/doc": FakeResponse(410)})
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "broken")

    def test_permanent_redirect_checks_robots_on_new_host(self) -> None:
        routes = {
            "https://example.com/doc": FakeResponse(301, headers={"Location": "https://other.example/doc"}),
            "https://other.example/robots.txt": FakeResponse(200, "User-agent: autopractices-fetcher\nDisallow: /\n"),
        }
        f, _ = make_fetcher(routes)
        result = f.fetch("https://example.com/doc")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertTrue(result.permanently_moved)

    def test_conditional_request(self) -> None:
        f, opener = make_fetcher({"https://example.com/doc": FakeResponse(304)})
        result = f.fetch("https://example.com/doc", etag='"abc"')
        self.assertEqual(result.outcome, "not-modified")
        self.assertEqual(opener.requests[-1][1].get("If-none-match"), '"abc"')

    def test_tdm_reservation_header(self) -> None:
        f, _ = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE, {"tdm-reservation": "1"})})
        result = f.fetch("https://example.com/doc")
        self.assertEqual(result.outcome, "not-fetchable")
        self.assertIsNone(result.text)

    def test_pdf_returns_text(self) -> None:
        pdf = FakeResponse(200, minimal_pdf("Migrate key establishment first"))
        del pdf.headers["Content-Type"]  # FakeResponse defaults to text/html
        pdf.headers["Content-Type"] = "application/pdf"
        f, _ = make_fetcher({"https://example.com/report.pdf": pdf})
        result = f.fetch("https://example.com/report.pdf")
        self.assertEqual((result.outcome, result.content_type), ("ok", "application/pdf"))
        self.assertIn("Migrate key establishment first", result.text)
        self.assertNotIn("%PDF", result.text)

    def test_unreadable_pdf_is_an_error(self) -> None:
        pdf = FakeResponse(200, "%PDF-1.4\ntruncated")
        f, _ = make_fetcher({"https://example.com/report.pdf": pdf})
        result = f.fetch("https://example.com/report.pdf")
        self.assertEqual(result.outcome, "error")
        self.assertIsNone(result.text)

    def test_command_saves_text_outside_the_repository(self) -> None:
        f, _ = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(fetcher_mod.main(["--out", out, "https://example.com/doc", "https://example.com/gone"], fetcher=f), 0)
            lines = printed.getvalue().splitlines()
            self.assertEqual([line.split("\t")[0] for line in lines], ["ok", "broken"])
            saved = lines[0].split("\t")[5]
            self.assertTrue(saved.startswith(str(Path(out).resolve())))
            self.assertIn("safe", Path(saved).read_text())

    def test_command_refuses_to_write_inside_the_repository(self) -> None:
        f, opener = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(fetcher_mod.main(["--out", str(fetcher_mod.ROOT / ".cache" / "x"), "https://example.com/doc"], fetcher=f), 2)
        self.assertEqual(opener.requests, [])

    def test_tdm_reservation_meta(self) -> None:
        page = '<html><head><meta name="tdm-reservation" content="1"></head><body>x</body></html>'
        f, _ = make_fetcher({"https://example.com/doc": FakeResponse(200, page)})
        self.assertEqual(f.fetch("https://example.com/doc").outcome, "not-fetchable")

    def test_delay_between_requests_to_same_host(self) -> None:
        sleeps: list[float] = []
        opener = FakeOpener({"https://example.com/a": FakeResponse(200, PAGE), "https://example.com/b": FakeResponse(200, PAGE)})
        f = fetcher_mod.Fetcher(opener=opener, sleep=sleeps.append, clock=lambda: 0.0)
        f.fetch("https://example.com/a")
        f.fetch("https://example.com/b")
        self.assertTrue(sleeps and all(s > 0 for s in sleeps))


class NormalizeTest(unittest.TestCase):
    def test_quote_found_across_markup_and_typography(self) -> None:
        text = freshness.page_text("<p>The command’s output — “For” loops</p>")
        self.assertIn(freshness.normalize("The command's output - \"For\" loops"), text)

    def test_script_text_ignored(self) -> None:
        self.assertNotIn("ignored", freshness.page_text(PAGE))

    def test_markdown_keeps_text_after_a_script_example(self) -> None:
        text = freshness.page_text(MARKDOWN_PAGE, "text/markdown")
        self.assertIn("never mount vue on such nodes.", text)

    def test_plain_text_keeps_text_after_a_script_example(self) -> None:
        self.assertIn("never mount vue on such nodes.", freshness.page_text(MARKDOWN_PAGE, "text/plain"))

    def test_html_type_still_drops_scripts(self) -> None:
        self.assertNotIn("ignored", freshness.page_text(PAGE, "text/html"))

    def test_without_a_type_the_markup_guess_stays(self) -> None:
        self.assertNotIn("never mount", freshness.page_text(MARKDOWN_PAGE))


class ScanTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def scan(self, routes, meta=None, today=TODAY, state=None):
        write_item(self.root, meta or dict(VALID_META, sources=[dict(s) for s in VALID_META["sources"]]))
        f, _ = make_fetcher(routes)
        report, new_state = freshness.scan(self.root, today, f, state or {}, None, check_pins=False)
        return report["items"]["ex-sample-item"]["findings"], new_state

    def kinds(self, findings):
        return sorted(f["kind"] for f in findings)

    def test_fresh_item_has_no_findings(self) -> None:
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(200, PAGE)})
        self.assertEqual(findings, [])

    def test_overdue(self) -> None:
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(200, PAGE)}, today=TODAY + dt.timedelta(days=91 + 21))
        self.assertEqual(self.kinds(findings), ["overdue"])
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(200, PAGE)}, today=TODAY + dt.timedelta(days=90))
        self.assertEqual(findings, [])

    def test_due_dates_spread_over_weeks(self) -> None:
        verified = dt.date(2026, 12, 5)
        dues = {freshness.due_date(f"go-item-{i}", verified, 90) for i in range(40)}
        base = verified + dt.timedelta(days=90)
        self.assertTrue(all(base <= d < base + dt.timedelta(weeks=freshness.SPREAD_WEEKS) for d in dues))
        self.assertEqual(len({d.toordinal() // 7 for d in dues}), freshness.SPREAD_WEEKS)
        self.assertEqual(freshness.due_date("go-item-1", verified, 90), freshness.due_date("go-item-1", verified, 90))

    def test_quote_missing_is_drift(self) -> None:
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(200, "<p>Something else entirely.</p>")})
        self.assertEqual(self.kinds(findings), ["quote-missing"])
        self.assertEqual(freshness.issue_label(findings), "drift")

    def test_quote_matches_across_inline_markup_spacing(self) -> None:
        page = "<p>Always do the <code>safe</code>\n thing.</p>"
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(200, page)})
        self.assertEqual(findings, [])

    def test_changed_page_with_quote_is_not_reported(self) -> None:
        page = "<p>New intro paragraph.</p>" + PAGE
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(200, page)})
        self.assertEqual(findings, [])

    def test_not_modified_reuses_previous_result(self) -> None:
        _, state = self.scan({"https://example.com/doc": FakeResponse(200, "<p>nothing</p>", {"ETag": '"v1"'})})
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(304)}, state=state)
        self.assertEqual(self.kinds(findings), ["quote-missing"])

    def test_not_fetchable_alone_does_not_open_an_issue(self) -> None:
        findings, _ = self.scan({"https://example.com/doc": FakeResponse(403)})
        self.assertEqual(self.kinds(findings), ["not-fetchable"])
        self.assertEqual(freshness.issue_findings(findings), [])

    def test_issue_findings_names_the_findings_that_open_an_issue(self) -> None:
        self.assertEqual(
            freshness.ISSUE_FINDINGS,
            {"overdue", "broken", "moved", "quote-missing", "cited-changed", "cited-inactive"},
        )
        self.assertFalse(hasattr(freshness, "ISSUE_KINDS"))
        for kind in freshness.ISSUE_FINDINGS:
            findings = [{"kind": kind, "detail": "d"}]
            self.assertEqual(freshness.issue_findings(findings), findings)


CC_URL = "https://code.claude.com/docs/en/memory.md"
CC_QUOTE = "Keep each instruction concrete enough to check."


class ClaudeCodeChannelTest(unittest.TestCase):
    """Anthropic sources are read only through Claude Code's WebFetch (#256)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        source = dict(VALID_META["sources"][0], url=CC_URL, quote=CC_QUOTE, publisher="Anthropic")
        write_item(self.root, dict(VALID_META, sources=[dict(VALID_META["sources"][0]), source]))
        f, self.opener = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
        self.report, self.state = freshness.scan(self.root, TODAY, f, {}, None, check_pins=False)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def merged(self, result):
        import copy
        return freshness.merge_claude_code(copy.deepcopy(self.report), result)["items"]["ex-sample-item"]["findings"]

    def ok_page(self, passage):
        return {"pages": [{"url": CC_URL, "outcome": "ok", "detail": "",
                           "passages": [{"locator": freshness.locator(CC_QUOTE), "passage": passage}]}]}

    def test_scan_lists_anthropic_sources_without_fetching_them(self) -> None:
        self.assertNotIn(CC_URL, [url for url, _ in self.opener.requests])
        self.assertNotIn(CC_URL, self.state)
        self.assertEqual(self.report["claude_code"], [{"item": "ex-sample-item", "source": 2, "url": CC_URL, "quote": CC_QUOTE}])
        self.assertEqual(self.report["items"]["ex-sample-item"]["findings"], [])
        self.assertTrue(freshness.claude_code_source("https://www.anthropic.com/engineering/x"))
        self.assertFalse(freshness.claude_code_source("https://notanthropic.com/x"))

    def test_plan_gives_locators_not_quotes(self) -> None:
        plan = freshness.claude_code_plan(self.report)
        self.assertEqual(plan, [{"url": CC_URL, "locators": ["keep each instruction concrete"]}])
        self.assertNotIn("check", json_dumps(plan))
        self.assertEqual(freshness.allowed_tools(plan), "Read,WebFetch(domain:code.claude.com)")

    def test_quote_found_in_passage(self) -> None:
        self.assertEqual(self.merged(self.ok_page("Tip: Keep each instruction concrete enough to check. More.")), [])

    def test_reworded_passage_is_drift(self) -> None:
        findings = self.merged(self.ok_page("Keep every instruction concrete so you can check it."))
        self.assertEqual([(f["kind"], f["source"]) for f in findings], [("quote-missing", 2)])
        self.assertEqual(freshness.issue_label(findings), "drift")

    def test_any_sentence_with_the_same_start_may_match(self) -> None:
        result = self.ok_page("Keep each instruction concrete: short is better.")
        result["pages"][0]["passages"].append({"locator": freshness.locator(CC_QUOTE), "passage": CC_QUOTE})
        self.assertEqual(self.merged(result), [])

    def test_long_enough_start_of_the_quote_counts(self) -> None:
        quote = "every component in a harness encodes an assumption, and those assumptions are worth stress testing"
        self.assertTrue(freshness.passage_matches(quote, "every component in a harness encodes an assumption, and those."))
        self.assertFalse(freshness.passage_matches(quote, "every component in a harness."))
        self.assertFalse(freshness.passage_matches(quote, "every component in a harness encodes a different idea entirely"))
        self.assertFalse(freshness.passage_matches(quote, ""))

    def test_broken_and_unreadable(self) -> None:
        page = {"url": CC_URL, "outcome": "broken", "detail": "HTTP 404", "passages": []}
        self.assertEqual([f["kind"] for f in self.merged({"pages": [page]})], ["broken"])
        page = dict(page, outcome="unreadable", detail="redirected to another host")
        self.assertEqual([f["kind"] for f in self.merged({"pages": [page]})], ["not-fetchable"])

    def test_channel_that_did_not_run_or_skipped_a_page(self) -> None:
        for result in (None, {"pages": []}):
            findings = self.merged(result)
            self.assertEqual([f["kind"] for f in findings], ["not-fetchable"])
            self.assertEqual(freshness.issue_findings(findings), [], "not checked alone opens no issue")

    def test_unlisted_pages_are_ignored(self) -> None:
        result = self.ok_page(CC_QUOTE)
        result["pages"].append({"url": "https://www.anthropic.com/x", "outcome": "broken", "detail": "", "passages": []})
        self.assertEqual(self.merged(result), [])
        self.assertNotIn("https://www.anthropic.com/x", json_dumps(freshness.merge_claude_code(self.report, result)))

    def test_plan_command_respects_the_night_window(self) -> None:
        report_path = Path(self._tmp.name) / "report.json"
        out = Path(self._tmp.name) / "plan.json"
        report_path.write_text(json_dumps(self.report))
        freshness.main(["claude-code-plan", "--report", str(report_path), "--out", str(out), "--event", "workflow_dispatch"])
        self.assertEqual(len(json.loads(out.read_text())), 1)

    def test_schema_matches_the_merge(self) -> None:
        import jsonschema
        schema = json.loads(freshness.CLAUDE_CODE_SCHEMA.read_text())
        jsonschema.validate(self.ok_page(CC_QUOTE), schema)


def json_dumps(value) -> str:
    return json.dumps(value)


class SyncPlanTest(unittest.TestCase):
    def report(self, findings):
        return {"date": "2026-12-05", "items": {"ex-a": {"path": "practices/example/ex-a.md", "findings": findings}}}

    def test_creates_one_issue(self) -> None:
        actions = freshness.plan_sync(self.report([{"kind": "overdue", "detail": "d"}]), [], None)
        self.assertEqual([a["action"] for a in actions], ["create"])
        self.assertIn("<!-- autopractices:item=ex-a -->", actions[0]["body"])
        self.assertEqual(actions[0]["label"], "stale")
        self.assertEqual(actions[0]["title"], "stale(example/ex-a): overdue")

    def test_existing_issue_is_not_duplicated(self) -> None:
        findings = [{"kind": "overdue", "detail": "d"}]
        body = freshness.issue_body("ex-a", "practices/example/ex-a.md", findings, "2026-12-01", None)
        actions = freshness.plan_sync(self.report(findings), [{"number": 7, "body": body, "labels": ["stale"]}], None)
        self.assertEqual(actions, [])

    def test_changed_findings_update_the_issue(self) -> None:
        old = freshness.issue_body("ex-a", "practices/example/ex-a.md", [{"kind": "overdue", "detail": "d"}], "2026-12-01", None)
        new = [{"kind": "quote-missing", "source": 1, "detail": "q"}]
        actions = freshness.plan_sync(self.report(new), [{"number": 7, "body": old, "labels": ["stale"]}], None)
        self.assertEqual(actions[0]["action"], "update")
        self.assertEqual(actions[0]["label"], "drift")
        self.assertEqual(actions[0]["remove_label"], ["stale"])
        self.assertEqual(actions[0]["title"], "drift(example/ex-a): quote missing")

    def test_title_in_the_old_form_is_updated(self) -> None:
        # ADR 0014: the scan brings the title in line even when the findings did not change.
        findings = [{"kind": "overdue", "detail": "d"}]
        body = freshness.issue_body("ex-a", "practices/example/ex-a.md", findings, "2026-12-01", None)
        current = {"number": 7, "body": body, "labels": ["stale"], "title": "stale(example/ex-a): overdue"}
        self.assertEqual(freshness.plan_sync(self.report(findings), [current], None), [])
        actions = freshness.plan_sync(self.report(findings), [dict(current, title="Freshness: ex-a")], None)
        self.assertEqual([(a["action"], a["title"]) for a in actions], [("update", "stale(example/ex-a): overdue")])

    def test_resolved_issue_is_closed(self) -> None:
        body = freshness.issue_body("ex-a", "p", [{"kind": "overdue", "detail": "d"}], "2026-12-01", None)
        actions = freshness.plan_sync(self.report([]), [{"number": 7, "body": body, "labels": ["stale"]}], None)
        self.assertEqual(actions, [{"action": "close", "item": "ex-a", "number": 7}])

    def test_open_content_fix_issue_holds_the_scan_back(self) -> None:
        # ADR 0014: one open issue per item, so the scan opens no Freshness issue while a content-fix issue is open.
        fix = {"number": 9, "body": "<!-- autopractices:item=ex-a -->\nfinding", "labels": ["observation", "content-fix"]}
        actions = freshness.plan_sync(self.report([{"kind": "overdue", "detail": "d"}]), [fix], None)
        self.assertEqual(actions, [{"action": "skip", "item": "ex-a"}])
        self.assertEqual(freshness.plan_sync(self.report([]), [fix], None), [])

    def test_content_fix_issue_is_never_updated_or_closed(self) -> None:
        fix = {"number": 9, "body": "<!-- autopractices:item=ex-a -->", "labels": ["content-fix"]}
        for findings in ([], [{"kind": "quote-missing", "source": 1, "detail": "q"}]):
            actions = freshness.plan_sync(self.report(findings), [fix], None)
            self.assertFalse([a for a in actions if a["action"] in ("update", "close", "create")])

    def test_new_issue_cap(self) -> None:
        report = {"date": "2026-12-05", "items": {f"ex-{i}": {"path": f"practices/example/ex-{i}.md", "findings": [{"kind": "overdue", "detail": "d"}]} for i in range(15)}}
        actions = freshness.plan_sync(report, [], None, max_new=10)
        self.assertEqual(len(actions), 10)


    def test_synthesis_issue_uses_its_own_marker(self) -> None:
        report = {"date": "2026-12-05", "items": {},
                  "syntheses": {"synth-a": {"path": "syntheses/synth-a.md", "findings": [{"kind": "cited-changed", "detail": "d"}]}}}
        actions = freshness.plan_sync(report, [], None)
        self.assertEqual([a["action"] for a in actions], ["create"])
        self.assertIn("<!-- autopractices:synthesis=synth-a -->", actions[0]["body"])
        self.assertEqual(actions[0]["title"], "stale(synthesis/synth-a): cited changed")
        self.assertNotIn("autopractices:item=", actions[0]["body"])
        self.assertEqual(actions[0]["label"], "stale")
        open_issue = {"number": 8, "body": actions[0]["body"], "labels": ["stale"]}
        self.assertEqual(freshness.plan_sync(report, [open_issue], None), [])
        report["syntheses"]["synth-a"]["findings"] = []
        self.assertEqual(freshness.plan_sync(report, [open_issue], None), [{"action": "close", "item": "synth-a", "number": 8}])

    def test_item_and_synthesis_with_one_id_do_not_share_an_issue(self) -> None:
        item_body = freshness.issue_body("x", "p", [{"kind": "overdue", "detail": "d"}], "2026-12-01", None)
        report = {"date": "2026-12-05", "items": {"x": {"path": "practices/example/x.md", "findings": [{"kind": "overdue", "detail": "d"}]}},
                  "syntheses": {"x": {"path": "syntheses/x.md", "findings": [{"kind": "overdue", "detail": "d"}]}}}
        actions = freshness.plan_sync(report, [{"number": 7, "body": item_body, "labels": ["stale"]}], None)
        self.assertEqual([a["action"] for a in actions], ["create"])
        self.assertIn("autopractices:synthesis=x", actions[0]["body"])


class SynthesisScanTest(unittest.TestCase):
    """ADR 0012: a synthesis goes stale when a cited item changes or stops being active. No network is needed."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        write_item(self.root, dict(VALID_META, id="ex-a"))
        write_item(self.root, dict(VALID_META, id="ex-b"))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def findings(self, today=TODAY, **meta):
        from tests.test_validate import SYNTH_META, write_synthesis
        write_synthesis(self.root, dict(SYNTH_META, **meta))
        items = freshness.validate.load_items(self.root, freshness.validate.Report())
        return sorted(f["kind"] for f in freshness.scan_syntheses(self.root, today, items)["synth-sample"]["findings"])

    def test_fresh(self) -> None:
        self.assertEqual(self.findings(), [])

    def test_cited_item_edited_later(self) -> None:
        # Date fallback when cited_hashes is absent (#731).
        write_item(self.root, dict(VALID_META, id="ex-b", edited_at="2026-12-06"))
        self.assertEqual(self.findings(), ["cited-changed"])

    def test_same_day_content_change_with_hashes(self) -> None:
        # Hash path catches a content edit on the same day as verified_at.
        import synthesis as synthesis_mod

        hashes = {
            "ex-a": synthesis_mod.item_content_hash(self.root / "practices/example/ex-a.md"),
            "ex-b": synthesis_mod.item_content_hash(self.root / "practices/example/ex-b.md"),
        }
        write_item(self.root, dict(VALID_META, id="ex-b", edited_at="2026-12-05"), body="## Claim\n\nChanged claim text for the hash test.\n")
        self.assertEqual(self.findings(cited_hashes=hashes), ["cited-changed"])

    def test_date_only_edit_with_hashes_stays_fresh(self) -> None:
        import synthesis as synthesis_mod

        hashes = {
            "ex-a": synthesis_mod.item_content_hash(self.root / "practices/example/ex-a.md"),
            "ex-b": synthesis_mod.item_content_hash(self.root / "practices/example/ex-b.md"),
        }
        write_item(self.root, dict(VALID_META, id="ex-b", edited_at="2026-12-06", verified_at="2026-12-06",
                                   sources=[dict(VALID_META["sources"][0], retrieved_at="2026-12-06")]))
        self.assertEqual(self.findings(cited_hashes=hashes), [])

    def test_matching_hashes_ignore_later_edited_at(self) -> None:
        import synthesis as synthesis_mod

        write_item(self.root, dict(VALID_META, id="ex-b", edited_at="2026-12-06"))
        hashes = {
            "ex-a": synthesis_mod.item_content_hash(self.root / "practices/example/ex-a.md"),
            "ex-b": synthesis_mod.item_content_hash(self.root / "practices/example/ex-b.md"),
        }
        self.assertEqual(self.findings(cited_hashes=hashes), [])

    def test_cited_item_not_active_or_missing(self) -> None:
        write_item(self.root, dict(VALID_META, id="ex-b", status="retired"))
        self.assertEqual(self.findings(cites=["ex-a", "ex-b", "ex-gone"]), ["cited-inactive", "cited-inactive"])

    def test_overdue(self) -> None:
        self.assertEqual(self.findings(today=TODAY + dt.timedelta(days=180 + 28)), ["overdue"])

    def test_retired_synthesis_is_not_scanned(self) -> None:
        from tests.test_validate import SYNTH_META, write_synthesis
        write_synthesis(self.root, dict(SYNTH_META, status="retired"))
        self.assertEqual(freshness.scan_syntheses(self.root, TODAY, []), {})


if __name__ == "__main__":
    unittest.main()

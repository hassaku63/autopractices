# ADR 0003: Respect for sources and their rights holders

- Status: Accepted
- Date: 2026-12-05

## Context

This repository is public. It reads other people's documents automatically and publishes short quotes from them. Both the way we fetch and the way we publish must respect the sites and the rights holders.

Legal judgment is made by the owner. Agents do not make it.

## Decision

### Fetching

- Only one deterministic fetch job accesses the network for sources. It passes fetched text to agents as files. Agent jobs have no network access.
- Prefer machine-oriented channels: RSS and Atom, the GitHub API, `llms.txt`. Fetch HTML pages only when no such channel exists.
- Follow robots.txt (RFC 9309). Do not fetch disallowed URLs. Treating a disallowed URL as allowed is the failure to avoid: where robots.txt can be read more than one way, fetch only what every reading allows, and only when a second, independent parser allows it too; a robots.txt that answers 401, 403, 407, or 429, is larger than the parsing limit, or cannot be read refuses the whole site (owner decision, #436). If a site signals that it opts out of AI use or of text and data mining (for example TDMRep, or a robots.txt `Content-Signal` of `ai-input=no` for our group, per draft-romm-aipref-contentsignals; #413), do not fetch it automatically.
- Identify the fetcher. The User-Agent contains a name, its purpose, and this repository's URL: `autopractices-fetcher/0.1 (AI input only; +https://github.com/hassaku63/autopractices)`. It contains no personal email address. The fetcher is used only to give text to this repository's AI agents, so terms that allow bots for AI purposes when the user agent is dedicated to AI and allowed by robots.txt (for example Cloudflare's, #394) are met by following robots.txt and content signals (owner decision, #413).
- Keep the load low: one connection per host, a delay between requests, and conditional requests (ETag, Last-Modified). On 429 or 503, follow `Retry-After`. After repeated failures, skip the source until the next run.
- Never work around a refusal. Record 401, 403, logins, paywalls, and bot challenges as "not fetchable". Do not fake the User-Agent or use a headless browser to get past them. If the source is needed, the owner checks it by hand.
- Do not fetch automatically from sites whose terms of service forbid it.
- When a source turns out to be off limits after it was fetched (its terms forbid automated access, its robots.txt disallows us, or the owner refuses it), delete at once every copy fetched from it (work areas, caches) and every statement written from it: remove it from the items that cite it, remove the statements that rest only on it, and retire an item whose claim rests on it. Record what was deleted in the issue or pull request (owner decisions, #394 and #420).
- A site's `llms.txt` is an entry point meant for AI readers and is the preferred channel, but it does not override the site's terms. Where the terms restrict automated access, do not fetch the site automatically, through `llms.txt` or otherwise (owner decision, #241).
- Site rules (owner decisions, #77 and #241) are recorded in the site ledger, `sources/sites.yaml`: one entry per host whose terms the owner judged, with the verdict (`allowed`, optionally on some paths only, or `refused`), the reason, and the issue of the decision. `scripts/fetcher.py` applies the ledger on every hop and hard-codes no site. A host without an entry is fetched under the rest of this ADR. The rules:
  - GitHub: only the GitHub Docs API (`docs.github.com/api/...`, which docs.github.com/llms.txt names as the way for LLMs and automated tools) and the feeds of github.blog. No GitHub HTML, release feeds, raw files, REST API content, or GitHub Pages sites (`*.github.io`), except the Google style guides under `google.github.io/styleguide/` (owner decision, #389: GitHub Terms of Service D.8 and the Pages terms leave third-party reading of public content open; a later request for another `github.io` site is judged the same way). The `pinned` check may read commit metadata (not file content) of a pinned GitHub repository through the REST API. When an entry's page is on github.blog, its text is taken from the feed.
  - Docker: only the Markdown URLs that docs.docker.com/llms.txt and llms-full.txt list. The Docker Terms of Use forbid automated access except as Docker permits, and Docker's `llms.txt` offers these URLs for bulk ingestion and offline indexing. This is a site-specific permission (owner decision, #241).
  - AWS: docs.aws.amazon.com is read only through AWS's own tool, the official AWS Documentation MCP server (owner decision, #252). The AWS Site Terms forbid data mining, robots, and similar data gathering tools, so the fetcher never requests AWS pages itself, robots.txt included. It starts the server pinned in the `aws-docs` dependency group (`uv.lock`), sets the server's User-Agent to the fetcher's, and checks the Markdown it returns. Other AWS hosts are not fetched.
  - Anthropic (`anthropic.com`, `claude.com`, and their subdomains): read only through Claude Code's own WebFetch tool, never by the fetcher (owner decisions, #252 and #256). Anthropic's terms restrict automated access except where Anthropic permits it. This repository is developed with Claude Code and its Actions jobs run Claude Code, and Claude Code reading Anthropic's documentation is the use the owner relies on.
    - Re-verification: the `claude-code` job in `freshness.yml` fetches each page with WebFetch on that page's host only. It returns every sentence that contains the first words of each quote; `sync` compares the full quote with them. WebFetch sometimes copies only the start of a long sentence. Such a passage counts when it is the start of the quote and covers at least 60% of it. The rest of that quote is then not checked. WebFetch passes pages through a model, so these sources get a quote check but no page hash. The job sees only the quotes' first words, so it cannot echo a quote back.
    - New items and updates that need an Anthropic source are written in a Claude Code session the owner runs. The weekly agent run does not fetch Anthropic pages.
  - Refused after the terms re-audit (owner decisions, #241): OpenAI (openai.com, chatgpt.com), whose terms prohibit programmatic extraction, and Microsoft (learn.microsoft.com, typescriptlang.org), whose terms limit use to personal, non-commercial use. The owner checks their sources by hand. devblogs.microsoft.com is read only through its feeds. arXiv is not fetched: arxiv.org forbids indiscriminate automated downloads, and export.arxiv.org, the host arXiv names for machines, disallows all robots in its robots.txt (#420). trivy.dev is refused: it links Aqua's terms, which restrict copying. www.cisa.gov is refused: it answered an automated read with 403. RFCs are read only as their plain-text editions on www.rfc-editor.org.
  - npm (docs.npmjs.com, npmjs.com): not fetched, because npm offers no path for AI readers (no `llms.txt`). Items and candidates that need it wait until it does.
  - Feeds (RSS, Atom) are published for regular machine reading, so reading them is allowed where robots.txt allows it.
- Terms presented in `llms.txt` (owner decision, #241). Whenever the fetcher reads a `llms.txt`, it extracts the lines of its preamble (the text before the first section) that speak about terms, licenses, or usage conditions. If they differ from what the ledger records for that host (`llms_txt_terms`; none when the host has no entry), the fetcher refuses the host for the rest of the run and reports "terms presented in llms.txt changed; owner check needed". The owner checks the terms and updates the ledger. A host whose entry records `llms_txt_terms` gets its `llms.txt` read once per run, before its first other page.

### Source tiers

- Tier 3 sources (trustworthy practitioners: personal blogs, articles, and community-edited wikis such as wiki.postgresql.org, owner decision #241) may support only items with `strength: school`. An item with `strength: official` or `consensus` needs a tier 1 or tier 2 source; tier 3 alone never supports it (owner decision, #1). The validate check enforces the tier rule (`strength-source`). Whether a tier 3 source is trustworthy is judged in review.
- OWASP documents (owner decision, #450): a published, versioned edition of an OWASP Top 10 document, such as the API Security Top 10 2023 or the Top 10 for LLM Applications 2025, is a source of tier 2 with `kind: official-doc`. A page of the OWASP Cheat Sheet Series is a source of tier 3 with `kind: individual`, because the series is community-edited. This decision sets no tier for other OWASP pages: ask the owner before citing one. `docs/item-template.md` lists the tiers and the values of a source's `kind`.

### Publishing

- Write claims in our own words. A sentence that only reorders or rephrases the source is not our own words.
- Keep quotes to what verification needs: about 100 English words per source (about 400 characters for a Japanese source). In each item, the total length of quotes must be shorter than the text written in our own words. The validate check enforces both.
- Keep quotes separate from our text, in the `quote` field, always with the author or publisher, title, URL, and retrieval date.
- Do not publish full copies. For change detection, commit only hashes of fetched text. Do not commit the text, and do not upload it as an Actions artifact (artifacts of a public repository can be downloaded by others). Do not paste long quotes into issues or pull requests.
- Check for over-copying by machine: validate compares item text (excluding quotes) with the fetched source and fails on long overlaps.
- Record each source's license and attribution requirements in the source registry, and include them in exports.
- When in doubt, side with the rights holder: summarize and link instead of quoting, or ask the owner.
- Provide an issue template for rights holders. On a request, remove the quote or the item.

### Licensing of this repository

Code, our own text, and quoted material are licensed as `README.md` (Licenses) states, with the `LICENSE` and `LICENSE-CONTENT` files.

## Consequences

- Some sources stay "not fetchable" and need manual checks. Each freshness report records the fetcher's reason, and the monthly health report raises a source not fetchable in 3 runs in a row (ADR 0008). Sites refused by rule are listed under Fetching.
- The validate check needs the fetched source text, so it reads it from the Actions cache, not from the repository.

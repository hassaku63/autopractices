"""robots.txt rules for the fetcher (RFC 9309; ADR 0003; #433, #436).

Treating a URL that robots.txt disallows as allowed is fatal for this repository (owner decision, #436). So:

- Where RFC 9309 leaves room, or where a reader may be lenient, every reasonable reading is evaluated, and a URL is
  allowed only when every reading allows it. The readings vary:
  - text: UTF-8 with any byte-order mark removed; also Latin-1 when the bytes are not valid UTF-8 (RFC 9309 2.2.2
    lets implementors bridge encoding mismatches);
  - syntax: strict RFC 9309 records split on CR, LF, or CRLF only; or lenient records (common misspellings, a space
    instead of the colon, a disallow path without its leading "/" or written as an absolute URL, disallow rules
    before the first User-agent line applied to every crawler, and every line break Python knows), as RFC 9309 2.2.4
    and widely used parsers allow. Leniency never widens an allow rule;
  - grouping: a record the protocol does not define (Sitemap, Content-Signal) leaves the User-agent lines open, as
    RFC 9309 2.2.4 requires, or ends them, as a rule would;
  - product token: only an exact token in a User-agent line, or also a token followed by a version or comment
    ("autopractices-fetcher/0.1"), a value with `*` wildcards, or a value found in the token at a word boundary; the
    loosely matching groups are taken together or one at a time;
  - percent-encoding: as RFC 9309 2.2.2 states (non-ASCII encoded, unreserved characters decoded), or with every
    escape decoded except "%", "*", and "$", so that "https%3A%2F%2F" and "https://" compare equal (Figure 4);
  - a trailing "$": the end of the match (RFC 9309 2.2.3), or a literal dollar sign;
  - length for "most specific": the octets of the pattern with or without its special characters;
  - case: matched case-sensitively, as RFC 9309 2.2.2 recommends (SHOULD), or case-insensitively.
- Among the longest matching rules, a URL is allowed only when every disallow rule has an equivalent allow rule.
  RFC 9309 2.2.2 prefers allow only for equivalent rules; rules of equal length that are not equivalent are left
  open, so they refuse.
- A second, independent implementation (Protego, the parser Scrapy uses by default) must allow the URL as well.
"""

from __future__ import annotations

import functools
import itertools
import re
import urllib.parse
from dataclasses import dataclass, field

from protego import Protego

# RFC 3986 unreserved characters (RFC 9309 2.2.2 decodes them before matching).
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
_PRINTABLE_ASCII = "".join(chr(c) for c in range(0x21, 0x7F))
_ESCAPE = re.compile(r"%([0-9A-Fa-f]{2})")
# Escapes kept as escapes in the decoded reading: "%" itself, and the two special characters (RFC 9309 2.2.3).
_KEPT_ESCAPES = frozenset({"25", "2A", "24"})
_RFC_NEWLINE = re.compile(r"\r\n|\r|\n")
_AUTHORITY = re.compile(r"\A[A-Za-z][A-Za-z0-9+.-]*://[^/?#]*")
_TOKEN_PREFIX = re.compile(r"[A-Za-z_-]+")

# Record names. The lenient reading also accepts the misspellings that common parsers accept.
_USER_AGENT = {"user-agent"}
_ALLOW = {"allow"}
_DISALLOW = {"disallow"}
_LENIENT_USER_AGENT = _USER_AGENT | {"useragent", "user agent", "user_agent"}
_LENIENT_DISALLOW = _DISALLOW | {"dissallow", "dissalow", "disalow", "diasllow", "disallaw", "dis-allow"}
_CONTENT_SIGNAL = "content-signal"


def _normalize(text: str, decode_all: bool, literal: str = "") -> str:
    """Text in the form that is compared. Octets outside printable ASCII, and the characters in `literal`, are
    percent-encoded. With decode_all, every escape but %25, %2A, and %24 is decoded first; otherwise only escapes of
    unreserved characters are (RFC 9309 2.2.2). Remaining escapes are upper case."""
    if decode_all:
        data = bytearray()
        pos = 0
        for match in _ESCAPE.finditer(text):
            data += text[pos:match.start()].encode("utf-8", "surrogatepass")
            hexcode = match[1].upper()
            data += ("%" + hexcode).encode() if hexcode in _KEPT_ESCAPES else bytes.fromhex(hexcode)
            pos = match.end()
        data += text[pos:].encode("utf-8", "surrogatepass")
        safe = "".join(c for c in _PRINTABLE_ASCII if c not in literal)
        return _ESCAPE.sub(lambda m: "%" + m[1].upper(), urllib.parse.quote_from_bytes(bytes(data), safe=safe))
    quoted = urllib.parse.quote(text, safe="".join(c for c in _PRINTABLE_ASCII if c not in literal),
                                errors="surrogatepass")

    def decode(match: re.Match[str]) -> str:
        char = chr(int(match[1], 16))
        return char if char in _UNRESERVED else "%" + match[1].upper()

    return _ESCAPE.sub(decode, quoted)


def match_pattern(parts: tuple[str, ...], anchored: bool, target: str) -> bool:
    """Whether a pattern, split at its `*` wildcards, matches from the start of `target`; `anchored` means it must
    also reach the end. Each literal part is found leftmost in turn, so no pattern can make matching slow."""
    first, rest = parts[0], parts[1:]
    if not target.startswith(first):
        return False
    if not rest:
        return not anchored or len(target) == len(first)
    pos = len(first)
    for part in rest[:-1]:
        found = target.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    last = rest[-1]
    if anchored:
        return target.endswith(last) and len(target) - len(last) >= pos
    return target.find(last, pos) >= 0


def target_of(url: str) -> str:
    """The path and query of a URL, as robots.txt rules see them: an empty query ("?") is kept, the fragment dropped."""
    rest = _AUTHORITY.sub("", url.split("#", 1)[0], count=1)
    if not rest:
        return "/"
    return rest if rest.startswith("/") else "/" + rest


@dataclass
class _Group:
    agents: list[str] = field(default_factory=list)
    rules: list[tuple[bool, str]] = field(default_factory=list)
    signals: dict[str, str] = field(default_factory=dict)


def _records(text: str, lenient: bool):
    """(key, value) for each record, comments and blank lines skipped."""
    lines = text.splitlines() if lenient else _RFC_NEWLINE.split(text)
    known = _LENIENT_USER_AGENT | _ALLOW | _LENIENT_DISALLOW if lenient else _USER_AGENT | _ALLOW | _DISALLOW
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        key = key.strip().lower()
        if sep and (key in known or not lenient or not value or value[0].isspace()):
            yield key, value.strip()
            continue
        if not lenient:
            continue
        words = line.split()
        for count in (2, 1):
            name = " ".join(words[:count]).lower()
            if len(words) >= count and name in known:
                yield name, " ".join(words[count:])
                break
        else:
            if sep:
                yield key, value.strip()


def _groups(text: str, lenient: bool, others_end_agents: bool) -> tuple[list[_Group], list[tuple[bool, str]]]:
    """Groups as RFC 9309 2.1 and 2.2.1 define them: User-agent lines followed by rules, ended by the next User-agent
    line after a rule or by the end of the file. Records the protocol does not define do not end a group (2.2.4);
    with others_end_agents they end the User-agent lines before them, as a rule does.
    Rules before the first group, which RFC 9309 2.2.2 says to ignore, are returned apart."""
    user_agent = _LENIENT_USER_AGENT if lenient else _USER_AGENT
    disallow = _LENIENT_DISALLOW if lenient else _DISALLOW
    groups: list[_Group] = []
    orphans: list[tuple[bool, str]] = []
    in_agents = False
    for key, value in _records(text, lenient):
        if key in user_agent:
            if not in_agents:
                groups.append(_Group())
            groups[-1].agents.append(value)
            in_agents = True
        elif key in _ALLOW or key in disallow:
            in_agents = False
            if value:  # an empty path matches nothing
                (groups[-1].rules if groups else orphans).append((key in _ALLOW, value))
        else:
            if others_end_agents:
                in_agents = False
            if key != _CONTENT_SIGNAL or not groups:
                continue
            for pair in value.split(","):
                name, _, setting = pair.partition("=")
                if setting.strip():
                    groups[-1].signals[name.strip().lower()] = setting.strip().lower()
    return groups, orphans


def _names_token(agent: str, token: str, lenient_token: bool) -> bool:
    """Whether a User-agent value names the product token: exactly, case-insensitively (RFC 9309 2.2.1); or, in the
    lenient reading, as the token followed by a version or comment, as a pattern with `*` wildcards, or as a value
    found in the token at a word boundary (the way Protego reads it)."""
    agent = agent.strip().lower()
    if agent == token:
        return True
    if not lenient_token or not agent or agent == "*":
        return False
    prefix = _TOKEN_PREFIX.match(agent)
    if prefix and prefix[0] == token:
        return True
    if "*" in agent and match_pattern(tuple(agent.split("*")), True, token):
        return True
    bare = agent.replace("*", "")
    index = token.find(bare) if bare else -1
    while index >= 0:
        if index == 0 or not (token[index - 1].isalnum() or token[index - 1] in "-_"):
            return True
        index = token.find(bare, index + 1)
    return False


def _rule_paths(path: str, allow: bool, lenient: bool) -> list[str]:
    """The pattern or patterns one rule value stands for. The lenient reading also reads a disallow value without a
    leading "/" as a path, and one written as an absolute URL as both the URL's path and a path containing the URL.
    Allow values are always read as written, so that no leniency can unlock a URL."""
    if allow or not lenient or path.startswith(("/", "*")):
        return [path]
    if re.match(r"(?i)https?://", path):
        return ["/" + path, target_of(path)]
    return ["/" + path]


@dataclass(frozen=True)
class _Rule:
    allow: bool
    parts: tuple[str, ...]
    anchored: bool
    octets: int
    key: str  # the normalized pattern, to find equivalent rules


@dataclass(frozen=True)
class _Reading:
    rules: tuple[_Rule, ...]
    decode_all: bool
    fold_case: bool
    signals: tuple[tuple[str, str], ...]

    def allows(self, url: str) -> bool:
        target = _normalize(target_of(url), self.decode_all, literal="*$")
        if self.fold_case:
            target = target.lower()
        matched = [rule for rule in self.rules if match_pattern(rule.parts, rule.anchored, target)]
        if not matched:
            return True
        longest = max(rule.octets for rule in matched)
        best = [rule for rule in matched if rule.octets == longest]
        allowed = {rule.key for rule in best if rule.allow}
        return all(rule.key in allowed for rule in best if not rule.allow)


@functools.lru_cache(maxsize=65536)
def _compile(path: str, allow: bool, decode_all: bool, dollar_anchors: bool, count_specials: bool,
             fold_case: bool) -> _Rule:
    anchored = dollar_anchors and path.endswith("$")
    body = path[:-1] if anchored else path
    body = body.replace("$", "%24")  # any other "$" is a literal dollar sign
    normalized = _normalize(body, decode_all)
    if fold_case:
        normalized = normalized.lower()
    parts = tuple(normalized.split("*"))
    octets = len(normalized) + (1 if anchored else 0) if count_specials else len("".join(parts))
    return _Rule(allow, parts, anchored, octets, normalized + ("$" if anchored else ""))


@dataclass
class Robots:
    """The robots.txt of one origin, as it applies to one product token. Build it with `Robots.parse` or
    `Robots.allow_all`."""

    readings: list[_Reading]
    protego: Protego | None = None
    token: str = ""

    @classmethod
    def allow_all(cls) -> Robots:
        return cls([])

    @classmethod
    def parse(cls, data: bytes | str, token: str) -> Robots:
        token = token.lower()
        if isinstance(data, bytes):
            texts = [data.decode("utf-8", "replace")]
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                texts.append(data.decode("latin-1"))
        else:
            texts = [data]
        texts = [text.removeprefix("\ufeff") for text in texts]
        readings = []
        for text, lenient, others_end_agents in itertools.product(texts, (False, True), (False, True)):
            groups, orphans = _groups(text, lenient, others_end_agents)
            star = [g for g in groups if any(a.strip() == "*" for a in g.agents)]
            exact = [g for g in groups if any(_names_token(a, token, False) for a in g.agents)]
            loose = [g for g in groups if any(_names_token(a, token, True) for a in g.agents)]
            # The groups that apply: the exact ones combined (RFC 9309 2.2.1); in the lenient reading, every loosely
            # matching group combined, or any one of them alone, as a parser that picks one best group would.
            selections = [exact or star, loose or star] + [[g] for g in loose]
            for chosen in selections:
                signals: dict[str, str] = {}
                for group in chosen:
                    signals.update(group.signals)
                # The lenient reading applies disallow rules before the first group to every crawler.
                values = [rule for g in chosen for rule in g.rules]
                values += [rule for rule in orphans if lenient and not rule[0]]
                paths = [(allow, p) for allow, value in values for p in _rule_paths(value, allow, lenient)]
                for decode_all, dollar_anchors, count_specials, fold_case in itertools.product((False, True), repeat=4):
                    rules = tuple(_compile(p, allow, decode_all, dollar_anchors, count_specials, fold_case)
                                  for allow, p in paths)
                    readings.append(_Reading(rules, decode_all, fold_case, tuple(sorted(signals.items()))))
        try:
            protego = Protego.parse(texts[0])
        except Exception:  # noqa: BLE001 - a robots.txt the second parser cannot read refuses everything
            protego = None
        robots = cls(list(dict.fromkeys(readings)), protego, token)
        if protego is None:
            robots.readings.append(_Reading((_Rule(False, ("",), False, 0, ""),), False, False, ()))
        return robots

    @property
    def signals(self) -> dict[str, str]:
        """Content-Signal values (draft-romm-aipref-contentsignals); a value of "no" in any reading wins."""
        merged: dict[str, str] = {}
        for reading in self.readings:
            for name, setting in reading.signals:
                if merged.get(name) != "no":
                    merged[name] = setting
        return merged

    def allows(self, url: str) -> bool:
        """Whether every reading, and the second parser, allow the URL. /robots.txt itself is always allowed
        (RFC 9309 2.2.2)."""
        if urllib.parse.urlsplit(url).path == "/robots.txt" and "?" not in url:
            return True
        if not all(reading.allows(url) for reading in self.readings):
            return False
        if self.protego is None:
            return True
        try:
            return bool(self.protego.can_fetch(url, self.token))
        except Exception:  # noqa: BLE001 - a URL the second parser cannot judge is refused
            return False

    def allows_by_own_rules(self, url: str) -> bool:
        """Whether every reading allows the URL, without the second parser (for tests that compare the two)."""
        return all(reading.allows(url) for reading in self.readings)

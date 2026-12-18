"""Pre-flight linter and scorer for technical LinkedIn briefings.

Enforces the editorial, anti-AI-detector, voice, and technical-grounding
standards defined in AGENTS.md.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

BANNED_WORDS = (
    "delve",
    "testament",
    "pivotal",
    "beacon",
    "game-changer",
    "tapestry",
    "crucial",
    "vital",
    "demystify",
    "unravel",
    "deep dive",
    "paramount",
    "underscores",
    "speaks volumes",
    "navigating",
    "fostering",
    "harnessing",
    "spearheading",
    "interplay",
    "synergy",
    "paradigm shift",
    "plethora",
    "myriad",
    "nuanced",
    "holistic",
    "seamlessly",
    "revolutionize",
    "fosters",
    "unpacks",
)

BANNED_PHRASES = (
    "in a world where",
    "here's the thing:",
    "here's the kicker:",
    "let that sink in",
    "at the end of the day",
    "fast forward to",
    "here's what caught my eye:",
    "want to know why?",
)

SYMMETRICAL_PREFIX_RE = re.compile(
    r"\*\*(?:\d+\.\s+The\s+[^*]+:|The\s+Lesson:|Why\s+It\s+Matters:|The\s+Takeaway:)\*\*",
    re.IGNORECASE,
)

# Common emoji / pictogram ranges
EMOJI_RE = re.compile(
    "["
    "\U0001f300-\U0001f9ff"
    "\U0001fa00-\U0001faff"
    "\u2600-\u26ff"
    "\u2700-\u27bf"
    "]+",
    flags=re.UNICODE,
)

UNIT_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:kW|MW|MJ|kWh|km/h|m/s|s|ms|V|A|mΩ|bar|mbar|kg/m³)\b")
CORPORATE_WE_RE = re.compile(r"\b(?:we|our|ours|us)\b", re.IGNORECASE)


@dataclass
class LintIssue:
    severity: str  # "error" or "warning"
    rule: str
    message: str


@dataclass
class LintResult:
    path: str
    char_count: int
    score: int
    passed: bool
    issues: list[LintIssue] = field(default_factory=list)


def lint_text(text: str, path: str = "<string>", max_chars: int = 3000) -> LintResult:
    """Lint and score a briefing text against AGENTS.md standards."""
    issues: list[LintIssue] = []
    score = 100
    char_count = len(text.strip())
    lower = text.lower()

    # 1. Character budget (AGENTS.md Section 6B: tight ~1,600-2,000 chars, hard cap 3,000)
    if char_count > max_chars:
        issues.append(
            LintIssue("error", "char_budget", f"Exceeds {max_chars} char limit ({char_count} chars).")
        )
        score -= 20
    elif char_count < 1400:
        issues.append(
            LintIssue("warning", "char_budget", f"Below 1,400 char minimum depth ({char_count} chars).")
        )
        score -= 5

    # 2. Banned AI vocabulary
    for word in BANNED_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", lower):
            issues.append(LintIssue("error", "banned_word", f"Banned AI word detected: '{word}'."))
            score -= 10

    # 3. Banned rhetorical framing
    for phrase in BANNED_PHRASES:
        if phrase in lower:
            issues.append(LintIssue("error", "banned_phrase", f"Banned framing detected: '{phrase}'."))
            score -= 10

    if re.search(r"it's not just about .+, it's about ", lower):
        issues.append(
            LintIssue("error", "banned_phrase", "Banned framing: 'It's not just about X, it's about Y'.")
        )
        score -= 10

    # 4. Em-dash cap (max 1)
    em_dashes = text.count("—")
    if em_dashes > 1:
        issues.append(
            LintIssue("error", "em_dash", f"Too many em-dashes ({em_dashes}); hard cap is 1.")
        )
        score -= 10
    elif em_dashes == 1:
        issues.append(
            LintIssue("warning", "em_dash", "1 em-dash used (prefer 0).")
        )

    # 5. Symmetrical bolded bullet prefixes
    if SYMMETRICAL_PREFIX_RE.search(text):
        issues.append(
            LintIssue("error", "symmetrical_prefix", "Formulaic bolded prefix detected (e.g. '**The Lesson:**').")
        )
        score -= 10

    # 6. Zero emojis
    if EMOJI_RE.search(text):
        issues.append(LintIssue("error", "emoji", "Emoji/pictogram detected; zero emojis allowed."))
        score -= 15

    # 7. Voice: first-person singular vs corporate "we"
    we_matches = CORPORATE_WE_RE.findall(text)
    if we_matches:
        issues.append(
            LintIssue(
                "warning",
                "voice",
                f"Found {len(we_matches)} corporate/plural pronoun(s) ({', '.join(sorted(set(w.lower() for w in we_matches)))}); prefer 'I' / 'my model'.",
            )
        )
        score -= 5

    # 8. Technical grounding (units)
    unit_hits = UNIT_RE.findall(text)
    if len(unit_hits) < 3:
        issues.append(
            LintIssue("warning", "technical_grounding", f"Low unit saturation ({len(unit_hits)} hits); include exact quantities with units.")
        )
        score -= 10

    # 9. LinkedIn formatting (AGENTS.md Section 6B: <=4 hashtags, plain text without backticks/asterisks)
    hashtags = re.findall(r"(?<!\w)#[A-Za-z0-9_]+", text)
    if len(hashtags) > 4:
        issues.append(
            LintIssue("warning", "hashtag_limit", f"Too many hashtags ({len(hashtags)}); AGENTS.md recommends <=4.")
        )
        score -= 5

    if "`" in text or re.search(r"(?<!\*)\*(?!\*)[^*\n]+\*(?!\*)", text):
        issues.append(
            LintIssue("warning", "markdown_syntax", "Raw markdown backticks or *asterisks* found; strip for LinkedIn plain text.")
        )
        score -= 5

    score = max(0, score)
    has_errors = any(i.severity == "error" for i in issues)
    return LintResult(
        path=path,
        char_count=char_count,
        score=score,
        passed=not has_errors,
        issues=issues,
    )


def lint_file(file_path: Path, max_chars: int = 3000) -> LintResult:
    """Read and lint a markdown briefing file."""
    text = file_path.read_text(encoding="utf-8")
    return lint_text(text, path=str(file_path), max_chars=max_chars)


def _print_result(res: LintResult) -> None:
    status = "PASS" if res.passed else "FAIL"
    print(f"[{status}] {res.path} | chars={res.char_count} | score={res.score}/100")
    for issue in res.issues:
        print(f"  - {issue.severity.upper()} ({issue.rule}): {issue.message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint technical briefings against AGENTS.md rules.")
    parser.add_argument("files", nargs="*", help="Markdown files to lint.")
    parser.add_argument("--all", action="store_true", help="Lint all .md files in briefings/.")
    parser.add_argument("--max-chars", type=int, default=3000, help="Maximum allowed characters.")
    args = parser.parse_args(argv)

    targets: list[Path] = []
    if args.all:
        excluded = {"technical_analysis.md"}
        targets = sorted(
            p for p in Path(__file__).resolve().parent.glob("*.md")
            if p.name not in excluded
        )
    elif args.files:
        targets = [Path(f) for f in args.files]
    else:
        parser.print_help()
        return 2

    any_failed = False
    for target in targets:
        res = lint_file(target, max_chars=args.max_chars)
        _print_result(res)
        if not res.passed:
            any_failed = True

    return 1 if any_failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
AI-Powered Product Feedback Analyzer
=====================================
Transforms unstructured customer feedback into prioritized, actionable
product insights using Claude's API.

Built as a portfolio piece for the Square APM Program application.

Author: Griffith Brandt
"""

import argparse
import csv
import json
import os
import sys
import textwrap
from datetime import datetime
from pathlib import Path

from anthropic import Anthropic, APIError, APIConnectionError, RateLimitError
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv()

MODEL = "claude-sonnet-4-20250514"
MAX_TOKENS = 4096

# ---------------------------------------------------------------------------
# AI Prompt Templates
# ---------------------------------------------------------------------------
# These prompts are intentionally visible and configurable so reviewers can
# evaluate the prompt-engineering approach.

ANALYSIS_SYSTEM_PROMPT = """\
You are a senior product manager's analytical assistant. Your job is to analyze
raw customer feedback for a point-of-sale (POS) product and return structured,
actionable insights that a PM could immediately use for sprint planning.

Be specific and evidence-based. Every claim should reference the feedback that
supports it. Think like a PM who needs to present these findings to stakeholders.
"""

ANALYSIS_USER_PROMPT = """\
Analyze the following {count} pieces of customer feedback for a POS system.

Return your analysis as a JSON object with EXACTLY this structure (no markdown
fences, no commentary, only valid JSON):

{{
  "entries": [
    {{
      "id": "<feedback id>",
      "category": "<Bug | Feature Request | UX Issue | Praise | Other>",
      "sentiment": "<Positive | Neutral | Negative>",
      "summary": "<one-sentence summary of this entry>",
      "severity": "<High | Medium | Low>"
    }}
  ],
  "themes": [
    {{
      "name": "<short theme name>",
      "description": "<1-2 sentence description>",
      "feedback_ids": ["<id>", "..."],
      "priority": "<High | Medium | Low>",
      "priority_rationale": "<why this priority, referencing frequency, severity, user impact>"
    }}
  ],
  "executive_summary": "<3-4 sentence overview a PM could paste into a Slack message>",
  "recommended_actions": [
    {{
      "action": "<specific product improvement>",
      "rationale": "<why this matters, referencing themes and feedback>",
      "effort": "<Small | Medium | Large>",
      "impact": "<High | Medium | Low>"
    }}
  ]
}}

CUSTOMER FEEDBACK:
{feedback}
"""

# ---------------------------------------------------------------------------
# Data Loading
# ---------------------------------------------------------------------------


def load_feedback_csv(filepath: str) -> list[dict]:
    """Load customer feedback from a CSV file.

    Expected columns: id, feedback, source (optional), date (optional).
    """
    path = Path(filepath)
    if not path.exists():
        print(f"Error: File not found: {filepath}")
        sys.exit(1)

    entries = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"id", "feedback"}
        if not required.issubset(set(reader.fieldnames or [])):
            print(f"Error: CSV must contain columns: {required}")
            sys.exit(1)
        for row in reader:
            entries.append(row)

    if not entries:
        print("Error: CSV file is empty.")
        sys.exit(1)

    return entries


def load_feedback_text(filepath: str) -> list[dict]:
    """Load feedback from a plain-text file (one entry per line)."""
    path = Path(filepath)
    if not path.exists():
        print(f"Error: File not found: {filepath}")
        sys.exit(1)

    entries = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if line:
                entries.append({"id": str(i), "feedback": line})

    if not entries:
        print("Error: Text file is empty.")
        sys.exit(1)

    return entries


def load_feedback(filepath: str) -> list[dict]:
    """Auto-detect file type and load feedback entries."""
    if filepath.lower().endswith(".csv"):
        return load_feedback_csv(filepath)
    return load_feedback_text(filepath)


# ---------------------------------------------------------------------------
# AI Analysis
# ---------------------------------------------------------------------------


def build_feedback_block(entries: list[dict]) -> str:
    """Format feedback entries into a readable block for the AI prompt."""
    lines = []
    for entry in entries:
        source = entry.get("source", "Unknown")
        date = entry.get("date", "N/A")
        lines.append(
            f"[ID {entry['id']}] ({source}, {date})\n{entry['feedback']}\n"
        )
    return "\n".join(lines)


def analyze_feedback(entries: list[dict], verbose: bool = False) -> dict:
    """Send feedback to Claude for analysis and return structured results.

    Raises SystemExit on unrecoverable API errors.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY not set. See .env.example for setup instructions.")
        sys.exit(1)

    client = Anthropic(api_key=api_key)
    feedback_block = build_feedback_block(entries)

    prompt = ANALYSIS_USER_PROMPT.format(
        count=len(entries),
        feedback=feedback_block,
    )

    if verbose:
        print(f"\n📡  Sending {len(entries)} feedback entries to Claude ({MODEL})...")

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=ANALYSIS_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
    except APIConnectionError:
        print("Error: Could not connect to the Anthropic API. Check your internet connection.")
        sys.exit(1)
    except RateLimitError:
        print("Error: API rate limit hit. Please wait a moment and try again.")
        sys.exit(1)
    except APIError as e:
        print(f"Error: Anthropic API returned an error: {e}")
        sys.exit(1)

    raw = response.content[0].text.strip()

    # Strip markdown fences if the model wraps its output
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
    if raw.endswith("```"):
        raw = raw.rsplit("```", 1)[0]
    raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print("Error: Claude returned invalid JSON. Raw response saved to _debug_response.txt")
        Path("_debug_response.txt").write_text(raw, encoding="utf-8")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Terminal Output
# ---------------------------------------------------------------------------

CATEGORY_ICONS = {
    "Bug": "🐛",
    "Feature Request": "💡",
    "UX Issue": "🎨",
    "Praise": "⭐",
    "Other": "📝",
}

PRIORITY_COLORS = {
    "High": "\033[91m",    # red
    "Medium": "\033[93m",  # yellow
    "Low": "\033[92m",     # green
}
RESET = "\033[0m"


def colored(text: str, priority: str) -> str:
    """Wrap text in ANSI color codes based on priority level."""
    code = PRIORITY_COLORS.get(priority, "")
    return f"{code}{text}{RESET}" if code else text


def print_dashboard(analysis: dict, entry_count: int) -> None:
    """Render a readable summary dashboard in the terminal."""
    entries = analysis.get("entries", [])
    themes = analysis.get("themes", [])
    actions = analysis.get("recommended_actions", [])
    summary = analysis.get("executive_summary", "")

    # Header
    print("\n" + "=" * 70)
    print("   📊  PRODUCT FEEDBACK ANALYSIS REPORT")
    print("=" * 70)

    # Executive summary
    print(f"\n{'─' * 70}")
    print("  EXECUTIVE SUMMARY")
    print(f"{'─' * 70}")
    for line in textwrap.wrap(summary, width=66):
        print(f"  {line}")

    # Category breakdown
    print(f"\n{'─' * 70}")
    print("  FEEDBACK BREAKDOWN")
    print(f"{'─' * 70}")
    cats: dict[str, int] = {}
    sents: dict[str, int] = {}
    for e in entries:
        cats[e["category"]] = cats.get(e["category"], 0) + 1
        sents[e["sentiment"]] = sents.get(e["sentiment"], 0) + 1

    print(f"\n  Total entries analyzed: {entry_count}\n")
    print("  By Category:")
    for cat, count in sorted(cats.items(), key=lambda x: -x[1]):
        icon = CATEGORY_ICONS.get(cat, "📝")
        bar = "█" * count
        print(f"    {icon} {cat:<18} {bar} ({count})")

    print("\n  By Sentiment:")
    sent_icons = {"Positive": "😀", "Neutral": "😐", "Negative": "😞"}
    for sent, count in sorted(sents.items(), key=lambda x: -x[1]):
        icon = sent_icons.get(sent, "•")
        bar = "█" * count
        print(f"    {icon} {sent:<18} {bar} ({count})")

    # Themes
    print(f"\n{'─' * 70}")
    print("  KEY THEMES (ranked by priority)")
    print(f"{'─' * 70}")
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    for i, theme in enumerate(
        sorted(themes, key=lambda t: priority_order.get(t["priority"], 3)), start=1
    ):
        tag = colored(f"[{theme['priority']}]", theme["priority"])
        print(f"\n  {i}. {theme['name']}  {tag}")
        for line in textwrap.wrap(theme["description"], width=62):
            print(f"     {line}")
        print(f"     Referenced in: feedback {', '.join(theme['feedback_ids'])}")

    # Recommended actions
    print(f"\n{'─' * 70}")
    print("  RECOMMENDED ACTIONS")
    print(f"{'─' * 70}")
    for i, action in enumerate(actions, start=1):
        impact_tag = colored(f"[Impact: {action['impact']}]", action["impact"])
        print(f"\n  {i}. {action['action']}  {impact_tag}")
        print(f"     Effort: {action['effort']}")
        for line in textwrap.wrap(action["rationale"], width=62):
            print(f"     {line}")

    print("\n" + "=" * 70)
    print()


# ---------------------------------------------------------------------------
# Markdown Report Export
# ---------------------------------------------------------------------------


def export_markdown(analysis: dict, entry_count: int, output_path: str) -> None:
    """Export the full analysis as a clean markdown report."""
    entries = analysis.get("entries", [])
    themes = analysis.get("themes", [])
    actions = analysis.get("recommended_actions", [])
    summary = analysis.get("executive_summary", "")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    cats: dict[str, int] = {}
    sents: dict[str, int] = {}
    for e in entries:
        cats[e["category"]] = cats.get(e["category"], 0) + 1
        sents[e["sentiment"]] = sents.get(e["sentiment"], 0) + 1

    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    sorted_themes = sorted(themes, key=lambda t: priority_order.get(t["priority"], 3))

    lines = [
        f"# Product Feedback Analysis Report",
        f"*Generated {timestamp} | {entry_count} entries analyzed*\n",
        "## Executive Summary\n",
        f"{summary}\n",
        "## Feedback Breakdown\n",
        "| Category | Count |",
        "|----------|-------|",
    ]
    for cat, count in sorted(cats.items(), key=lambda x: -x[1]):
        lines.append(f"| {cat} | {count} |")

    lines += [
        "",
        "| Sentiment | Count |",
        "|-----------|-------|",
    ]
    for sent, count in sorted(sents.items(), key=lambda x: -x[1]):
        lines.append(f"| {sent} | {count} |")

    lines += ["", "## Key Themes\n"]
    for i, theme in enumerate(sorted_themes, start=1):
        lines.append(f"### {i}. {theme['name']}  `{theme['priority']} Priority`\n")
        lines.append(f"{theme['description']}\n")
        lines.append(f"*Referenced in feedback: {', '.join(theme['feedback_ids'])}*\n")
        lines.append(f"> **Why this priority:** {theme['priority_rationale']}\n")

    lines += ["## Recommended Actions\n"]
    lines.append("| # | Action | Impact | Effort | Rationale |")
    lines.append("|---|--------|--------|--------|-----------|")
    for i, a in enumerate(actions, start=1):
        rationale = a["rationale"].replace("\n", " ")
        lines.append(f"| {i} | {a['action']} | {a['impact']} | {a['effort']} | {rationale} |")

    lines += [
        "",
        "## Individual Feedback Classification\n",
        "| ID | Category | Sentiment | Severity | Summary |",
        "|----|----------|-----------|----------|---------|",
    ]
    for e in entries:
        lines.append(
            f"| {e['id']} | {e['category']} | {e['sentiment']} | {e['severity']} | {e['summary']} |"
        )

    lines.append(
        "\n---\n*Report generated by [AI Feedback Analyzer]"
        "(https://github.com/griffithbrandt/feedback-analyzer)*\n"
    )

    Path(output_path).write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Analyze customer feedback with AI and generate product insights.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            examples:
              python main.py sample_feedback.csv
              python main.py feedback.txt --output report.md --verbose
        """),
    )
    parser.add_argument(
        "input",
        help="Path to feedback file (.csv or .txt)",
    )
    parser.add_argument(
        "-o", "--output",
        default="report.md",
        help="Path for the markdown report (default: report.md)",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show additional progress info",
    )
    parser.add_argument(
        "--json",
        metavar="PATH",
        help="Also save the raw JSON analysis to a file",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # 1. Load data
    entries = load_feedback(args.input)
    print(f"\n✅  Loaded {len(entries)} feedback entries from {args.input}")

    # 2. Run AI analysis
    analysis = analyze_feedback(entries, verbose=args.verbose)
    print("✅  Analysis complete")

    # 3. Print terminal dashboard
    print_dashboard(analysis, len(entries))

    # 4. Export markdown report
    export_markdown(analysis, len(entries), args.output)
    print(f"📄  Markdown report saved to {args.output}")

    # 5. Optionally export raw JSON
    if args.json:
        Path(args.json).write_text(
            json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"📋  Raw JSON saved to {args.json}")

    print()


if __name__ == "__main__":
    main()

# 📊 AI-Powered Product Feedback Analyzer

A CLI tool that uses Claude's API to transform unstructured customer feedback into categorized, prioritized, and actionable product insights. The kind of analysis a PM would normally spend hours doing manually, done in seconds.

## Why I Built This

Product managers drown in customer feedback. App reviews, support tickets, NPS surveys, social media: it all piles up in spreadsheets. The real work isn't collecting feedback; it's synthesizing hundreds of unstructured comments into a prioritized roadmap that engineering can act on.

This tool automates that synthesis. Feed it raw customer feedback, and it returns categorized issues, cross-cutting themes, severity rankings, and a prioritized list of recommended product improvements.

## How It Works

```
┌─────────────────┐     ┌──────────────────────┐     ┌─────────────────────┐
│   Raw Feedback   │────▶│   Claude Analysis     │────▶│   Structured Output  │
│  (.csv or .txt)  │     │                      │     │                     │
│                  │     │  • Categorization     │     │  • Terminal dashboard│
│  Bug reports     │     │  • Sentiment analysis │     │  • Markdown report   │
│  Feature asks    │     │  • Theme extraction   │     │  • JSON export       │
│  UX complaints   │     │  • Priority scoring   │     │  • Action items      │
│  Praise          │     │  • Action generation  │     │                     │
└─────────────────┘     └──────────────────────┘     └─────────────────────┘
```

Each feedback entry is classified by **category** (Bug, Feature Request, UX Issue, Praise), **sentiment**, and **severity**. The tool then identifies recurring themes across all entries, ranks them by frequency and impact, and generates specific product recommendations with effort/impact estimates.

## Technical Stack

- **Python 3.8+** - core application
- **Anthropic Claude API** (`claude-sonnet-4`) - AI analysis engine
- **Structured prompt engineering** - prompts designed to return reliable JSON with evidence-based reasoning
- **python-dotenv** - secure API key management

## Setup

```bash
# Clone the repo
git clone https://github.com/griffithbrandt/feedback-analyzer.git
cd feedback-analyzer

# Install dependencies
pip install -r requirements.txt

# Configure your API key
cp .env.example .env
# Edit .env and add your Anthropic API key
```

## Usage

```bash
# Analyze the included sample data (POS system feedback)
python main.py sample_feedback.csv

# Save report to a custom path
python main.py sample_feedback.csv --output analysis_jan.md

# Verbose mode + JSON export
python main.py sample_feedback.csv --verbose --json raw_analysis.json

# Analyze a plain text file (one feedback entry per line)
python main.py my_reviews.txt
```

## Sample Output

Running against the included `sample_feedback.csv` (20 POS customer feedback entries) produces:

```
======================================================================
   📊  PRODUCT FEEDBACK ANALYSIS REPORT
======================================================================

──────────────────────────────────────────────────────────────────────
  EXECUTIVE SUMMARY
──────────────────────────────────────────────────────────────────────
  Analysis of 20 feedback entries reveals critical reliability issues
  (crashes, offline sync failures) that are actively causing lost
  sales, alongside strong demand for split payments, kitchen displays,
  and loyalty programs. The product's analytics and invoicing features
  are well-loved. Immediate engineering focus should target the crash
  bugs and offline mode before pursuing feature expansion.

──────────────────────────────────────────────────────────────────────
  FEEDBACK BREAKDOWN
──────────────────────────────────────────────────────────────────────

  Total entries analyzed: 20

  By Category:
    🐛 Bug                ██████ (6)
    💡 Feature Request     █████ (5)
    🎨 UX Issue            ████ (4)
    ⭐ Praise              █████ (5)

  By Sentiment:
    😞 Negative            ██████████ (10)
    😀 Positive            ██████ (6)
    😐 Neutral             ████ (4)

──────────────────────────────────────────────────────────────────────
  KEY THEMES (ranked by priority)
──────────────────────────────────────────────────────────────────────

  1. System Reliability & Crashes  [High]
     Terminal freezes and crashes during peak hours are directly
     causing lost revenue for merchants.
     Referenced in: feedback 1, 5, 17

  2. Offline Mode & Data Sync      [High]
     Unreliable offline transactions leading to duplicate charges
     and lost data for merchants in low-connectivity areas.
     Referenced in: feedback 10
     ...
```

The tool also exports a full **markdown report** with tables, theme breakdowns, and an action-item matrix.

## Future Enhancements

- **Trend analysis over time** - track how themes shift across weekly/monthly feedback batches to measure whether shipped fixes actually resolve customer pain
- **Slack/email integration** - auto-deliver weekly insight digests to product and engineering channels so feedback loops stay tight
- **Multi-source ingestion** - pull directly from Zendesk, App Store reviews, or NPS platforms via API connectors instead of requiring manual CSV exports

## About

Built by a product-minded engineer who believes the best PMs ship tools, not just specs. This project demonstrates building with AI to solve a real PM workflow problem: turning the noise of customer feedback into signal that drives better product decisions.

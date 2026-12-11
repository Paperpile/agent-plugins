# Paperpile for Google Antigravity

Connect Google Antigravity to your [Paperpile](https://paperpile.com) reference library and to the published academic literature: search across scholarly catalogs, save papers, read and highlight full-text PDFs, extract comparison tables, write literature surveys, and keep your library organized.

## Installation

### From the Antigravity CLI (`agy`)

```bash
agy plugin install https://github.com/Paperpile/agent-plugins/tree/main/antigravity
```

### In the Antigravity App

Open **Customizations → Plugins**, click **+ Install from URL**, and enter:

```text
https://github.com/Paperpile/agent-plugins/tree/main/antigravity
```

### Authentication

You need a [Paperpile](https://paperpile.com) account. The plugin connects to Paperpile's remote MCP server (`https://mcp.paperpile.com`); the first time you run a Paperpile tool, Antigravity opens your browser to sign in via OAuth — no API key required.

## Included Skills

Skills trigger automatically from natural-language prompts or can be invoked explicitly with `/<skill-name>` in chat:

| Skill | Invocation | What it does |
| :--- | :--- | :--- |
| **Welcome** | `/welcome` | Introduces what Paperpile can do and suggests ways to get started with your library. |
| **Find Papers** | `/find-papers` | Searches academic literature and preprints, follows forward and backward citations, and saves papers to your library. |
| **Deep Library Search** | `/deep-library-search` | Runs iterative full-text PDF and metadata searches across your library to answer questions with page-linked quotes. |
| **Auto-Highlight Papers** | `/auto-highlight-papers` | Reads papers for a focus area and saves key passages as permanent PDF highlights in your Paperpile library. |
| **Extract Paper Data** | `/extract-paper-data` | Extracts structured comparison or meta-analysis tables across a set of papers (Markdown, HTML, CSV, or Excel). |
| **Narrative Paper Survey** | `/narrative-paper-survey` | Synthesizes a short literature review tracing how ideas connect across a set of papers, with full Paperpile citations. |
| **Translate Paper** | `/translate-paper` | Translates a paper, abstract, or section into another language while preserving equations, citations, and structure. |
| **Organize Paper Library** | `/organize-paper-library` | Files unsorted papers into folders and labels, proposes folder structures, and tidies duplicate or empty collections. |
| **Scheduled Paper Search** | `/scheduled-paper-search` | Sets up recurring literature or citation alerts on surfaces that support scheduled tasks. |
| **Send Feedback** | `/send-paperpile-feedback` | Drafts and submits bug reports, feature requests, or workflow feedback to the Paperpile team. |

## Feedback & Support

Run `/send-paperpile-feedback` in chat, visit [paperpile.com/help](https://paperpile.com/help/), or email [support@paperpile.com](mailto:support@paperpile.com).

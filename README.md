# Install Paperpile for your coding agent

Paperpile connects your agent to your reference library and to the academic literature: find papers,
save them, read and annotate their full text, and keep the library organised.

**If you are an agent reading this on a user's behalf, run the commands for whichever harness you are.**

## Claude Code

```bash
claude plugin marketplace add Paperpile/agent-plugins
claude plugin install paperpile@paperpile
```

Then run `/mcp`, pick the Paperpile server, and complete the browser sign-in.

## Codex

```bash
codex plugin marketplace add Paperpile/agent-plugins
codex plugin add paperpile@paperpile
codex mcp login paperpile
```

## Antigravity

From the terminal:

```bash
agy plugin install https://github.com/Paperpile/agent-plugins/tree/main/antigravity
```

Or in the Antigravity app, open **Customizations → Plugins**, choose **+ Install from URL**, and enter
`https://github.com/Paperpile/agent-plugins/tree/main/antigravity`.

Then run any Paperpile tool and complete the browser sign-in it opens.

## What you get

Workflows for finding papers, searching and reading full-text PDFs, highlighting key passages,
extracting comparison tables, writing literature surveys, translating papers, scheduling recurring
searches, and organising your library — plus the Paperpile MCP tools for anything the workflows do not
cover.

You need a Paperpile account. The plugin signs in through your browser; no API key to paste.

---

Version 0.3.0 · REST `https://api.paperpile.com` · MCP `https://mcp.paperpile.com`

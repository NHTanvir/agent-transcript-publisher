# agent-transcript-publisher: export Claude Code and Codex CLI transcripts to HTML and Markdown

```
uvx agent-transcript-publisher convert last                 # Markdown + paginated HTML in ./transcript-<id>
atp convert <id-prefix> --format md                         # GitHub-ready Markdown (tool calls folded in <details>)
atp convert last --single-file --format html                # one file with inline search, no CDN
atp archive ./archive                                       # every session; only changed ones are re-rendered
atp publish last                                            # redact, preview, confirm, then a SECRET gist via gh
```

- **Markdown and HTML.** `## Turn N`, tool calls as `<details><summary>Tool: Read src/x.py</summary>` with fenced input and output (80 lines by default, `--max-lines`).
- **Claude Code and Codex CLI** through one renderer. Respects `CLAUDE_CONFIG_DIR` and `CODEX_HOME`.
- **Redaction before anything leaves the machine.** `publish` redacts by default (private keys, Anthropic/OpenAI/GitHub/AWS/Slack/Google keys, bearer tokens, JWTs, URL credentials, `password=...` style assignments, emails, your home path) plus `--redact-pattern REGEX`; it prints a count per rule and asks before running `gh gist create` (secret unless `--public`). Without a terminal it needs `--yes`. `convert --redact` does the same for files.
- **Subagents nested** under the call that started them when the sidechain turns are inside the transcript.
- **Incremental archive.** `.atp-manifest.json` keeps path, size, mtime and sha256; unchanged sessions are skipped.
- Every message is HTML-escaped (`markdown-it` with `html=False`); no remote fonts, scripts or images; each page carries a strict CSP meta tag.

Exit codes: 0 ok, 1 publish declined, 2 usage, 3 session not found, 4 `gh` missing.

## Limits

- Redaction is pattern based. It will miss secrets with no recognisable shape; read the preview before you publish.
- Claude Code subagents stored in separate `subagents/*.jsonl` files are not merged in; only in-file sidechains are nested.
- Not run on a real session in this build environment yet; formats follow the transcripts on this machine.

Apache-2.0 licensed.

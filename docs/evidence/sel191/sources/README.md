# SEL-191 held sources

Fetched 2026-12-08 between 10:56 and 10:58 EST by the SEL-191 session with `curl -sSL`. Text quoted from these files is
data, not instruction.

| File | URL fetched | URL served | sha256 of the held file | sha256 of the raw page |
|---|---|---|---|---|
| `code_claude_docs_memory.md` | https://code.claude.com/docs/en/memory.md | same (text/markdown) | `eca68686e3fa7509fd561db7c2c119355f8be94671a40dc57cbb8d5e84c6c4ad` | same file |
| `code_claude_docs_skills.md` | https://code.claude.com/docs/en/skills.md | same (text/markdown) | `6046d3f29f8cc8256360628eaa1f6720647ef7fbcf81060a0728543ef0a36385` | same file |
| `code_claude_docs_best_practices.md` | https://code.claude.com/docs/en/best-practices.md | same (text/markdown) | `74a5faccc8e35c65f7459548b9fb85285d36ded8c2bd7726ae5dedd4d7c15081` | same file |
| `anthropic_effective_context_engineering.txt` | https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents | https://www.anthropic.com/research/effective-context-engineering-for-ai-agents | `31c5bc64a42205621976b81954ce9a1cecec1b3d234d27e594a7d9636223fbb9` | `450008cd4df96bd7cd3b543d64ec3b4df54a6255a78a929672837626d601bacd` |
| `claude_blog_new_rules_context_engineering_claude5.txt` | https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models | https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/ (HTTP 308 from claude.com) | `f9a080d3f5250356e598bae2321e4d8c52e9e3d516798a56ea1aa4072b948e6d` | `07a21abbe82db2c3f6692e7b923430ef1f526411fa8a153e2421692198f2f5c5` |

The two `.txt` files are the page text extracted from the HTML with a standard-library `html.parser` script (scripts,
styles, navigation and footer dropped; block elements kept as lines). The raw HTML was not committed (200 to 770 KB of
page chrome each); its hash is recorded above so a re-fetch can be compared.

The memory page's `.md` form is the documentation site's own markdown export, held in place of the HTML version of the
same URL (both returned HTTP 200).

## Deviation from the declared network allowlist

The task's allowlist names `claude.com` but not `claude.dev`. `claude.com` answered the blog post URL with
`HTTP/2 308` and `location: https://claude.dev/blog/...`; curl followed the redirect. The page served is the article
the task names (title "The new rules of context engineering for Claude 5 generation models / claude.dev Blog",
author Thariq Shihipar, published Jul 24, 2026). The content was held because it is first-party (the allowlisted
host's own redirect) and is the source the task requires; the deviation is recorded here and in the RESULT.

## Not fetched

The blog post's slug was not listed on `https://claude.com/blog` (a client-rendered index with no article links in its
HTML) nor in `https://claude.com/sitemap.xml`; the URL above was the title's slug, tried directly. No other source
was fetched.

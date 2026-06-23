# SA Property Research Agent

Watches a Gmail inbox for incoming property-listing emails (e.g. Property24
alerts), researches each property as a South African buy-to-let investment
(cold, numbers-first, evidence-led), and posts a structured report to
**Discord** — also saved to `reports/` (and optionally emailed).

> Gmail is the **input trigger**; Discord is the **output channel**.

## License

MIT — see [LICENSE](LICENSE).

## How it works

```
Gmail inbox ──poll──▶ keyword filter ──▶ extractor (Gemini) ──▶ JSON details
                                                                    │
   reports/*.md ◀── save ◀── report ◀── research agent (Gemini + Tavily + listing fetch)
        │
   Discord (webhook) ◀── send   [+ optional email copy]
```

- **Orchestration:** LangChain tool-calling agent (`create_agent`, LangGraph)
- **LLM:** Google Gemini (`gemini-3.5-flash` by default; set `GEMINI_MODEL=gemini-3.1-pro-preview` for deeper reasoning)
- **Web search:** Tavily
- **Delivery:** Discord webhook (markdown, auto-split under the 2000-char limit); optional email copy via Gmail API
- **Trigger:** polling loop (default every 5 min)

## Setup

1. **Python deps**
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Secrets** — copy and fill in:
   ```bash
   cp .env.example .env
   ```
   Set `GOOGLE_API_KEY`, `TAVILY_API_KEY`, and `DISCORD_WEBHOOK_URL`.
   `REPORT_RECIPIENT` is optional — set it only if you also want an email copy.

3. **Discord webhook (one-time)**
   - In Discord: **Server Settings → Integrations → Webhooks → New Webhook**
   - Pick the channel, **Copy Webhook URL**, paste into `DISCORD_WEBHOOK_URL`

4. **Gmail OAuth (one-time)**
   - [console.cloud.google.com](https://console.cloud.google.com) → new project → enable **Gmail API**
   - Create **OAuth2 credentials → Desktop app** → download `credentials.json` into the project root
   - First run opens a browser to authorise; `token.json` is then saved automatically
   - The `property-agent-done` label is created automatically on first label write

## Run

```bash
python main.py --check  # verify Gemini / Tavily / Discord / Gmail wiring
python main.py --test   # run the bundled sample property end-to-end (no Gmail)
python main.py          # start the polling loop
```

Run `--check` first — it confirms each external service is reachable (and
flags Gmail if `credentials.json` is not yet set up) without sending anything.

`--test` is the fastest way to verify your `GOOGLE_API_KEY` and `TAVILY_API_KEY`
work and that reports generate correctly.

## Project layout

| File | Role |
|---|---|
| `main.py` | Polling loop + `--test` mode |
| `pipeline.py` | classify → extract → research → save |
| `agent.py` | Tool-calling research agent |
| `config.py` | Env loading + startup validation |
| `prompts/extractor.py` | Step 1 — extract property JSON |
| `prompts/researcher.py` | Step 2 — investment-analyst system prompt |
| `tools/gmail_auth.py` | Shared Gmail OAuth2 service |
| `tools/gmail_reader.py` | Read inbox, label processed emails |
| `tools/discord_sender.py` | Post the report to Discord (chunked markdown) |
| `tools/gmail_sender.py` | Optional email copy of the report |
| `tools/web_search.py` | Tavily search tool |
| `tools/property_fetcher.py` | Fetch + parse listing URLs |
| `reports/` | Saved Markdown reports |

## Notes

- Secrets live in `.env`, `credentials.json`, `token.json` — all gitignored.
- Processed emails are labelled `property-agent-done` so they are never reprocessed,
  even if a single email fails.
- This tool is not financial advice; reports say so explicitly.

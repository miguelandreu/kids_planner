# Kids Planner

An AI agent that emails a weekend plan for families with young children. Every Thursday around noon (Madrid time) it:

1. Fetches the Friday–Sunday weather forecast from [Open-Meteo](https://open-meteo.com/) (free, no API key).
2. Searches the web for kids' activities in Alcobendas, San Sebastián de los Reyes, Tres Cantos and northern Madrid.
3. Writes a summary (forecast + plans by day and morning/afternoon) as structured output, which plain Python code then emails to a fixed list of recipients.

Built with the [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/). The agent's instructions live in [`prompts.py`](src/kids_planner/prompts.py) and are written in Spanish.

## Project layout

```
src/kids_planner/
  kids_planner.py       # entrypoint: runs the agent, sends its email, sets the exit code
  prompts.py            # agent instructions
  weather_tool.py       # get_weekend_weather tool (Open-Meteo)
  email_sender_tool.py  # send_email function (SMTP), called by code, not by the agent
  preparation.ipynb     # exploration notebook
tests/                  # unit tests + live Open-Meteo tests
.github/workflows/
  weekly-plans.yml      # Thursday cron
  ci.yml                # tests on push / pull request
```

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)

## Setup

```bash
uv sync
```

Then create a `.env` file in the project root (it is git-ignored) with the variables below.

### Configuration

Set these as environment variables (a local `.env` file is loaded automatically):

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | yes | OpenAI API key |
| `OPENAI_MODEL` | no | Model name (defaults to `gpt-6-luna`) |
| `SMTP_HOST` | yes* | SMTP server, e.g. `smtp.gmail.com` |
| `SMTP_PORT` | no | `587` (STARTTLS, default) or `465` (implicit TLS) |
| `SMTP_USERNAME` | yes* | SMTP login |
| `SMTP_PASSWORD` | yes* | SMTP password. For Gmail use an [App Password](https://support.google.com/accounts/answer/185833) |
| `EMAIL_FROM` | no | Sender, defaults to `SMTP_USERNAME` |
| `EMAIL_RECIPIENTS` | yes* | Comma- or semicolon-separated list |
| `DRY_RUN` | no | `1` prints the email instead of sending it |

\* Not needed in dry-run mode (except that `OPENAI_API_KEY` is always required).

Recipients come only from `EMAIL_RECIPIENTS`, so the model cannot send mail anywhere else. The email content is not trusted either: the HTML part is cleaned with an allow-list (basic tags, http/https links only, no images, scripts or forms), and if nothing visible is left only the plain-text part is sent. Link hosts are NOT checked against the search results, so a link to an attacker-chosen http(s) site can still get through. All recipients receive a single message and can see each other.

### Why sending is not an agent tool

The agent only *writes* the email: its final output is a `WeekendPlanEmail` (`has_plans`, `subject`, `body`, `html_body`). `main()` then calls `send_email` once, as ordinary code. Compared with exposing `send_email` as a tool, this:

- saves one full model turn per run (after a tool call the model has to be called again with the whole conversation, including the web search results, just to acknowledge the send) and the tool schema in every request;
- avoids paying twice for the email text (once as tool arguments, again when the model restates it in its final answer);
- makes sending deterministic: exactly one email per run, no retries driven by the model, and the exit code comes from the real send result instead of parsing the agent's reply.

## Usage

```bash
# Print the email instead of sending it
uv run kids-planner --dry-run

# Run for real
uv run kids-planner
```

`python -m kids_planner.kids_planner` is equivalent. Running the file directly (`python src/kids_planner/kids_planner.py`) is not supported because the package uses relative imports.

### Exit codes

| Situation | Exit code |
|---|---|
| Email sent (or dry-run printed it) | `0` |
| Email not sent because the agent returned `has_plans: false` | `0` |
| Any exception (weather API, SMTP, invalid recipients, empty subject/body, max turns…) | `1` |

The agent is limited to 25 turns (`MAX_TURNS` in `kids_planner.py`). Only one email can be sent per run, because the code calls `send_email` exactly once after the agent finishes.

## Tests

```bash
uv run pytest                        # everything, including live Open-Meteo calls
uv run pytest -m "not integration"   # offline unit tests only
```

Unit tests mock SMTP and Open-Meteo. Tests marked `integration` call the real Open-Meteo API to verify the response format the weather tool depends on; they fail without network access.

## Deployment (GitHub Actions)

### Weekly run

[`weekly-plans.yml`](.github/workflows/weekly-plans.yml) runs every Thursday at 10:00 UTC, which is 12:00 in Madrid during summer time and 11:00 during winter time. Scheduled runs can be delayed by a few minutes by GitHub.

It can also be launched manually from the **Actions** tab. Manual runs default to **dry run**; untick `dry_run` to actually send the email.

Configure in *Settings → Secrets and variables → Actions*:

- Secrets: `OPENAI_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM`, `EMAIL_RECIPIENTS`
- Variable (optional): `OPENAI_MODEL`

The job has a 20-minute timeout. Scheduled workflows on repositories with no activity for 60 days are disabled by GitHub; re-enable them from the Actions tab if that happens.

### CI

[`ci.yml`](.github/workflows/ci.yml) runs the test suite on every push to `main` and on every pull request. To make it a gate, enable branch protection on `main` and require the `CI / test` check.

## Disclaimer

The generated emails state that they were written by a virtual assistant and that information may be inaccurate. Plans come from web search; always verify details before going.

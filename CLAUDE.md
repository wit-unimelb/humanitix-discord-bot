
# Project: Humanitix Discord Bot

## What this project does
A Discord bot that interfaces with the Humanitix ticketing API. It lets Discord users query event info and manage ticket capacity.

## Key files
- `bot.py` — original bot file (message-based commands, being replaced)
- `bot_reborn.py` — new bot file with slash commands (active development)
- `humanitix.py` — Humanitix API client class

## Current goal
Migration to slash commands is underway. `/list_events` and `/event_details` are implemented with autocomplete.

## Bot commands
| Slash command | Description |
|---|---|
| `/list_events [year]` | Lists events for a given year (defaults to current year) |
| `/event_details event_name:` | Shows full details for a specific event (with autocomplete) |
| `/ticket_status event:` | Shows tickets remaining (to be implemented) |
| `/update_capacity event: capacity:` | Updates ticket capacity (to be implemented) |

## Tech stack
- Python 3.13
- discord.py 2.4+ (upgraded to fix `audioop` removal in Python 3.13)
- python-dotenv for secrets
- Virtual environment: `venv/`

## Setup
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Patterns and conventions
- Use `discord` logger: `logging.getLogger("discord")`
- Docstrings use **Google style**
- Private helper methods prefixed with `_` (e.g. `_format_dt`)
- Inline comments go above the line they describe, not at function top
- Discord message limit is 2000 chars — use Embeds or truncate for long output
- Use code blocks with monospace padding for table-style output in Discord
- Sync slash commands inside `on_ready` with `await self.tree.sync(guild=guild)`
- Guild-specific sync (`guild=GUILD_ID`) propagates changes faster during development

## Autocomplete pattern
```python
async def event_name_autocomplete(interaction: discord.Interaction, current: str):
    data = humanitix.get_all_events()
    events = data.get("events", [])
    return [
        app_commands.Choice(name=e.get("name", "Unnamed"), value=e.get("name", "Unnamed"))
        for e in events
        if current.lower() in e.get("name", "").lower()
    ][:25]  # Discord caps autocomplete at 25 choices

@client.tree.command(...)
@app_commands.autocomplete(event_name=event_name_autocomplete)
async def my_command(interaction: discord.Interaction, event_name: str):
    ...
```

## Key gotchas
- `intents.message_content = True` is NOT needed for slash commands
- `audioop` was removed in Python 3.13 — fix: `pip install --upgrade discord.py`
- After upgrading packages: `pip freeze > requirements.txt`
- Do NOT import from `bot.py` in `bot_reborn.py` — it runs the entire file including `bot.run()`
- Regex for dates: `r"\d{4}-\d{2}-\d{2}"` — avoid stray `{` at the start
- `dict.get(key, default)` — second argument is the fallback value, not a second key

## Discord Developer Portal reminders
- Slash commands need to be registered/synced to appear in Discord
- Must enable privileged intents there if using `message_content`

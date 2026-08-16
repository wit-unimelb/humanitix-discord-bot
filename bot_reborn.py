from datetime import datetime
import os
from dotenv import load_dotenv
import discord
from discord.ext import commands
from discord import app_commands
import logging

from humanitix import Humanitix

logger = logging.getLogger("discord")

load_dotenv()

humanitix = Humanitix()

token = os.getenv("BOT_TOKEN")
if not token:
    raise RuntimeError(
        "BOT_TOKEN is missing. Add it to your .env file or hosting environment."
    )

class Client(commands.Bot):
    async def on_ready(self):
        logger.info(f"Bot is running. Logged on as {self.user}")

        try:

            # displays changes faster
            guild = discord.Object(id=739065896403730483)
            synced = await self.tree.sync(guild=guild)

            logger.info(f"Synced {len(synced)} commands to guild {guild.id}")

        except Exception as e:
            logger.error(f"Error syncing commands: {e}")



# specifies what events discord gives visibility to
intents = discord.Intents.default()
intents.message_content = True
client = Client(command_prefix="!", intents=intents)


# necessary in development so that changes propagate quickly
GUILD_ID = discord.Object(id=739065896403730483)


@client.tree.command(name="list_events", description="List all events", guild=GUILD_ID)
async def list_events(interaction: discord.Interaction, year: int = None):
    """List all the events in a given year, if no year is specified, the current year is used

    Args:
        interaction: Discord interaction object
        year: Year of events

    """
    if year is None:
        year = datetime.now().year

    msg = humanitix.list_events(year)
    logger.info(msg)
    await interaction.response.send_message(msg)


async def event_name_autocomplete(interaction: discord.Interaction, current: str):
    """Autocomplete callback that filters events by the user's current input

    Args:
        interaction: Discord interaction object
        current: User text typed so far

    Returns:
        A list of up to 25 matching event name choices

    """
    data = humanitix.get_all_events()
    events = data.get("events", [])
    return [
        app_commands.Choice(name=e.get("name", "Unnamed"), value=e.get("name", "Unnamed"))
        for e in events
        if current.lower() in e.get("name", "").lower()
    ][:25]


@client.tree.command(name="event_details", description="Show event details", guild=GUILD_ID)
@app_commands.autocomplete(event_name=event_name_autocomplete)
async def event_details(interaction: discord.Interaction, event_name: str):
    """Gets the event details of a given event and sends the response to discord

    Args:
        interaction: Discord interaction object
        event_name: event name

    """
    msg = humanitix.show_event_details_by_name(event_name)
    logger.info(msg)
    await interaction.response.send_message(msg)


client.run(token)
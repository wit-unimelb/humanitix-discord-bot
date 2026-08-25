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


@client.tree.command(name="help", description="Show available commands", guild=GUILD_ID)
async def help_command(interaction: discord.Interaction):
    """Sends an overview of all available bot commands

    Args:
        interaction: Discord interaction object

    """
    embed = discord.Embed(title="Humanitix Bot Commands", color=discord.Color.blurple())
    embed.add_field(name="/list_events [year]", value="List all events for a given year. Defaults to the current year.", inline=False)
    embed.add_field(name="/event_details event_name:", value="Show full details for an event, including venue, dates, and ticket status.", inline=False)
    embed.add_field(name="/update_capacity event_name: new_capacity:", value="Update the total ticket capacity for an event. Shows a before/after summary.", inline=False)
    await interaction.response.send_message(embed=embed)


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
    event = humanitix.show_event_details_by_name(event_name)

    embed = discord.Embed(title=f"{event.get("name")}", url=f"{event.get("url")}")

    embed.set_image(url=event.get("bannerImage"))
    embed.add_field(name="ID", value=f"{event.get("id")}", inline=False)

    embed.add_field(name="Venue", value=f"{event.get("venue")}", inline=False)
    embed.add_field(name="Start", value=f"{event.get("start_fmt")}", inline=False)
    embed.add_field(name="End", value=f"{event.get("end_fmt")}", inline=False)

    # Ticket status
    total_capacity = event.get("total_capacity")
    attendee_data = humanitix.get_event_attendees(event.get("id"))
    total_sold = attendee_data.get("total_attendees", 0) if attendee_data else 0
    tickets_remaining = max(0, total_capacity - total_sold) if total_capacity is not None else "N/A"

    embed.add_field(name="Total Capacity", value=str(total_capacity) if total_capacity is not None else "N/A", inline=True)
    embed.add_field(name="Attendees", value=str(total_sold), inline=True)
    embed.add_field(name="Tickets Remaining", value=str(tickets_remaining), inline=True)

    embed.add_field(name="Description", value=f"{event.get("description")}", inline=False)

    await interaction.response.send_message(embed=embed)

# TODO: get update event permission
@client.tree.command(name="update_capacity", description="Update ticket capacity for an event", guild=GUILD_ID)
@app_commands.autocomplete(event_name=event_name_autocomplete)
async def update_capacity(interaction: discord.Interaction, event_name: str, new_capacity: int):
    """Updates the ticket capacity for a given event and shows before/after changes

    Args:
        interaction: Discord interaction object
        event_name: Event name (with autocomplete)
        new_capacity: New total ticket capacity

    """
    await interaction.response.defer()

    # fetch current state before making changes
    event = humanitix.show_event_details_by_name(event_name)
    if isinstance(event, str):
        await interaction.followup.send(f"Error: {event}")
        return

    old_capacity = event.get("total_capacity")
    attendee_data = humanitix.get_event_attendees(event.get("id"))
    total_sold = attendee_data.get("total_attendees", 0) if attendee_data else 0
    old_remaining = max(0, old_capacity - total_sold) if old_capacity is not None else "N/A"

    result = humanitix.update_ticket_capacity(event_name, new_capacity)

    # update_ticket_capacity returns a string starting with the checkmark unicode on success
    if not result.startswith("\u2705"):
        await interaction.followup.send(result)
        return

    new_remaining = max(0, new_capacity - total_sold)

    embed = discord.Embed(
        title=f"Capacity Updated: {event.get('name')}",
        color=discord.Color.green(),
    )

    embed.add_field(name="Before", value="", inline=False)
    embed.add_field(
        name="Capacity",
        value=str(old_capacity) if old_capacity is not None else "N/A",
        inline=True,
    )
    embed.add_field(name="Attendees", value=str(total_sold), inline=True)
    embed.add_field(name="Remaining", value=str(old_remaining), inline=True)

    # blank row to visually separate before and after sections
    embed.add_field(name="\u200b", value="\u200b", inline=False)

    embed.add_field(name="After", value="", inline=False)
    embed.add_field(name="Capacity", value=str(new_capacity), inline=True)
    embed.add_field(name="Attendees", value=str(total_sold), inline=True)
    embed.add_field(name="Remaining", value=str(new_remaining), inline=True)

    await interaction.followup.send(embed=embed)


if __name__ == "__main__":
    client.run(token)

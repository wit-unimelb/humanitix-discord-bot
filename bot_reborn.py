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


    # async def on_message(self, message):
    #     if message.type == discord.MessageType.chat_input_command:
    #         return
    #     print("Message received: " + str(message))


# specifies what events discord gives visibility to
intents = discord.Intents.default()
intents.message_content = True
client = Client(command_prefix="!", intents=intents)


# necessary in development so that changes propagate quickly
GUILD_ID = discord.Object(id=739065896403730483)

@client.tree.command(name="list_events", description="List all events", guild=GUILD_ID)
async def list_events(interaction: discord.Interaction, year: int = None):
    if year is None:
        year = datetime.now().year

    msg = humanitix.list_events(year)
    logger.info(msg)
    await interaction.response.send_message(msg)


@client.tree.command(name="event_details", description="Show event details", guild=GUILD_ID)
async def event_details(interaction: discord.Interaction, event_name: str):



client.run(token)
import os

from dotenv import load_dotenv
import discord

load_dotenv()

token = os.getenv("BOT_TOKEN")
if not token:
    raise RuntimeError(
        "BOT_TOKEN is missing. Add it to your .env file or hosting environment."
    )


class Client(discord.Client):
    async def on_ready(self):
        print("Ready!")

    async def on_message(self, message):
        print("Message received: " + str(message))


intents = discord.Intents.default()
intents.message_content = True

client = Client(intents=intents)
client.run(token)
from dotenv import load_dotenv
import os
import discord
from discord.ext import commands
from database.db import init_db

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents, debug_guilds=[1489671323373277367])

bot.load_extension("cogs.moderation")
bot.load_extension("cogs.clan_moderation")
bot.load_extension("cogs.dm_commands")

init_db()  # Initialize the database when the bot starts. but it creates db for warnings

@bot.event
async def on_ready():
    if bot.user is None:
        return
    print(f"Logged in as {bot.user.name} ({bot.user.id})")


@bot.event
async def on_application_command_error(ctx, error):
    if isinstance(error, (commands.MissingPermissions, commands.MissingAnyRole)):
        await ctx.respond("You do not have permission to use this command.", ephemeral= True)
    elif isinstance(error, discord.Forbidden):
        await ctx.respond("I do not have permission to perform this action.", ephemeral= True)

    else:
        await ctx.respond(f"An error occurred: {str(error)}", ephemeral= True)
        

bot.run(BOT_TOKEN)
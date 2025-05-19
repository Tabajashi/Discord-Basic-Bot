import discord
import os
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True  
intents.messages = True
intents.members = True  

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f"Бот {bot.user} запущен!")

@bot.event
async def on_member_join(member):
    role = discord.utils.get(member.guild.roles, name="✖unverified✖")
    if role:
        await member.add_roles(role)
        print(f"Роль {role.name} выдана участнику {member.name}")
    else:
        print("Роль не найдена")

@bot.command()
async def ping(ctx):
    await ctx.send('+')

bot.run(os.getenv("DISCORD_TOKEN"))
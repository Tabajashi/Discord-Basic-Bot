import discord
import os
from discord.ext import commands

from discord.ext import commands

intents = discord.Intents.default()
intents.members = True  
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_member_join(member):
    role = discord.utils.get(member.guild.roles, name="✖unverified✖")
    if role:
        await member.add_roles(role)
        print(f"Роль {role.name} выдана участнику {member.name}")
    else:
        print("Роль не найдена")
@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"Слэш-команды синхронизированы: {len(synced)} шт.")
    except Exception as e:
        print(f"Ошибка синхронизации команд: {e}")

@bot.tree.command(name="ping", description="Простой ответ")
async def ping_command(interaction: discord.Interaction):
    await interaction.response.send_message("+")
bot.run(os.getenv("DISCORD_TOKEN"))
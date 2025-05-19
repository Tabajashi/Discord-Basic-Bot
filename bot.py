import discord
import os
from discord.ext import commands

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_name = "📋управление"

user_voice_channels = {}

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

@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild
    category = after.channel.category if after.channel else None

    if after.channel and after.channel.name == voice_creator_channel_name:
        # Создаём новый приватный голосовой канал
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(connect=False),
            member: discord.PermissionOverwrite(connect=True, manage_channels=True)
        }

        new_channel = await guild.create_voice_channel(
            name=f"{member.name}🔊",
            overwrites=overwrites,
            category=category
        )

        await member.move_to(new_channel)
        user_voice_channels[member.id] = new_channel.id

@bot.command()
async def people(ctx, limit: int):
    if ctx.channel.name != text_command_channel_name:
        return

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.")
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(user_limit=limit)
    await ctx.send(f"Ограничение установлено: {limit} человек.")

@bot.command()
async def rename(ctx, *, name):
    if ctx.channel.name != text_command_channel_name:
        return

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.")
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(name=name)
    await ctx.send(f"Название изменено на: {name}")

@bot.command()
async def lock(ctx):
    if ctx.channel.name != text_command_channel_name:
        return

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.")
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=False)
    await ctx.send("Комната закрыта для всех.")

@bot.command()
async def unlock(ctx):
    if ctx.channel.name != text_command_channel_name:
        return

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.")
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=True)
    await ctx.send("Комната снова открыта.")

bot.run(os.getenv("DISCORD_TOKEN"))
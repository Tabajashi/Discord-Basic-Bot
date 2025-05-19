import discord
import os
import asyncio
from discord.ext import commands

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_name = "📋управление"
log_channel_name = "logsvoice"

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

async def delayed_delete(ctx, delay=7):
    await asyncio.sleep(delay)
    try:
        await ctx.message.delete()
    except:
        pass

async def log_event(guild, message):
    log_channel = discord.utils.get(guild.text_channels, name=log_channel_name)
    if log_channel:
        await log_channel.send(message)

@bot.command()
async def ping(ctx):
    await ctx.send('+', delete_after=7)
    await delayed_delete(ctx)

@bot.command()
async def people(ctx, limit: int):
    await delayed_delete(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=7)
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(user_limit=limit)
    await ctx.send(f"Ограничение установлено: {limit} чел.", delete_after=7)

@bot.command()
async def rename(ctx, *, name):
    await delayed_delete(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=7)
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(name=name)
    await ctx.send(f"Название изменено на: {name}", delete_after=7)

@bot.command()
async def lock(ctx):
    await delayed_delete(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=7)
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=False)
    await ctx.send("Комната закрыта.", delete_after=7)

@bot.command()
async def unlock(ctx):
    await delayed_delete(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=7)
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=True)
    await ctx.send("Комната открыта.", delete_after=7)

@bot.command()
async def transfer(ctx, member: discord.Member):
    await delayed_delete(ctx)
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь комнатой.", delete_after=7)
        return
    if member.bot:
        await ctx.send("Нельзя передавать комнату боту.", delete_after=7)
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(member, connect=True, manage_channels=True)
    del user_voice_channels[ctx.author.id]
    user_voice_channels[member.id] = channel.id
    await ctx.send(f"Ты передал(а) комнату пользователю {member.mention}.", delete_after=7)
    await log_event(ctx.guild, f"📤 {ctx.author.mention} передал(а) комнату {channel.name} пользователю {member.mention}")

@bot.command()
async def check(ctx):
    await delayed_delete(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    cid = user_voice_channels.get(ctx.author.id)
    if cid:
        channel = ctx.guild.get_channel(cid)
        await ctx.send(f"Ты владелец комнаты: {channel.name}", delete_after=7)
        return
    if ctx.author.voice and ctx.author.voice.channel:
        for uid, vcid in user_voice_channels.items():
            if vcid == ctx.author.voice.channel.id:
                owner = ctx.guild.get_member(uid)
                if owner:
                    await ctx.send(f"Владелец этой комнаты: {owner.mention}", delete_after=7)
                    return
    await ctx.send("Ты не владеешь комнатой и не находишься в ней.", delete_after=7)

@bot.command()
async def ping(ctx):
    await ctx.send('+', delete_after=7)
    await delayed_delete(ctx)

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.channel.name == text_command_channel_name:
        ctx = await bot.get_context(message)
        if message.content.startswith('!'):
            if not ctx.command:
                try:
                    await message.delete()  # неизвестная команда — сразу
                except:
                    pass
                return
        else:
            try:
                await message.delete()  # мусор — сразу
            except:
                pass
            return

    await bot.process_commands(message)

@bot.event
async def on_command_error(ctx, error):
    # Любая ошибка команды — удалить сообщение сразу
    try:
        await ctx.message.delete()
    except:
        pass
    else:
        raise error

bot.run(os.getenv("DISCORD_TOKEN"))

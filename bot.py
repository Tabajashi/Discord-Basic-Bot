import discord
import os
import asyncio
from discord.ext import commands
from datetime import timedelta

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_name = "📋управление"
log_channel_name = "logsvoice"
user_voice_channels = {}  # {owner_id: channel_id}

mod_roles = [
    "﴾𐕣﴿ CHAOS:HEAD ﴾𐕣﴿",
    "﴾♱﴿  PROGENITOR ﴾♱﴿",
    "✿ Curator",
    "✪ Administration",
    "★ Moderator",
    "✩ Support"
]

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

async def log_event(guild, message, channel_name=log_channel_name):
    log_channel = discord.utils.get(guild.text_channels, name=channel_name)
    if log_channel:
        await log_channel.send(message)

async def delayed_delete(message, delay=7):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except:
        pass

async def reply_and_delete(ctx, content):
    reply = await ctx.send(content)
    asyncio.create_task(delayed_delete(reply))
    asyncio.create_task(delayed_delete(ctx.message))

def has_mod_role(member):
    return any(role.name in mod_roles for role in member.roles)

def parse_duration(duration_str):
    mapping = {
        'с': 'seconds', 's': 'seconds',
        'м': 'minutes', 'm': 'minutes',
        'ч': 'hours', 'h': 'hours',
        'д': 'days', 'd': 'days',
        'н': 'weeks', 'w': 'weeks'
    }
    num = ''.join(filter(str.isdigit, duration_str))
    unit = ''.join(filter(str.isalpha, duration_str)).lower()
    if not num or unit not in mapping:
        return None
    return timedelta(**{mapping[unit]: int(num)})

@bot.command()
async def ban(ctx, member: discord.Member, *, reason="Без причины"):
    if not has_mod_role(ctx.author):
        return
    await member.ban(reason=reason)
    await reply_and_delete(ctx, f"{member.mention} был забанен. Причина: {reason}")
    await log_event(ctx.guild, f"🔨 {ctx.author.mention} забанил {member.mention}. Причина: {reason}", channel_name="logsban")

@bot.command()
async def mute(ctx, member: discord.Member, duration: str, *, reason="Без причины"):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return
    
    delta = parse_duration(duration)
    if not delta:
        await reply_and_delete(ctx, "Неверный формат длительности. Используй 60с, 5м, 1ч и т.п.")
        return
    
    mute_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if not mute_role:
        mute_role = await ctx.guild.create_role(name="Muted")
        # Запретить писать и реагировать в текстах, и говорить в голосах
        for channel in ctx.guild.channels:
            if isinstance(channel, discord.TextChannel):
                await channel.set_permissions(mute_role, send_messages=False, add_reactions=False)
            elif isinstance(channel, discord.VoiceChannel):
                await channel.set_permissions(mute_role, speak=False, mute_members=False)
            elif isinstance(channel, discord.CategoryChannel):
                # Для категорий запретим говорить
                await channel.set_permissions(mute_role, speak=False)
    
    await member.add_roles(mute_role, reason=reason)
    await reply_and_delete(ctx, f"{member.mention} был замучен на {duration}. Причина: {reason}")
    await log_event(ctx.guild, f"🔇 {ctx.author.mention} замутил {member.mention} на {duration}. Причина: {reason}", channel_name="logsmute")
    
    await asyncio.sleep(delta.total_seconds())
    # Проверяем, не сняли ли мут вручную
    if mute_role in member.roles:
        await member.remove_roles(mute_role, reason="Mute time expired")

@bot.command()
async def timeout(ctx, member: discord.Member, duration: str, *, reason="Без причины"):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return
    delta = parse_duration(duration)
    if not delta:
        await reply_and_delete(ctx, "Неверный формат длительности. Используй 60с, 5м, 1ч и т.п.")
        return
    try:
        # В новых версиях discord.py:
        await member.edit(timeout=delta, reason=reason)
        await reply_and_delete(ctx, f"{member.mention} получил тайм-аут на {duration}. Причина: {reason}")
        await log_event(ctx.guild, f"⏲ {ctx.author.mention} дал тайм-аут {member.mention} на {duration}. Причина: {reason}", channel_name="logstimeout")
    except Exception as e:
        await reply_and_delete(ctx, f"Ошибка: {e}")

@bot.command()
async def unmute(ctx, member: discord.Member):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return
    mute_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if mute_role in member.roles:
        await member.remove_roles(mute_role, reason="Unmuted by moderator")
        await reply_and_delete(ctx, f"{member.mention} размучен.")
        await log_event(ctx.guild, f"🔈 {ctx.author.mention} размутил {member.mention}.", channel_name="logsmute")
    else:
        await reply_and_delete(ctx, f"{member.mention} не находится в муте.")

@bot.command()
async def untimeout(ctx, member: discord.Member):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return
    try:
        await member.edit(timeout=None, reason="Timeout removed by moderator")
        await reply_and_delete(ctx, f"{member.mention} выведен из тайм-аута.")
        await log_event(ctx.guild, f"⏹ {ctx.author.mention} снял тайм-аут с {member.mention}.", channel_name="logstimeout")
    except Exception as e:
        await reply_and_delete(ctx, f"Ошибка: {e}")

# ... Остальной код по управлению голосовыми комнатами и другим функционалом ...

bot.run(os.getenv("DISCORD_TOKEN"))
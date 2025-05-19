import discord
import os
import asyncio
from discord.ext import commands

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

async def log_event(guild, message, channel_name):
    log_channel = discord.utils.get(guild.text_channels, name=channel_name)
    if log_channel:
        await log_channel.send(message)

async def reply_and_delete(ctx, content, delay=7):
    reply = await ctx.send(content)
    await asyncio.sleep(delay)
    try:
        await reply.delete()
        await ctx.message.delete()
    except:
        pass

def setup_moderation_commands(bot):

    @bot.command()
    async def ban(ctx, member: discord.Member, *, reason="Без причины"):
        if not has_mod_role(ctx.author):
            return
        await member.ban(reason=reason)
        await reply_and_delete(ctx, f"{member.mention} был забанен. Причина: {reason}")
        await log_event(ctx.guild, f"🔨 {ctx.author.mention} забанил {member.mention}. Причина: {reason}", "logsban")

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
            for channel in ctx.guild.channels:
                if isinstance(channel, discord.TextChannel):
                    await channel.set_permissions(mute_role, send_messages=False)
                elif isinstance(channel, discord.VoiceChannel):
                    await channel.set_permissions(mute_role, speak=False)

        await member.add_roles(mute_role, reason=reason)
        await reply_and_delete(ctx, f"{member.mention} был замучен на {duration}. Причина: {reason}")
        await log_event(ctx.guild, f"🔇 {ctx.author.mention} замутил {member.mention} на {duration}. Причина: {reason}", "logsmute")

        await asyncio.sleep(delta.total_seconds())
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
            await member.edit(timeout=delta, reason=reason)
            await reply_and_delete(ctx, f"{member.mention} получил тайм-аут на {duration}. Причина: {reason}")
            await log_event(ctx.guild, f"⏲ {ctx.author.mention} дал тайм-аут {member.mention} на {duration}. Причина: {reason}", "logstimeout")
        except Exception as e:
            await reply_and_delete(ctx, f"Ошибка: {e}")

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

async def log_event(guild, message):
    log_channel = discord.utils.get(guild.text_channels, name=log_channel_name)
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

@bot.command()
async def ping(ctx):
    await reply_and_delete(ctx, '+')

@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild

    if after.channel and after.channel.name == voice_creator_channel_name:
        voice_category = discord.utils.get(guild.categories, name="▌Voice▐")
        if not voice_category:
            print("Категория ▌Voice▐ не найдена.")
            return

        new_channel = await guild.create_voice_channel(
            name=f"{member.name}🔊",
            category=voice_category,
            reason="Создание личной комнаты"
        )
        await new_channel.set_permissions(member, connect=True, manage_channels=True)
        await member.move_to(new_channel)
        user_voice_channels[member.id] = new_channel.id

        await log_event(guild, f"✅ {member.mention} создал комнату: **{new_channel.name}**")

    if before.channel and before.channel.id in user_voice_channels.values():
        channel = before.channel
        if len(channel.members) == 0:
            await channel.delete()
            to_remove = [uid for uid, cid in user_voice_channels.items() if cid == channel.id]
            for uid in to_remove:
                del user_voice_channels[uid]
            await log_event(guild, f"❌ Комната **{channel.name}** была удалена (пустая).")
        else:
            for uid, cid in list(user_voice_channels.items()):
                if cid == channel.id and uid == member.id:
                    new_owner = channel.members[0]
                    await channel.set_permissions(new_owner, connect=True, manage_channels=True)
                    del user_voice_channels[uid]
                    user_voice_channels[new_owner.id] = channel.id
                    await log_event(guild, f"🔁 Комната **{channel.name}** передана от {member.mention} к {new_owner.mention}")
                    break

@bot.command()
async def people(ctx, limit: int):
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await reply_and_delete(ctx, "Ты не владеешь голосовой комнатой.")
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(user_limit=limit)
    await reply_and_delete(ctx, f"Ограничение установлено: {limit} чел.")

@bot.command()
async def rename(ctx, *, name):
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await reply_and_delete(ctx, "Ты не владеешь голосовой комнатой.")
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(name=name)
    await reply_and_delete(ctx, f"Название изменено на: {name}")

@bot.command()
async def lock(ctx):
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await reply_and_delete(ctx, "Ты не владеешь голосовой комнатой.")
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=False)
    await reply_and_delete(ctx, "Комната закрыта.")

@bot.command()
async def unlock(ctx):
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await reply_and_delete(ctx, "Ты не владеешь голосовой комнатой.")
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=True)
    await reply_and_delete(ctx, "Комната открыта.")

@bot.command()
async def transfer(ctx, member: discord.Member):
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await reply_and_delete(ctx, "Ты не владеешь комнатой.")
        return
    if member.bot:
        await reply_and_delete(ctx, "Нельзя передавать комнату боту.")
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(member, connect=True, manage_channels=True)
    del user_voice_channels[ctx.author.id]
    user_voice_channels[member.id] = channel.id
    await reply_and_delete(ctx, f"Ты передал(а) комнату пользователю {member.mention}.")
    await log_event(ctx.guild, f"📤 {ctx.author.mention} передал(а) комнату {channel.name} пользователю {member.mention}")

@bot.command()
async def check(ctx):
    if ctx.channel.name != text_command_channel_name:
        return
    cid = user_voice_channels.get(ctx.author.id)
    if cid:
        channel = ctx.guild.get_channel(cid)
        await reply_and_delete(ctx, f"Ты владелец комнаты: {channel.name}")
        return
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        for member in channel.members:
            perms = channel.overwrites_for(member)
            if perms.manage_channels:
                await reply_and_delete(ctx, f"Владелец этой комнаты: {member.mention}")
                return
    await reply_and_delete(ctx, "Ты не владеешь комнатой и не находишься в ней.")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.channel.name == text_command_channel_name:
        ctx = await bot.get_context(message)
        if message.content.startswith('!'):
            if not ctx.command:
                try:
                    await message.delete()
                except:
                    pass
                return
        else:
            try:
                await message.delete()
            except:
                pass
            return

    await bot.process_commands(message)

@bot.event
async def on_command_error(ctx, error):
    try:
        await ctx.message.delete()
    except:
        pass
    print(f"Ошибка: {error}")
setup_moderation_commands(bot)
bot.run(os.getenv("DISCORD_TOKEN"))
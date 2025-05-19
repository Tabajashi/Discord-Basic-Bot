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

@bot.command()
async def ping(ctx):
    await ctx.send('+', delete_after=7)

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
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=7)
        return
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(user_limit=limit)
    await ctx.send(f"Ограничение установлено: {limit} чел.", delete_after=7)

@bot.command()
async def rename(ctx, *, name):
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

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.channel.name == text_command_channel_name:
        if message.content.startswith('!'):
            ctx = await bot.get_context(message)
            invoked = ctx.valid
            if not invoked:
                try:
                    await message.delete()  # моментальное удаление неизвестной команды
                except:
                    pass
                return
            await bot.process_commands(message)
            asyncio.create_task(delete_later(message, 7))
            return
        else:
            try:
                await message.delete()  # мгновенно удалить мусор
            except:
                pass
            return

    await bot.process_commands(message)

async def delete_later(message, delay):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except:
        pass

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        try:
            await ctx.message.delete()  # мгновенно удалить фейк-команду
        except:
            pass
    else:
        raise error

bot.run(os.getenv("DISCORD_TOKEN"))
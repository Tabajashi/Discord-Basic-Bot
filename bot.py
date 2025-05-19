import discord
import os
from discord.ext import commands

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_name = "📋управление"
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

@bot.command()
async def ping(ctx):
    await ctx.send('+')
    await ctx.message.delete()

# Утилита для удаления команд
async def clean_command(ctx):
    try:
        await ctx.message.delete()
    except:
        pass

@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild

    # Если заходят в канал создания комнаты
    if after.channel and after.channel.name == voice_creator_channel_name:
        # Находим категорию ▌Voice▐
        voice_category = discord.utils.get(guild.categories, name="▌Voice▐")
        if not voice_category:
            print("Категория ▌Voice▐ не найдена.")
            return

        # Создаём канал без overwrites — права от категории унаследуются
        new_channel = await guild.create_voice_channel(
            name=f"{member.name}🔊",
            category=voice_category,
            reason="Создание личной комнаты"
        )
        # Владельцу выдаём права управления
        await new_channel.set_permissions(member, connect=True, manage_channels=True)

        # Перемещаем пользователя и запоминаем комнату
        await member.move_to(new_channel)
        user_voice_channels[member.id] = new_channel.id

    # Если вышел из своей комнаты
    if before.channel and before.channel.id in user_voice_channels.values():
        channel = before.channel
        # Удаляем пустую комнату
        if len(channel.members) == 0:
            await channel.delete()
            to_remove = [uid for uid, cid in user_voice_channels.items() if cid == channel.id]
            for uid in to_remove:
                del user_voice_channels[uid]
        else:
            # Передаём права новому владельцу, если старый вышел
            for uid, cid in list(user_voice_channels.items()):
                if cid == channel.id and uid == member.id:
                    new_owner = channel.members[0]
                    await channel.set_permissions(new_owner, connect=True, manage_channels=True)
                    del user_voice_channels[uid]
                    user_voice_channels[new_owner.id] = channel.id
                    break

@bot.command()
async def people(ctx, limit: int):
    await clean_command(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        return await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(user_limit=limit)
    await ctx.send(f"Ограничение установлено: {limit} чел.", delete_after=5)

@bot.command()
async def rename(ctx, *, name):
    await clean_command(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        return await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
    channel = ctx.guild.get_channel(channel_id)
    await channel.edit(name=name)
    await ctx.send(f"Название изменено на: {name}", delete_after=5)

@bot.command()
async def lock(ctx):
    await clean_command(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        return await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=False)
    await ctx.send("Комната закрыта.", delete_after=5)
    
@bot.command()
async def transfer(ctx, member: discord.Member):
    await clean_command(ctx)

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь комнатой.", delete_after=5)
        return

    if member.bot:
        await ctx.send("Нельзя передавать комнату боту.", delete_after=5)
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(member, connect=True, manage_channels=True)
    del user_voice_channels[ctx.author.id]
    user_voice_channels[member.id] = channel.id

    await ctx.send(f"Ты передал(а) комнату пользователю {member.mention}.", delete_after=5)
@bot.command()
async def unlock(ctx):
    await clean_command(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        return await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=True)
    await ctx.send("Комната открыта.", delete_after=5)

@bot.command()
async def check(ctx):
    await clean_command(ctx)
    if ctx.channel.name != text_command_channel_name:
        return
    cid = user_voice_channels.get(ctx.author.id)
    if cid:
        channel = ctx.guild.get_channel(cid)
        return await ctx.send(f"Ты владелец комнаты: {channel.name}", delete_after=5)
    # Если не владеет, но находится внутри — покажем владельца
    if ctx.author.voice and ctx.author.voice.channel:
        for uid, vcid in user_voice_channels.items():
            if vcid == ctx.author.voice.channel.id:
                owner = ctx.guild.get_member(uid)
                if owner:
                    return await ctx.send(f"Владелец этой комнаты: {owner.mention}", delete_after=5)
    await ctx.send("Ты не владеешь комнатой и не находишься в ней.", delete_after=5)

# Удаляем спам и неизвестные команды в канале управления
@bot.event
async def on_message(message):
    if message.channel.name == text_command_channel_name:
        if not message.content.startswith('!') or message.author.bot:
            try:
                await message.delete()
            except:
                pass
            return
    await bot.process_commands(message)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        try:
            await ctx.message.delete()
        except:
            pass

bot.run(os.getenv("DISCORD_TOKEN"))
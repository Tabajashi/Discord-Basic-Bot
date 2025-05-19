import discord
import os
from discord.ext import commands

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_name = "📋управление"
user_voice_channels = {}  ## {owner_id: channel_id}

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

@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild
    category = after.channel.category if after.channel else None

    ## если зашёл в "создать комнату"
    if after.channel and after.channel.name == voice_creator_channel_name:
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

    ## если вышел из своей комнаты
    if before.channel and before.channel.id in user_voice_channels.values():
        if len(before.channel.members) == 0:
            await before.channel.delete()
            to_remove = [uid for uid, cid in user_voice_channels.items() if cid == before.channel.id]
            for uid in to_remove:
                del user_voice_channels[uid]
        else:
            ## назначить нового владельца
            for uid, cid in user_voice_channels.items():
                if cid == before.channel.id and uid == member.id:
                    new_owner = before.channel.members[0]
                    await before.channel.set_permissions(new_owner, connect=True, manage_channels=True)
                    del user_voice_channels[uid]
                    user_voice_channels[new_owner.id] = before.channel.id
                    break

## утилита для удаления команд
async def clean_command(ctx):
    try:
        await ctx.message.delete()
    except:
        pass

@bot.command()
async def people(ctx, limit: int):
    await clean_command(ctx)

    if ctx.channel.name != text_command_channel_name:
        return

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
        return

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
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
        return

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
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=False)
    await ctx.send("Комната закрыта.", delete_after=5)

@bot.command()
async def unlock(ctx):
    await clean_command(ctx)

    if ctx.channel.name != text_command_channel_name:
        return

    channel_id = user_voice_channels.get(ctx.author.id)
    if not channel_id:
        await ctx.send("Ты не владеешь голосовой комнатой.", delete_after=5)
        return

    channel = ctx.guild.get_channel(channel_id)
    await channel.set_permissions(ctx.guild.default_role, connect=True)
    await ctx.send("Комната открыта.", delete_after=5)

## удаление сообщений с ошибочными командами
@bot.event
async def on_message(message):
    if message.channel.name == text_command_channel_name:
        ## eсли сообщение не команда и не от бота — удалить
        if not message.content.startswith('!') and not message.author.bot:
            await message.delete()
            return  ## Не продолжаем обработку
    await bot.process_commands(message)
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        try:
            await ctx.message.delete()
        except:
            pass
@bot.command()
async def check(ctx):
    await clean_command(ctx)

    if ctx.channel.name != text_command_channel_name:
        return

    # Получаем ID голосового канала, которым владеет пользователь
    user_channel_id = user_voice_channels.get(ctx.author.id)

    if user_channel_id:
        channel = ctx.guild.get_channel(user_channel_id)
        await ctx.send(f"Ты владелец комнаты: {channel.name}", delete_after=5)
    else:
        # Ищем владельца по каналу, если пользователь внутри своей комнаты
        for uid, cid in user_voice_channels.items():
            if ctx.author.voice and ctx.author.voice.channel and ctx.author.voice.channel.id == cid:
                owner = ctx.guild.get_member(uid)
                if owner:
                    await ctx.send(f"Владелец этой комнаты: {owner.mention}", delete_after=5)
                    return
        await ctx.send("Ты не владеешь голосовой комнатой и не находишься в ней.", delete_after=5)
bot.run(os.getenv("DISCORD_TOKEN"))
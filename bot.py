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

@bot.command()
async def ping(ctx):
    await ctx.send('+')
    await ctx.message.delete()

@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild
    category = after.channel.category if after.channel else None

    # Создание новой комнаты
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

    # Обработка выхода
    if before.channel and before.channel.id in user_voice_channels.values():
        # Если канал пуст — удалить
        if len(before.channel.members) == 0:
            await before.channel.delete()
            to_remove = [uid for uid, cid in user_voice_channels.items() if cid == before.channel.id]
            for uid in to_remove:
                del user_voice_channels[uid]
        else:
            # Назначение нового владельца
            for uid, cid in user_voice_channels.items():
                if cid == before.channel.id and uid == member.id:
                    new_owner = before.channel.members[0]
                    await before.channel.set_permissions(new_owner, connect=True, manage_channels=True)
                    del user_voice_channels[uid]
                    user_voice_channels[new_owner.id] = before.channel.id
                    break

# Утилита для удаления сообщений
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

# Удаление неизвестных команд
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.message.delete()

bot.run(os.getenv("DISCORD_TOKEN"))
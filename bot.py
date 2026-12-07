import discord
import os
import asyncio
from discord.ext import commands
import random

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_name = "📋управление"
log_channel_name = "logsvoice"

user_voice_channels = {}  # {owner_id: channel_id}

GAMETEST_CHANNEL_NAME = "▌gamestest" ## начало вот эта вот блэк джека

suits = ['♠️', '♥️', '♦️', '♣️']
ranks = {
    '2': 2, '3': 3, '4': 4, '5': 5, '6': 6,
    '7': 7, '8': 8, '9': 9, '10': 10,
    'J': 10, 'Q': 10, 'K': 10, 'A': 11
}


def draw_card(deck):
    return deck.pop()


def calculate_hand_value(hand):
    value = sum(card[1] for card in hand)
    aces = sum(1 for card in hand if card[0].startswith('A'))
    while value > 21 and aces:
        value -= 10
        aces -= 1
    return value


class BlackjackGame: #Класс для игры в блэкджек
    def __init__(self, players):
        self.deck = [(f"{rank}{suit}", value) for rank, value in ranks.items() for suit in suits]
        random.shuffle(self.deck)
        self.players = {user: {'hand': [], 'value': 0, 'stood': False} for user in players}
        self.dealer = {'hand': [], 'value': 0}

    def deal_initial(self):
        for player in self.players:
            self.hit(player)
            self.hit(player)
        self.hit('dealer')
        self.hit('dealer')

    def hit(self, who):
        card = draw_card(self.deck)
        if who == 'dealer':
            self.dealer['hand'].append(card)
            self.dealer['value'] = calculate_hand_value(self.dealer['hand'])
        else:
            self.players[who]['hand'].append(card)
            self.players[who]['value'] = calculate_hand_value(self.players[who]['hand'])

    def all_stood_or_busted(self):
        return all(p['stood'] or p['value'] >= 21 for p in self.players.values())

    def dealer_play(self):
        while self.dealer['value'] < 17:
            self.hit('dealer')

class PlayerTurn(discord.ui.View):
    def __init__(self, ctx, game, user):
        super().__init__(timeout=30)
        self.ctx = ctx
        self.game = game
        self.user = user
        self.response = None

    @discord.ui.button(label="HIT", style=discord.ButtonStyle.green)
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            return await interaction.response.send_message("Это не ваш ход!", ephemeral=True)
        self.response = 'hit'
        self.stop()

    @discord.ui.button(label="STAND", style=discord.ButtonStyle.red)
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            return await interaction.response.send_message("Это не ваш ход!", ephemeral=True)
        self.response = 'stand'
        self.stop()


@bot.command()
async def blackjack(ctx, arg):
    if arg != "start":
        return

    if ctx.channel.name != GAMETEST_CHANNEL_NAME:
        await ctx.send("Команда доступна только в канале ▌gamestest.")
        return

    await ctx.send("🃏 Идёт набор игроков! Нажмите + для входа. 15 секунд.")

    players = {}
    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < 15:
        try:
            msg = await bot.wait_for('message', timeout=1.0)
            if msg.content.strip() == '+' and msg.author.id not in players and not msg.author.bot:
                players[msg.author.id] = msg.author
                await ctx.send(f"{msg.author.mention} присоединился!")
        except asyncio.TimeoutError:
            continue

    if not players:
        await ctx.send("❌ Игра отменена. Никто не вошёл.")
        return

    game = BlackjackGame(players.values())
    game.deal_initial()

    for user, data in game.players.items():
        cards = ' | '.join(card[0] for card in data['hand'])
        await ctx.send(f"{user.mention}, твои карты: {cards} — Сумма: {data['value']}")

    for user in game.players:
        while game.players[user]['value'] < 21 and not game.players[user]['stood']:
            view = PlayerTurn(ctx, game, user)
            cards = ' | '.join(c[0] for c in game.players[user]['hand'])
            await ctx.send(f"{user.mention}, твои карты: {cards} — {game.players[user]['value']}", view=view)
            await view.wait()
            if view.response == 'hit':
                game.hit(user)
                if game.players[user]['value'] > 21:
                    await ctx.send(f"💥 {user.mention} перебрал! ({game.players[user]['value']})")
            elif view.response == 'stand':
                game.players[user]['stood'] = True

    game.dealer_play()
    dealer_cards = ' | '.join(card[0] for card in game.dealer['hand'])
    await ctx.send(f"🕵️‍♂️ Дилер показывает: {dealer_cards} — {game.dealer['value']}")

    for user, data in game.players.items():
        p_val = data['value']
        d_val = game.dealer['value']
        if p_val > 21:
            result = "❌ Проигрыш (перебор)"
        elif d_val > 21 or p_val > d_val:
            result = "✅ Победа!"
        elif p_val == d_val:
            result = "⚖️ Ничья."
        else:
            result = "❌ Проигрыш."
        await ctx.send(f"{user.mention}: {result}") ## конец кода блэк джека

mod_roles = [ ## постановка ролей для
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

    intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

voice_creator_channel_name = "🎙Создать комнату"
text_command_channel_prefix = "🔊┃"
user_voice_channels = {}

# Герб Аогири
AOGIRI_ICON_URL = "https://i.imgur.com/5hlGdqH.png"
class VoiceControlButtons(discord.ui.View):
    def __init__(self, owner_id):
        super().__init__(timeout=None)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction):
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🔒 Закрыть/Открыть", style=discord.ButtonStyle.red)
    async def toggle_lock(self, interaction: discord.Interaction, button: discord.ui.Button):
        cid = user_voice_channels.get(interaction.user.id)
        if not cid:
            return await interaction.response.send_message("Ты не владеешь комнатой.", ephemeral=True)
        channel = interaction.guild.get_channel(cid)
        perms = channel.overwrites_for(interaction.guild.default_role)
        if perms.connect is False:
            perms.connect = True
            await interaction.response.send_message("🔓 Комната теперь открыта.", ephemeral=True)
        else:
            perms.connect = False
            await interaction.response.send_message("🔒 Комната теперь закрыта.", ephemeral=True)
        await channel.set_permissions(interaction.guild.default_role, overwrite=perms)

    @discord.ui.button(label="👥 Лимит", style=discord.ButtonStyle.blurple)
    async def set_limit(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Напиши новый лимит (число):", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel

        try:
            msg = await bot.wait_for("message", check=check, timeout=30)
            limit = int(msg.content)
            cid = user_voice_channels.get(interaction.user.id)
            if not cid:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)
            channel = interaction.guild.get_channel(cid)
            await channel.edit(user_limit=limit)
            await msg.delete()
            await interaction.followup.send(f"👥 Лимит установлен: {limit}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send("⚠️ Ошибка или время ожидания истекло.", ephemeral=True)

    @discord.ui.button(label="✏️ Переименовать", style=discord.ButtonStyle.green)
    async def rename(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Напиши новое название комнаты:", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel

        try:
            msg = await bot.wait_for("message", check=check, timeout=30)
            new_name = msg.content
            cid = user_voice_channels.get(interaction.user.id)
            if not cid:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)
            channel = interaction.guild.get_channel(cid)
            await channel.edit(name=new_name)
            await msg.delete()
            await interaction.followup.send(f"✏️ Название изменено: {new_name}", ephemeral=True)
        except:
            await interaction.followup.send("⚠️ Время ожидания истекло.", ephemeral=True)

    @discord.ui.button(label="🔁 Передать", style=discord.ButtonStyle.gray)
    async def transfer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Упомяни пользователя для передачи комнаты:", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel
        try:
            msg = await bot.wait_for("message", check=check, timeout=30)
            if not msg.mentions:
                return await interaction.followup.send("⚠️ Упомяни пользователя!", ephemeral=True)
            new_owner = msg.mentions[0]
            if new_owner.bot:
                return await interaction.followup.send("⚠️ Бот не может быть владельцем.", ephemeral=True)

            cid = user_voice_channels.get(interaction.user.id)
            if not cid:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)
            channel = interaction.guild.get_channel(cid)

            await channel.set_permissions(new_owner, connect=True, manage_channels=True)
            del user_voice_channels[interaction.user.id]
            user_voice_channels[new_owner.id] = cid

            await msg.delete()
            await interaction.followup.send(f"🔁 Комната передана {new_owner.mention}", ephemeral=True)
        except:
            await interaction.followup.send("⚠️ Время ожидания истекло.", ephemeral=True)
    @discord.ui.button(label="🚫 Кикнуть", style=discord.ButtonStyle.danger)
    async def kick_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Упомяни пользователя, которого хочешь кикнуть из комнаты:", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel

        try:
            msg = await bot.wait_for("message", check=check, timeout=30)
            if not msg.mentions:
                return await interaction.followup.send("⚠️ Упомяни пользователя!", ephemeral=True)

            target = msg.mentions[0]

            if target.bot or target.id == interaction.user.id:
                return await interaction.followup.send("⚠️ Нельзя кикнуть себя или бота.", ephemeral=True)

            cid = user_voice_channels.get(interaction.user.id)
            if not cid:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)

            vc = interaction.guild.get_channel(cid)

            if target not in vc.members:
                return await interaction.followup.send("⚠️ Этот пользователь не в твоей комнате.", ephemeral=True)

            await target.move_to(None)
            await interaction.followup.send(f"🚫 {target.mention} кикнут из комнаты.", ephemeral=True)
            await msg.delete()

        except:
            await interaction.followup.send("⚠️ Время ожидания истекло.", ephemeral=True)
@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild
    voice_category = discord.utils.get(guild.categories, name="▌Voice▐")
    create_channel = discord.utils.get(guild.voice_channels, name=voice_creator_channel_name)

    if after.channel and after.channel == create_channel:
        # Удаление старой комнаты
        old_channel_id = user_voice_channels.get(member.id)
        if old_channel_id:
            old_channel = guild.get_channel(old_channel_id)
            if old_channel:
                await old_channel.delete()
        user_voice_channels.pop(member.id, None)

        # Создание новой голосовой комнаты
        voice_channel = await guild.create_voice_channel(
            name=f"🔊┃{member.name}",
            category=voice_category,
            reason="Создание личной комнаты"
        )
        await voice_channel.set_permissions(member, connect=True, manage_channels=True)
        await member.move_to(voice_channel)
        user_voice_channels[member.id] = voice_channel.id

        # Создание текстового канала
        text_channel = await guild.create_text_channel(
            name=f"🔊┃{member.name}",
            category=voice_category,
            overwrites={
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                member: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
        )

        # Embed + кнопки
        embed = discord.Embed(
            title="☠️ Комната Аогири создана",
            description="Ты владелец этой комнаты. Используй кнопки ниже, чтобы управлять ею — как лидер Аогири.",
            color=discord.Color.dark_red()
        )
        embed.set_thumbnail(url=AOGIRI_ICON_URL)
        embed.set_footer(text="☯️ Tokyo Ghoul: Aogiri Tree — контроль через хаос")

        view = VoiceControlButtons(owner_id=member.id)
        await text_channel.send(content=member.mention, embed=embed, view=view)

    # Удаление комнаты, если вышел и она пуста
    if before.channel and before.channel.id in user_voice_channels.values():
        channel = before.channel
        if len(channel.members) == 0:
            await channel.delete()
            to_remove = [uid for uid, cid in user_voice_channels.items() if cid == channel.id]
            for uid in to_remove:
                del user_voice_channels[uid]
            # Удалим связанный текстовый канал
            text_channel = discord.utils.get(guild.text_channels, name=f"🔊┃{member.name}")
            if text_channel:
                await text_channel.delete()

setup_moderation_commands(bot)
bot.run(os.getenv("DISCORD_TOKEN"))

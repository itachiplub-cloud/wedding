"""
games.py — WeddingVerse Group Games
====================================
Two turn-based games for Telegram groups:

  1. 🥿 Joota Chupai Auction  (/jootachupai)
     Bride's side hides shoes → groom's side bids → turns alternate
     until threshold met or coins exhausted.

  2. 🤫 Who Said It?  (/whosaidit)
     Bot posts a funny wedding quote → players vote (inline buttons)
     → most-voted player gets roasted, correct guessers earn coins.

Registration
------------
In handlers.py, inside setup_handlers(app):

    from games import setup_game_handlers
    setup_game_handlers(app)

Then add to the BotCommand list in main.py:
    BotCommand("jootachupai",  "Start Joota Chupai bidding game"),
    BotCommand("whosaidit",    "Start Who Said It? quote game"),
    BotCommand("bid",          "Place a bid in Joota Chupai"),
    BotCommand("demand",       "Raise demands (bride's side)"),
"""

import asyncio
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from pyrogram import Client, filters
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from database import db_manager

# ---------------------------------------------------------------------------
# Shared state (in-memory; one game per chat at a time)
# ---------------------------------------------------------------------------

# { chat_id: JootaGame }
_joota_games: Dict[int, "JootaGame"] = {}
# { chat_id: WhoSaidGame }
_whos_games: Dict[int, "WhoSaidGame"] = {}

TURN_TIMEOUT = 45          # seconds per turn
BID_INCREMENT_MIN = 10     # minimum bid raise
JOOTA_WIN_COINS = 120      # groom side reward on win
JOOTA_LOSE_COINS = 40      # groom side consolation
BRIDES_WIN_COINS = 100     # bride side reward
CORRECT_GUESS_COINS = 60
CORRECT_GUESS_REP = 10
ROAST_REP_LOSS = 5

# ---------------------------------------------------------------------------
# ─── GAME 1: JOOTA CHUPAI AUCTION ───────────────────────────────────────────
# ---------------------------------------------------------------------------

BRIDE_DEMANDS = [
    "We want 🍚 biryani for the whole mahalla!",
    "Promise to wash dishes for a week! 🍽️",
    "Sing a Bollywood song RIGHT NOW 🎤",
    "We want 500 coins more, minimum!",
    "Bow down and say 'Bride's side is superior' 🙏",
    "Do a bhangra move in the group 💃",
    "We demand lifetime supply of gulab jamun 🍮",
    "Triple the bid or no shoes! 👟",
]

GROOM_PLEAS = [
    "Please… the mandap is waiting 😭",
    "Have mercy! These are my best shoes 👟",
    "I'll be your personal chaiwala for a day ☕",
    "I'll name our first pet after the bride's aunt 🐕",
    "The pandit is charging by the hour! ⏰",
    "I promise to never hog the TV remote 📺",
]


@dataclass
class JootaGame:
    chat_id: int
    started_by: int
    bride_team: List[int] = field(default_factory=list)
    groom_team: List[int] = field(default_factory=list)
    current_bid: int = 50
    secret_threshold: int = 0
    turn: str = "groom"          # "groom" | "bride"
    round_num: int = 0
    max_rounds: int = 6
    active: bool = True
    turn_task: Optional[asyncio.Task] = None

    def __post_init__(self):
        self.secret_threshold = random.randint(150, 400)


async def _joota_timeout(client: Client, game: JootaGame):
    """Called when a team's turn expires."""
    await asyncio.sleep(TURN_TIMEOUT)
    if not game.active:
        return
    if game.turn == "groom":
        msg = "⏰ Groom's side took too long! Bride's side wins by default! 👰🏆"
        await _end_joota(client, game, winner="bride", reason=msg)
    else:
        msg = "⏰ Bride's side went silent! Groom's side wins by default! 🤵🏆"
        await _end_joota(client, game, winner="groom", reason=msg)


async def _end_joota(client: Client, game: JootaGame, winner: str, reason: str = ""):
    game.active = False
    if game.turn_task:
        game.turn_task.cancel()
    _joota_games.pop(game.chat_id, None)

    lines = [reason, ""]
    if winner == "groom":
        lines.append("🤵 **GROOM'S SIDE WINS!** Shoes recovered! 👟✨")
        lines.append(f"💰 Each groom-side member earns **{JOOTA_WIN_COINS} coins**!")
        for uid in game.groom_team:
            await _give_coins(uid, JOOTA_WIN_COINS)
        for uid in game.bride_team:
            await _give_coins(uid, JOOTA_LOSE_COINS)
            lines.append(f"💸 Bride's side consolation: {JOOTA_LOSE_COINS} coins each.")
    else:
        lines.append("👰 **BRIDE'S SIDE WINS!** Shoes stay hidden! 💅🏆")
        lines.append(f"💰 Each bride-side member earns **{BRIDES_WIN_COINS} coins**!")
        for uid in game.bride_team:
            await _give_coins(uid, BRIDES_WIN_COINS)
        for uid in game.groom_team:
            await _give_coins(uid, JOOTA_LOSE_COINS)

    await client.send_message(game.chat_id, "\n".join(lines))


async def _give_coins(user_id: int, amount: int):
    try:
        user = await db_manager.get_user(user_id)
        if user:
            new_coins = user.get("coins", 0) + amount
            await db_manager.update_user(user_id, {"coins": new_coins})
    except Exception:
        pass


async def _joota_next_turn(client: Client, game: JootaGame):
    """Announce whose turn it is and start timeout."""
    if game.turn_task:
        game.turn_task.cancel()

    game.round_num += 1
    if game.round_num > game.max_rounds:
        # Time's up — compare bid vs threshold
        if game.current_bid >= game.secret_threshold:
            await _end_joota(client, game, winner="groom",
                             reason=f"🏁 Final round! Bid of **{game.current_bid}** coins was enough!")
        else:
            await _end_joota(client, game, winner="bride",
                             reason=f"🏁 Final round! Bid of **{game.current_bid}** coins wasn't enough!")
        return

    if game.turn == "groom":
        plea = random.choice(GROOM_PLEAS)
        text = (
            f"🤵 **GROOM'S SIDE TURN** (Round {game.round_num}/{game.max_rounds})\n"
            f"Current bid: **{game.current_bid} coins**\n\n"
            f"_{plea}_\n\n"
            f"Use `/bid <amount>` to raise the offer, or `/bid pass` to pass.\n"
            f"⏳ {TURN_TIMEOUT}s remaining!"
        )
    else:
        demand = random.choice(BRIDE_DEMANDS)
        text = (
            f"👰 **BRIDE'S SIDE TURN** (Round {game.round_num}/{game.max_rounds})\n"
            f"Current bid: **{game.current_bid} coins**\n\n"
            f"_{demand}_\n\n"
            f"Use `/demand accept` to accept the bid (groom wins 🎉)\n"
            f"or `/demand raise` to keep holding out!\n"
            f"⏳ {TURN_TIMEOUT}s remaining!"
        )

    await client.send_message(game.chat_id, text)
    game.turn_task = asyncio.create_task(_joota_timeout(client, game))


# ---------------------------------------------------------------------------
# ─── GAME 2: WHO SAID IT? ────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

WEDDING_QUOTES = [
    "I told the caterer 'no onions' but secretly I LOVE onions 🧅",
    "I cried more at the buffet than at the vows 😭🍛",
    "I've been to 12 weddings this year. I deserve a medal. 🏅",
    "The DJ played the wrong song and honestly it was better 🎵",
    "I practiced my crying face in the mirror for 3 days 😢",
    "I'm only here for the gulab jamun 🍮",
    "I forgot the bride's name halfway through my speech 🙈",
    "I gave the couple a gift card. Fight me. 💳",
    "I told them I'm vegetarian just to get food faster 🥗",
    "I've been wearing the same sherwani since 2018 👘",
    "The henna lady gave me discount. I didn't tip. 🌿",
    "I pretended to know the baraat song for 20 minutes 🎶",
    "I took four plates to the buffet. No regrets. 🍽️",
    "I RSVP'd yes and almost didn't come 😬",
    "I cried when the flowers were the wrong shade of pink 🌸",
    "I taught the flower girl a forbidden dance move 💃",
    "I told the groom he looked handsome. I lied. 😇",
    "I hid an extra pair of shoes just in case 👟👟",
    "I planned my own wedding during the pheras 💍",
    "I sneezed during the seven vows. It echoed. 🤧",
]


@dataclass
class WhoSaidGame:
    chat_id: int
    started_by: int
    players: List[int] = field(default_factory=list)
    player_names: Dict[int, str] = field(default_factory=dict)
    current_quote: str = ""
    quote_owner_idx: int = 0       # index into players list
    votes: Dict[int, int] = field(default_factory=dict)   # voter_id → voted_player_id
    round_num: int = 0
    max_rounds: int = 5
    scores: Dict[int, int] = field(default_factory=dict)  # player_id → points
    active: bool = True
    voting_open: bool = False
    vote_task: Optional[asyncio.Task] = None


async def _whos_next_round(client: Client, game: WhoSaidGame):
    """Start the next Who Said It round."""
    if game.vote_task:
        game.vote_task.cancel()

    game.round_num += 1
    if game.round_num > game.max_rounds or len(game.players) < 2:
        await _end_whos(client, game)
        return

    game.current_quote = random.choice(WEDDING_QUOTES)
    game.votes = {}
    game.voting_open = True

    # Build inline keyboard — one button per player
    buttons = [
        [InlineKeyboardButton(
            f"🙋 {game.player_names.get(pid, str(pid))}",
            callback_data=f"wsi_vote_{game.chat_id}_{pid}"
        )]
        for pid in game.players
    ]
    markup = InlineKeyboardMarkup(buttons)

    await client.send_message(
        game.chat_id,
        f"🤫 **WHO SAID IT? — Round {game.round_num}/{game.max_rounds}**\n\n"
        f"❝ _{game.current_quote}_ ❞\n\n"
        f"👆 Tap the name of who you think said this!\n"
        f"⏳ {TURN_TIMEOUT}s to vote!",
        reply_markup=markup
    )

    game.vote_task = asyncio.create_task(_whos_vote_timeout(client, game))


async def _whos_vote_timeout(client: Client, game: WhoSaidGame):
    await asyncio.sleep(TURN_TIMEOUT)
    if not game.active or not game.voting_open:
        return
    game.voting_open = False
    await _whos_reveal(client, game)


async def _whos_reveal(client: Client, game: WhoSaidGame):
    """Tally votes and reveal the 'real' owner."""
    game.voting_open = False
    owner_id = game.players[game.quote_owner_idx % len(game.players)]
    game.quote_owner_idx += 1

    # Count votes per player
    vote_counts: Dict[int, int] = {}
    for voted_for in game.votes.values():
        vote_counts[voted_for] = vote_counts.get(voted_for, 0) + 1

    # Most-voted player
    if vote_counts:
        accused_id = max(vote_counts, key=lambda k: vote_counts[k])
        accused_name = game.player_names.get(accused_id, str(accused_id))
        accused_votes = vote_counts[accused_id]
    else:
        accused_id = None
        accused_name = "nobody"
        accused_votes = 0

    # Correct guessers (those who voted for the "owner")
    correct_voters = [uid for uid, voted in game.votes.items() if voted == owner_id]

    lines = [
        f"🎭 **REVEAL!**\n",
        f"❝ _{game.current_quote}_ ❞\n",
        f"🏷️ This was secretly attributed to: **{game.player_names.get(owner_id, str(owner_id))}**\n",
    ]

    if accused_id and accused_id != owner_id:
        lines.append(
            f"😂 Most of you blamed **{accused_name}** ({accused_votes} votes) — WRONG!\n"
        )
        # Rep hit for the falsely accused (for fun)
        try:
            user = await db_manager.get_user(accused_id)
            if user:
                new_rep = max(0, user.get("reputation", 0) - ROAST_REP_LOSS)
                await db_manager.update_user(accused_id, {"reputation": new_rep})
        except Exception:
            pass
        lines.append(f"🔥 {accused_name} gets roasted! -{ROAST_REP_LOSS} rep.\n")
    elif accused_id == owner_id:
        lines.append(f"👀 Everyone saw through **{accused_name}**! Exposed!\n")

    if correct_voters:
        names = ", ".join(game.player_names.get(u, str(u)) for u in correct_voters)
        lines.append(f"✅ Correct guessers: **{names}** — +{CORRECT_GUESS_COINS} coins, +{CORRECT_GUESS_REP} rep!\n")
        for uid in correct_voters:
            game.scores[uid] = game.scores.get(uid, 0) + CORRECT_GUESS_COINS
            await _give_coins(uid, CORRECT_GUESS_COINS)
            try:
                user = await db_manager.get_user(uid)
                if user:
                    await db_manager.update_user(uid, {"reputation": user.get("reputation", 0) + CORRECT_GUESS_REP})
            except Exception:
                pass
    else:
        lines.append("😶 Nobody guessed correctly this round!\n")

    await client.send_message(game.chat_id, "\n".join(lines))
    await asyncio.sleep(3)
    await _whos_next_round(client, game)


async def _end_whos(client: Client, game: WhoSaidGame):
    game.active = False
    _whos_games.pop(game.chat_id, None)

    if not game.scores:
        await client.send_message(game.chat_id, "🎮 **Who Said It? — Game Over!**\nNo scores this round. Better luck next time!")
        return

    sorted_scores = sorted(game.scores.items(), key=lambda x: x[1], reverse=True)
    leaderboard = "\n".join(
        f"{'🥇' if i == 0 else '🥈' if i == 1 else '🥉' if i == 2 else '▪️'} "
        f"**{game.player_names.get(uid, str(uid))}** — {pts} coins"
        for i, (uid, pts) in enumerate(sorted_scores)
    )

    winner_id, winner_pts = sorted_scores[0]
    winner_name = game.player_names.get(winner_id, str(winner_id))

    await client.send_message(
        game.chat_id,
        f"🎮 **WHO SAID IT? — FINAL RESULTS**\n\n"
        f"{leaderboard}\n\n"
        f"👑 **{winner_name}** wins with {winner_pts} coins!\n"
        f"🎊 Thanks for playing WeddingVerse!"
    )


# ---------------------------------------------------------------------------
# ─── COMMAND HANDLERS ────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def setup_game_handlers(app: Client):

    # ── /jootachupai ──────────────────────────────────────────────────────────
    @app.on_message(filters.command("jootachupai") & filters.group)
    async def cmd_jootachupai(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id

        if chat_id in _joota_games:
            await message.reply("🥿 A Joota Chupai game is already running! Use `/bid` or `/demand`.")
            return

        game = JootaGame(chat_id=chat_id, started_by=user_id)
        _joota_games[chat_id] = game

        # Starter joins groom's side by default; others join via /jointeam
        game.groom_team.append(user_id)

        await message.reply(
            "🥿 **JOOTA CHUPAI HAS BEGUN!**\n\n"
            "👟 The shoes are hidden. The negotiations START NOW!\n\n"
            "**How to join:**\n"
            "  `/jointeam groom` — join groom's bidding team\n"
            "  `/jointeam bride` — join bride's holding team\n\n"
            "Once you're ready, type `/startbidding` to begin!\n"
            "_(Minimum 1 player each side needed)_"
        )

    # ── /jointeam ─────────────────────────────────────────────────────────────
    @app.on_message(filters.command("jointeam") & filters.group)
    async def cmd_jointeam(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id
        game = _joota_games.get(chat_id)

        if not game or not game.active:
            await message.reply("No active Joota Chupai game. Start one with `/jootachupai`.")
            return

        args = message.text.split()
        if len(args) < 2 or args[1].lower() not in ("groom", "bride"):
            await message.reply("Usage: `/jointeam groom` or `/jointeam bride`")
            return

        side = args[1].lower()
        name = message.from_user.first_name

        # Remove from opposite team if already there
        if user_id in game.groom_team:
            game.groom_team.remove(user_id)
        if user_id in game.bride_team:
            game.bride_team.remove(user_id)

        if side == "groom":
            game.groom_team.append(user_id)
            await message.reply(f"🤵 **{name}** joins the Groom's side! 💪")
        else:
            game.bride_team.append(user_id)
            await message.reply(f"👰 **{name}** joins the Bride's side! 💅")

    # ── /startbidding ─────────────────────────────────────────────────────────
    @app.on_message(filters.command("startbidding") & filters.group)
    async def cmd_startbidding(client: Client, message: Message):
        chat_id = message.chat.id
        game = _joota_games.get(chat_id)

        if not game or not game.active:
            await message.reply("No active Joota Chupai game. Start one with `/jootachupai`.")
            return
        if len(game.groom_team) < 1 or len(game.bride_team) < 1:
            await message.reply("Need at least 1 player on each side! Use `/jointeam`.")
            return

        groom_names = []
        bride_names = []
        for uid in game.groom_team:
            try:
                u = await client.get_users(uid)
                groom_names.append(u.first_name)
            except Exception:
                groom_names.append(str(uid))
        for uid in game.bride_team:
            try:
                u = await client.get_users(uid)
                bride_names.append(u.first_name)
            except Exception:
                bride_names.append(str(uid))

        await message.reply(
            f"🥿 **BIDDING STARTS NOW!**\n\n"
            f"🤵 Groom's side: {', '.join(groom_names)}\n"
            f"👰 Bride's side: {', '.join(bride_names)}\n\n"
            f"Opening bid: **{game.current_bid} coins**\n"
            f"🎯 Secret threshold is hidden… bid wisely!\n"
        )
        await asyncio.sleep(2)
        await _joota_next_turn(client, game)

    # ── /bid ──────────────────────────────────────────────────────────────────
    @app.on_message(filters.command("bid") & filters.group)
    async def cmd_bid(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id
        game = _joota_games.get(chat_id)

        if not game or not game.active:
            return
        if game.turn != "groom":
            await message.reply("🛑 It's the Bride's side's turn right now!")
            return
        if user_id not in game.groom_team:
            await message.reply("You're not on the Groom's side! `/jointeam groom`")
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: `/bid <amount>` or `/bid pass`")
            return

        if args[1].lower() == "pass":
            # Passing means giving up — bride wins
            await _end_joota(client, game, winner="bride",
                             reason=f"🤵 Groom's side gave up! Bride's side wins! 👰🏆")
            return

        try:
            amount = int(args[1])
        except ValueError:
            await message.reply("Invalid amount. Use `/bid 100` or `/bid pass`.")
            return

        if amount < game.current_bid + BID_INCREMENT_MIN:
            await message.reply(
                f"Bid must be at least **{game.current_bid + BID_INCREMENT_MIN}** coins "
                f"(current: {game.current_bid})."
            )
            return

        game.current_bid = amount
        name = message.from_user.first_name

        # Check if bid meets or exceeds threshold
        if game.current_bid >= game.secret_threshold:
            await _end_joota(client, game, winner="groom",
                             reason=f"🤵 **{name}** bid **{amount} coins** — that's enough! "
                                    f"Bride's side surrenders the shoes! 👟✨")
            return

        await message.reply(f"💰 **{name}** raises the bid to **{amount} coins**!")
        game.turn = "bride"
        await _joota_next_turn(client, game)

    # ── /demand ───────────────────────────────────────────────────────────────
    @app.on_message(filters.command("demand") & filters.group)
    async def cmd_demand(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id
        game = _joota_games.get(chat_id)

        if not game or not game.active:
            return
        if game.turn != "bride":
            await message.reply("🛑 It's the Groom's side's turn right now!")
            return
        if user_id not in game.bride_team:
            await message.reply("You're not on the Bride's side! `/jointeam bride`")
            return

        args = message.text.split()
        if len(args) < 2 or args[1].lower() not in ("accept", "raise"):
            await message.reply("Usage: `/demand accept` or `/demand raise`")
            return

        name = message.from_user.first_name

        if args[1].lower() == "accept":
            await _end_joota(client, game, winner="groom",
                             reason=f"👰 **{name}** accepts the offer of **{game.current_bid} coins**! "
                                    f"Shoes returned! 🎉")
        else:
            # Raise — continue to next round
            extra = random.randint(20, 80)
            game.current_bid += extra  # bride forces a price bump
            await message.reply(
                f"👰 **{name}** raises the demand! Minimum is now **{game.current_bid} coins**! 😤"
            )
            game.turn = "groom"
            await _joota_next_turn(client, game)

    # ── /whosaidit ────────────────────────────────────────────────────────────
    @app.on_message(filters.command("whosaidit") & filters.group)
    async def cmd_whosaidit(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id

        if chat_id in _whos_games:
            await message.reply("🤫 A Who Said It? game is already running!")
            return

        game = WhoSaidGame(chat_id=chat_id, started_by=user_id)
        _whos_games[chat_id] = game

        await message.reply(
            "🤫 **WHO SAID IT? — Sign-up Open!**\n\n"
            "Each round, a juicy wedding confession appears.\n"
            "Vote on who you think 'said it' — correct guesses earn coins!\n\n"
            "Type `/joingame` to join (need 2+ players).\n"
            "Starter types `/beginwsi` when everyone is in!"
        )

    # ── /joingame ─────────────────────────────────────────────────────────────
    @app.on_message(filters.command("joingame") & filters.group)
    async def cmd_joingame(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id
        game = _whos_games.get(chat_id)

        if not game or not game.active:
            await message.reply("No active Who Said It? game. Start one with `/whosaidit`.")
            return

        if user_id in game.players:
            await message.reply("You're already in!")
            return

        game.players.append(user_id)
        game.player_names[user_id] = message.from_user.first_name
        game.scores[user_id] = 0

        await message.reply(
            f"✅ **{message.from_user.first_name}** joined Who Said It!\n"
            f"Players so far: {len(game.players)} 🎭"
        )

    # ── /beginwsi ─────────────────────────────────────────────────────────────
    @app.on_message(filters.command("beginwsi") & filters.group)
    async def cmd_beginwsi(client: Client, message: Message):
        chat_id = message.chat.id
        user_id = message.from_user.id
        game = _whos_games.get(chat_id)

        if not game or not game.active:
            await message.reply("No active Who Said It? game. Start one with `/whosaidit`.")
            return
        if user_id != game.started_by:
            await message.reply("Only the person who started the game can begin it!")
            return
        if len(game.players) < 2:
            await message.reply("Need at least 2 players! Use `/joingame`.")
            return

        random.shuffle(game.players)  # randomize quote ownership order
        await message.reply(
            f"🎮 **WHO SAID IT? — GAME START!**\n"
            f"Players: {', '.join(game.player_names.values())}\n"
            f"Rounds: {game.max_rounds} | Correct guess = {CORRECT_GUESS_COINS} coins\n\n"
            f"Get ready… 👀"
        )
        await asyncio.sleep(2)
        await _whos_next_round(client, game)

    # ── Callback: vote buttons ─────────────────────────────────────────────
    @app.on_callback_query(filters.regex(r"^wsi_vote_"))
    async def cb_wsi_vote(client: Client, callback: CallbackQuery):
        data = callback.data.split("_")
        # format: wsi_vote_{chat_id}_{player_id}
        if len(data) < 4:
            return

        chat_id = int(data[2])
        voted_for = int(data[3])
        voter_id = callback.from_user.id

        game = _whos_games.get(chat_id)
        if not game or not game.active or not game.voting_open:
            await callback.answer("Voting is closed!", show_alert=True)
            return
        if voter_id not in game.players:
            await callback.answer("You're not in this game! Join next time with /joingame.", show_alert=True)
            return
        if voter_id == voted_for:
            await callback.answer("You can't vote for yourself! 😄", show_alert=True)
            return
        if voter_id in game.votes:
            await callback.answer("You already voted this round!", show_alert=True)
            return

        game.votes[voter_id] = voted_for
        voted_name = game.player_names.get(voted_for, str(voted_for))
        await callback.answer(f"✅ Voted for {voted_name}!")

        # If everyone voted, reveal early
        eligible_voters = [p for p in game.players if p != voted_for]
        if len(game.votes) >= len(game.players) - 1:
            game.voting_open = False
            if game.vote_task:
                game.vote_task.cancel()
            await _whos_reveal(client, game)
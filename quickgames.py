"""
quickgames.py — WeddingVerse Quick Reaction Mini-Games
========================================================
15 fast, reaction-based mini-games ported from the original
WeddingVerse v1 bot (games_data.py / games_commands.py / games_handler.py)
into the new architecture:

  • Per-chat state (works in groups AND DMs — one active game per chat)
  • Rewards go through db_manager (SQLite) — same coins/reputation
    economy as the rest of the bot.
  • Registered via setup_quick_games(client) from handlers.py.

Games included
--------------
  /chair      — Musical Chairs        (5 players, multi-round)
  /emoji      — Guess The Wedding Emoji
  /typefast   — Fast Typing Race
  /foodrush   — Food Rush
  /giftdrop   — Lucky Gift Drop
  /monkey     — Monkey Attack
  /confetti   — Confetti Storm
  /ring       — Ring Hunt
  /gate       — Gate Crasher
  /cake       — Cake Rescue
  /dhol       — Baraat Beat
  /letter     — Love Letter Scramble
  /scramble   — Wedding Word Scramble
  /react      — Reaction Shot
  /mic        — Mic Grab

All games are type-the-keyword-first based. Whoever types the
correct word/phrase first in the chat wins coins + reputation.
"""

import asyncio
import random
from datetime import datetime

from pyrogram import Client, filters
from pyrogram.types import Message

from database import db_manager

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

EMOJIS = {
    "Joota Chupai": "👞🙈💰",
    "Haldi Ceremony": "💛🧴👰",
    "Mehendi": "✋🌿💚",
    "Sangeet Night": "🎵💃🕺",
    "Wedding Cake": "🎂💍",
    "Baraat": "🐎🥁🎺",
    "Bride": "👰💐",
    "Groom": "🤵💍",
    "DJ Booth": "🎧🔊🎵",
    "Buffet": "🍛🍕🍰",
}

WEDDING_WORDS = ["BRIDE", "GROOM", "MANDAP", "SANGEET", "MEHENDI",
                 "HALDI", "BARAAT", "DULHAN", "DULHA", "JAIMALA"]

RING_LOCATIONS = ["Garden", "Stage", "Buffet", "DJ Booth", "Mandap",
                  "Rooftop", "Flower Decoration", "Photo Booth"]

# Per-chat active game state. One quick-game per chat at a time.
# { chat_id: { ...state... } }
_ACTIVE_GAMES: dict[int, dict] = {}


def _new_state() -> dict:
    return {
        "type": None,
        "answer": None,
        "participants": [],
        "started": False,
        "winner": None,
        "round": 0,
        "eliminated": [],
        "round_winners": [],
        "music_stopped_at": None,
        "expected_text": None,
        "scrambled": None,
        "dish": None,
        "location": None,
    }


def _get_game(chat_id: int) -> dict:
    if chat_id not in _ACTIVE_GAMES:
        _ACTIVE_GAMES[chat_id] = _new_state()
    return _ACTIVE_GAMES[chat_id]


async def _award(user_id: int, coins: int = 0, reputation: int = 0, won: bool = False):
    """Apply coin/reputation rewards through db_manager and track games played/won."""
    user = await db_manager.get_user(user_id)
    if not user:
        # Auto-create a minimal profile so quick-games work even pre /start
        await db_manager.update_user(user_id, {
            "id": user_id,
            "reputation": 0,
            "coins": 0,
            "achievements": [],
            "titles": ["Guest"],
            "inventory": {},
            "games_played": 0,
            "games_won": 0,
        })
        user = await db_manager.get_user(user_id)

    updates = {
        "coins": user.get("coins", 0) + coins,
        "reputation": user.get("reputation", 0) + reputation,
        "games_played": user.get("games_played", 0) + 1,
    }
    if won:
        updates["games_won"] = user.get("games_won", 0) + 1
    await db_manager.update_user(user_id, updates)


def _name(user) -> str:
    return user.first_name or user.username or str(user.id)


# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

def setup_quick_games(client: Client):

    # ════════════════════════════════════════════════════════════
    #  Shared text-message detector — handles "answers" for all games
    # ════════════════════════════════════════════════════════════

    @client.on_message(filters.text & ~filters.command([
        "chair", "emoji", "typefast", "foodrush", "giftdrop", "monkey",
        "confetti", "ring", "gate", "cake", "dhol", "letter", "scramble",
        "react", "mic",
    ]), group=2)
    async def detect_quick_game_action(client: Client, message: Message):
        if not message.from_user or not message.text:
            return

        chat_id = message.chat.id
        game = _ACTIVE_GAMES.get(chat_id)
        if not game or game["type"] is None:
            return

        user_id = message.from_user.id
        username = _name(message.from_user)
        text = message.text.lower().strip()

        # ========== MUSICAL CHAIRS ==========
        if game["type"] == "musical_chairs":
            if not game["started"] and text == "join":
                if user_id not in game["participants"] and len(game["participants"]) < 5:
                    game["participants"].append(user_id)
                    await message.reply_text(
                        f"✅ **{username} joined the dance!** ({len(game['participants'])}/5)"
                    )
                    if len(game["participants"]) == 5:
                        await message.reply_text(
                            "🎉 **5 players joined!** 🎉\n\n"
                            "🪑 Let the Musical Chairs begin!"
                        )
                        await _start_musical_chairs_round(chat_id, client)

            elif game["started"] and text == "sit":
                if (user_id in game["participants"]
                        and user_id not in game["eliminated"]
                        and user_id not in game["round_winners"]):
                    reaction_time = (datetime.now() - game["music_stopped_at"]).total_seconds()
                    await message.reply_text(
                        f"🪑 **CHAIR CLAIMED!**\n\n"
                        f"🥇 **{username}** grabbed the chair first!\n"
                        f"⚡ Reaction time: {reaction_time:.2f}s\n\n"
                        f"🎯 Safe for another round!"
                    )
                    game["round_winners"].append(user_id)

                    active_players = [p for p in game["participants"] if p not in game["eliminated"]]
                    if len(game["round_winners"]) == len(active_players) - 1:
                        sat_players = game["round_winners"]
                        eliminated = [p for p in active_players if p not in sat_players]
                        game["eliminated"].extend(eliminated)

                        eliminated_names = []
                        for eid in eliminated:
                            try:
                                u = await client.get_users(eid)
                                eliminated_names.append(_name(u))
                            except Exception:
                                eliminated_names.append(f"User {eid}")

                        if eliminated_names:
                            await client.send_message(
                                chat_id,
                                f"❌ **ELIMINATED:** {', '.join(eliminated_names)}\n\n"
                                f"💫 {len(active_players) - 1} players remain in the game!"
                            )

                        await _start_musical_chairs_round(chat_id, client)

        # ========== GUESS THE EMOJI ==========
        elif game["type"] == "guess_emoji" and game["started"]:
            if text == game["answer"]:
                await message.reply_text(
                    f"🎭 **CORRECT!**\n\n"
                    f"🏆 **{username}** answered first!\n\n"
                    f"🎉 What a brilliant guess!"
                )
                await _award(user_id, 20, 15, True)
                await _announce_winner(client, chat_id, username, "GUESS THE EMOJI", 20, 15)
                game["type"] = None

        # ========== FAST TYPING ==========
        elif game["type"] == "fast_typing" and game["started"]:
            if text == game["answer"]:
                await message.reply_text(
                    f"⚡ **LIGHTNING FINGERS!**\n\n"
                    f"✅ **{username}** typed perfectly first!\n"
                    f"📝 `{text}`\n\n"
                    f"⌨️ World-class typing speed! 🎯"
                )
                await _award(user_id, 15, 10, True)
                await _announce_winner(client, chat_id, username, "FAST TYPING", 15, 10)
                game["type"] = None

        # ========== FOOD RUSH ==========
        elif game["type"] == "food_rush" and game["started"]:
            if text == "eat":
                await message.reply_text(
                    f"🍛 **YUMMY!**\n\n"
                    f"🍽️ **{username}** ate the {game.get('dish', 'Golden Biryani')}!\n"
                    f"👑 Best dish claimed by the fastest foodie!\n\n"
                    f"😋 Everyone else misses out!"
                )
                await _award(user_id, 10, 5, True)
                await _announce_winner(client, chat_id, username, "FOOD RUSH", 10, 5)
                game["type"] = None

        # ========== GIFT DROP ==========
        elif game["type"] == "gift_drop" and game["started"]:
            if text == "open":
                reward_type = random.choice(["coins", "reputation", "badge"])
                if reward_type == "coins":
                    coins = random.randint(20, 100)
                    await _award(user_id, coins, 0, True)
                    msg = f"💰 Found **{coins} Coins** inside!"
                elif reward_type == "reputation":
                    rep = random.randint(10, 50)
                    await _award(user_id, 0, rep, True)
                    msg = f"⭐ Gained **{rep} Reputation** points!"
                else:
                    await _award(user_id, 50, 25, True)
                    msg = "🏅 Received a **Rare Wedding Badge** +50 Coins +25 Reputation!"

                await message.reply_text(
                    f"🎁 **GIFT OPENED!**\n\n"
                    f"🎀 **{username}** opened the gift first!\n"
                    f"{msg}\n\n"
                    f"✨ What a lucky guest!"
                )
                game["type"] = None

        # ========== MONKEY ATTACK ==========
        elif game["type"] == "monkey_attack" and game["started"]:
            if text == "catch":
                await message.reply_text(
                    f"🐒 **CAUGHT!**\n\n"
                    f"✅ **{username}** caught the monkey red-handed!\n"
                    f"🍰 The wedding cake is SAVED!\n\n"
                    f"🦸 Wedding hero right here!"
                )
                await _award(user_id, 15, 8, True)
                await _announce_winner(client, chat_id, username, "MONKEY ATTACK", 15, 8)
                game["type"] = None

        # ========== CONFETTI ==========
        elif game["type"] == "confetti" and game["started"]:
            if text == "grab":
                confetti = random.randint(5, 50)
                await _award(user_id, 0, confetti, True)
                await message.reply_text(
                    f"🎊 **CONFETTI COLLECTED!**\n\n"
                    f"✨ **{username}** grabbed {confetti} confetti pieces!\n"
                    f"🎉 Celebration points added to reputation!\n\n"
                    f"⭐ +{confetti} Reputation"
                )
                game["type"] = None

        # ========== RING HUNT ==========
        elif game["type"] == "ring_hunt" and game["started"]:
            if text == game["answer"]:
                await message.reply_text(
                    f"💍 **RING FOUND!**\n\n"
                    f"👑 **{username}** discovered the lost ring near the **{game['location']}**!\n\n"
                    f"✨ The wedding can now proceed! What a hero!"
                )
                await _award(user_id, 25, 15, True)
                await _announce_winner(client, chat_id, username, "RING HUNT", 25, 15)
                game["type"] = None

        # ========== GATE CRASHER ==========
        elif game["type"] == "gate_crasher" and game["started"]:
            if text == "stop":
                await message.reply_text(
                    f"🚪 **INTRUDER STOPPED!**\n\n"
                    f"🛑 **{username}** heroically stopped the gate crasher!\n"
                    f"🔒 Wedding security at its finest!\n\n"
                    f"🎉 The celebration continues safely!"
                )
                await _award(user_id, 10, 5, True)
                await _announce_winner(client, chat_id, username, "GATE CRASHER", 10, 5)
                game["type"] = None

        # ========== CAKE RESCUE ==========
        elif game["type"] == "cake_rescue" and game["started"]:
            if text == "save":
                await message.reply_text(
                    f"🎂 **CAKE SAVED!**\n\n"
                    f"🦸 **{username}** caught the falling cake with perfect timing!\n"
                    f"🍰 The 5-tier masterpiece is SAFE!\n\n"
                    f"🎊 Wedding dessert disaster averted!"
                )
                await _award(user_id, 20, 10, True)
                await _announce_winner(client, chat_id, username, "CAKE RESCUE", 20, 10)
                game["type"] = None

        # ========== BARAAT BEAT ==========
        elif game["type"] == "baraat_beat" and game["started"]:
            if text == "dhol":
                await message.reply_text(
                    f"🥁 **DHOL MASTER!**\n\n"
                    f"🎵 **{username}** brought the energy back to the baraat!\n"
                    f"💃 The wedding procession is dancing again!\n\n"
                    f"🎉 DHA NA DHIN DHIN NA! 🥁"
                )
                await _award(user_id, 15, 8, True)
                await _announce_winner(client, chat_id, username, "BARAAT BEAT", 15, 8)
                game["type"] = None

        # ========== LOVE LETTER SCRAMBLE ==========
        elif game["type"] == "love_letter" and game["started"]:
            if text == game["answer"]:
                await message.reply_text(
                    f"💌 **LOVE LETTER DECODED!**\n\n"
                    f"💘 **{username}** unscrambled '{game['scrambled']}' to '{text.upper()}'!\n"
                    f"💕 What a romantic mind!\n\n"
                    f"📜 The secret message revealed!"
                )
                await _award(user_id, 15, 10, True)
                await _announce_winner(client, chat_id, username, "LOVE LETTER", 15, 10)
                game["type"] = None

        # ========== WORD SCRAMBLE ==========
        elif game["type"] == "word_scramble" and game["started"]:
            if text == game["answer"]:
                await message.reply_text(
                    f"🔤 **WORD MASTER!**\n\n"
                    f"🧠 **{username}** unscrambled '{game['scrambled']}' to '{text.upper()}'!\n"
                    f"🎯 Perfect wedding vocabulary!\n\n"
                    f"🏆 First and fastest!"
                )
                await _award(user_id, 12, 8, True)
                await _announce_winner(client, chat_id, username, "WORD SCRAMBLE", 12, 8)
                game["type"] = None

        # ========== REACTION SHOT ==========
        elif game["type"] == "reaction_shot" and game["started"]:
            if text == "hit":
                await message.reply_text(
                    f"🎯 **REACTION KING!**\n\n"
                    f"⚡ **{username}** hit with lightning-fast reflexes!\n"
                    f"🔥 Neural speed: OFF THE CHARTS!\n\n"
                    f"🎯 BULLSEYE!"
                )
                await _award(user_id, 20, 15, True)
                await _announce_winner(client, chat_id, username, "REACTION SHOT", 20, 15)
                game["type"] = None

        # ========== MIC GRAB ==========
        elif game["type"] == "mic_grab" and game["started"]:
            if text == "grab":
                await message.reply_text(
                    f"🎤 **MIC GRABBED!**\n\n"
                    f"🎙️ **{username}** grabbed the mic and stole the spotlight!\n"
                    f"⭐ The new wedding anchor has arrived!\n\n"
                    f"🎤 CHECK ONE TWO... Is this thing on?"
                )
                await _award(user_id, 12, 8, True)
                await _announce_winner(client, chat_id, username, "MIC GRAB", 12, 8)
                game["type"] = None

    # ════════════════════════════════════════════════════════════
    #  Musical Chairs round logic
    # ════════════════════════════════════════════════════════════

    async def _start_musical_chairs_round(chat_id: int, client: Client):
        game = _ACTIVE_GAMES.get(chat_id)
        if not game or game["type"] != "musical_chairs":
            return

        active_players = [p for p in game["participants"] if p not in game["eliminated"]]

        if len(active_players) <= 1:
            winner_id = active_players[0] if active_players else None
            if winner_id:
                try:
                    winner = await client.get_users(winner_id)
                    wname = _name(winner)
                except Exception:
                    wname = f"User {winner_id}"
                await _award(winner_id, 50, 20, True)
                await _announce_winner(client, chat_id, wname, "MUSICAL CHAIRS", 50, 20)
            game["type"] = None
            return

        game["round"] += 1
        game["round_winners"] = []
        music_duration = random.randint(1, 8)

        await client.send_message(
            chat_id,
            f"🎵 **Round {game['round']} - Music Started...**\n\n"
            f"💃 Dance while the wedding music plays!\n"
            f"⏱️ Music stops in {music_duration}s\n\n"
            f"🪑 Chairs left: {len(active_players) - 1}"
        )

        await asyncio.sleep(music_duration)

        game["started"] = True
        game["music_stopped_at"] = datetime.now()

        await client.send_message(
            chat_id,
            "🛑 **MUSIC STOPPED!**\n\n"
            "🚨 **QUICK!** Type:\n\n"
            "**sit**\n\n"
            "🎯 First to type wins the chair!"
        )

        await asyncio.sleep(10)
        if game["type"] == "musical_chairs" and game["started"]:
            active = [p for p in game["participants"] if p not in game["eliminated"]]
            if active and len(game["round_winners"]) == 0:
                eliminated = random.choice(active)
                game["eliminated"].append(eliminated)
                try:
                    eliminated_user = await client.get_users(eliminated)
                    ename = _name(eliminated_user)
                except Exception:
                    ename = f"User {eliminated}"
                await client.send_message(
                    chat_id,
                    f"⏰ Time's up! No one grabbed a chair!\n\n"
                    f"❌ {ename} is eliminated randomly!\n\n"
                    f"💫 {len(active) - 1} players remain!"
                )
                await _start_musical_chairs_round(chat_id, client)

    # ════════════════════════════════════════════════════════════
    #  Winner announcements
    # ════════════════════════════════════════════════════════════

    async def _announce_winner(client: Client, chat_id: int, username: str,
                                game_name: str, coins: int, reputation: int):
        messages = {
            "MUSICAL CHAIRS": [
                f"🪑 **CHAIR MASTER!**\n\n👑 {username} danced their way to victory and claimed the final chair! 🎉",
                f"🎵 **WHAT A PERFORMANCE!**\n\n🏆 {username} survived all rounds and became the Musical Chairs Champion!",
            ],
            "GUESS THE EMOJI": [
                f"🎭 **EMOJI GENIUS!**\n\n🧠 {username} cracked the code before anyone else!",
                f"💡 **BRIGHT MIND!**\n\n✨ {username} guessed it right and won the emoji challenge!",
            ],
            "FOOD RUSH": [
                f"🍛 **HUNGRY WINNER!**\n\n😋 {username} grabbed the delicious dish first!",
                f"🍽️ **FOODIE ALERT!**\n\n👑 {username} became the hero of the buffet!",
            ],
            "MONKEY ATTACK": [
                f"🐒 **MONKEY DEFEATED!**\n\n🏆 {username} saved the wedding cake and became the hero of the buffet!",
                f"🦸 **CAKE SAVIOR!**\n\n✨ {username} caught the monkey red-handed!",
            ],
        }
        default_msgs = [
            f"🎉 **WINNER!**\n\n👑 {username} won the {game_name}!",
            f"🏆 **AMAZING!**\n\n⭐ {username} takes the crown in {game_name}!",
        ]
        msg_list = messages.get(game_name, default_msgs)
        celebration = random.choice(msg_list)

        await client.send_message(
            chat_id,
            f"{celebration}\n\n"
            f"💰 **+{coins} Coins**\n"
            f"⭐ **+{reputation} Reputation**\n\n"
            f"🎊 Let's hear it for {username}! 🎊"
        )

    # ════════════════════════════════════════════════════════════
    #  Command handlers
    # ════════════════════════════════════════════════════════════

    def _busy_check(chat_id: int) -> bool:
        game = _get_game(chat_id)
        return game["type"] is not None

    # ---------------- /chair ----------------
    @client.on_message(filters.command("chair"))
    async def cmd_chair(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ A game is already running! Wait for it to finish.")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({
            "type": "musical_chairs",
            "answer": "sit",
            "participants": [],
            "started": False,
            "round": 0,
            "eliminated": [],
            "round_winners": [],
        })
        await message.reply_text(
            "🪑 **Wedding Musical Chairs Started!**\n\n"
            "👥 **Players Needed:** 5\n\n"
            "✨ Type **JOIN** to participate.\n\n"
            "**Current Players:**\n0/5\n\n"
            "🎉 First 5 guests to join will dance for the chair!"
        )

    # ---------------- /emoji ----------------
    @client.on_message(filters.command("emoji"))
    async def cmd_emoji(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ A game is already running!")
            return
        answer, emojis = random.choice(list(EMOJIS.items()))
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "guess_emoji", "answer": answer.lower(), "started": True})

        await message.reply_text(
            f"🎭 **Guess The Wedding Event!**\n\n"
            f"{emojis}\n\n"
            f"💡 First guest to type the correct answer wins!\n"
            f"⏱️ You have 30 seconds..."
        )
        await asyncio.sleep(30)
        if game["type"] == "guess_emoji":
            await message.reply_text("⏰ Time's up! No one guessed correctly. 📖 Answer: " + answer)
            game["type"] = None

    # ---------------- /typefast ----------------
    @client.on_message(filters.command("typefast"))
    async def cmd_typefast(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        texts = ["SHAADI_2026", "BRIDE_GROOM", "WEDDINGVERSE", "DULHA_RAJA", "DULHAN_RANI", "SAAT_FERE"]
        selected = random.choice(texts)
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "fast_typing", "answer": selected.lower(), "started": True})

        await message.reply_text(
            f"⚡ **Wedding Fast Typing Game!**\n\n"
            f"📝 Type EXACTLY:\n\n"
            f"`{selected}`\n\n"
            f"⌨️ Fastest fingers win!\n"
            f"⏱️ 20 seconds..."
        )
        await asyncio.sleep(20)
        if game["type"] == "fast_typing":
            await message.reply_text("⏰ Time's up! No one typed correctly.")
            game["type"] = None

    # ---------------- /foodrush ----------------
    @client.on_message(filters.command("foodrush"))
    async def cmd_foodrush(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        dishes = ["Golden Biryani", "Butter Chicken", "Paneer Tikka", "Gulab Jamun", "Jalebi", "Ice Cream"]
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "food_rush", "answer": "eat", "started": True, "dish": random.choice(dishes)})

        await message.reply_text(
            f"🍛 **{game['dish']} Appeared!**\n\n"
            f"🔥 First guest to type **eat** claims this delicious dish!\n\n"
            f"💬 Type: `eat`"
        )
        await asyncio.sleep(15)
        if game["type"] == "food_rush":
            await message.reply_text("😢 No one ate the dish! 🍛 Food got cold and was taken away.")
            game["type"] = None

    # ---------------- /giftdrop ----------------
    @client.on_message(filters.command("giftdrop"))
    async def cmd_giftdrop(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "gift_drop", "answer": "open", "started": True})

        await message.reply_text(
            "🎁 **Mystery Wedding Gift Appeared!**\n\n"
            "✨ First player to type **open** claims the surprise!\n\n"
            "💬 Type: `open`"
        )
        await asyncio.sleep(15)
        if game["type"] == "gift_drop":
            await message.reply_text("💔 Gift disappeared! No one opened it in time.")
            game["type"] = None

    # ---------------- /monkey ----------------
    @client.on_message(filters.command("monkey"))
    async def cmd_monkey(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "monkey_attack", "answer": "catch", "started": True})

        await message.reply_text(
            "🐒 **MONKEY ATTACK!**\n\n"
            "🍰 A monkey stole the wedding cake!\n\n"
            "🚨 First guest to type **catch** saves the dessert!\n\n"
            "💬 Type: `catch`"
        )
        await asyncio.sleep(12)
        if game["type"] == "monkey_attack":
            await message.reply_text("🐒 Monkey escaped with the cake! 🍰 Game over.")
            game["type"] = None

    # ---------------- /confetti ----------------
    @client.on_message(filters.command("confetti"))
    async def cmd_confetti(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "confetti", "answer": "grab", "started": True})

        await message.reply_text(
            "🎊 **CONFETTI STORM!**\n\n"
            "✨ Glittering confetti is falling everywhere!\n\n"
            "⚡ Quickly type **grab** to collect!\n\n"
            "💬 Type: `grab`"
        )
        await asyncio.sleep(10)
        if game["type"] == "confetti":
            await message.reply_text("💨 Confetti storm ended! No one grabbed any.")
            game["type"] = None

    # ---------------- /ring ----------------
    @client.on_message(filters.command("ring"))
    async def cmd_ring(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        location = random.choice(RING_LOCATIONS)
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({
            "type": "ring_hunt", "answer": location.lower(),
            "started": True, "location": location,
        })

        await message.reply_text(
            "💍 **Wedding Ring Lost!**\n\n"
            "📍 The couple's precious ring is somewhere at the venue!\n\n"
            "🔍 Guess the location:\n"
            f"{' • '.join(RING_LOCATIONS)}\n\n"
            "💬 Type your answer!"
        )
        await asyncio.sleep(25)
        if game["type"] == "ring_hunt":
            await message.reply_text(f"⏰ Ring not found! It was at the **{location}** 💍")
            game["type"] = None

    # ---------------- /gate ----------------
    @client.on_message(filters.command("gate"))
    async def cmd_gate(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "gate_crasher", "answer": "stop", "started": True})

        await message.reply_text(
            "🚪 **Gate Crasher Alert!**\n\n"
            "👤 Someone is trying to enter the wedding without an invite!\n\n"
            "🛑 First guest to type **stop** stops the intruder!\n\n"
            "💬 Type: `stop`"
        )
        await asyncio.sleep(10)
        if game["type"] == "gate_crasher":
            await message.reply_text("🚪 Intruder got in! No one stopped them in time.")
            game["type"] = None

    # ---------------- /cake ----------------
    @client.on_message(filters.command("cake"))
    async def cmd_cake(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "cake_rescue", "answer": "save", "started": True})

        await message.reply_text(
            "🎂 **CAKE RESCUE!**\n\n"
            "😱 The 5-tier wedding cake is falling!\n\n"
            "🦸 First hero to type **save** catches the cake!\n\n"
            "💬 Type: `save`"
        )
        await asyncio.sleep(10)
        if game["type"] == "cake_rescue":
            await message.reply_text("💔 Cake crashed! No one saved it in time.")
            game["type"] = None

    # ---------------- /dhol ----------------
    @client.on_message(filters.command("dhol"))
    async def cmd_dhol(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "baraat_beat", "answer": "dhol", "started": True})

        await message.reply_text(
            "🥁 **BARAAT BEAT!**\n\n"
            "🎵 The baraat needs energy! The dhol player is tired!\n\n"
            "💪 First guest to type **dhol** keeps the beat alive!\n\n"
            "💬 Type: `dhol`"
        )
        await asyncio.sleep(12)
        if game["type"] == "baraat_beat":
            await message.reply_text("🥁 Baraat stopped! No one played the dhol.")
            game["type"] = None

    # ---------------- /letter ----------------
    @client.on_message(filters.command("letter"))
    async def cmd_letter(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        scrambles = {
            "LOVE": "EVOL", "HEART": "TRAEH", "MARRY": "YRRAM",
            "COUPLE": "ELPUOC", "ROMANCE": "ECNAMOR",
        }
        word = random.choice(list(scrambles.keys()))
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({
            "type": "love_letter", "answer": word.lower(),
            "started": True, "scrambled": scrambles[word],
        })

        await message.reply_text(
            "💌 **Love Letter Scramble!**\n\n"
            "🔤 Unscramble this word:\n\n"
            f"**{scrambles[word]}**\n\n"
            "💡 First correct answer wins romantic points!\n\n"
            "💬 Type the unscrambled word!"
        )
        await asyncio.sleep(20)
        if game["type"] == "love_letter":
            await message.reply_text(f"⏰ No one unscrambled! Answer: **{word}** 💌")
            game["type"] = None

    # ---------------- /scramble ----------------
    @client.on_message(filters.command("scramble"))
    async def cmd_scramble(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        word = random.choice(WEDDING_WORDS)
        scrambled = ''.join(random.sample(word, len(word)))
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({
            "type": "word_scramble", "answer": word.lower(),
            "started": True, "scrambled": scrambled,
        })

        await message.reply_text(
            "🔤 **Wedding Word Scramble!**\n\n"
            "❓ Unscramble this wedding word:\n\n"
            f"**{scrambled}**\n\n"
            "🎁 First correct answer wins!\n\n"
            "💬 Type your answer!"
        )
        await asyncio.sleep(20)
        if game["type"] == "word_scramble":
            await message.reply_text(f"⏰ Time's up! Answer: **{word}**")
            game["type"] = None

    # ---------------- /react ----------------
    @client.on_message(filters.command("react"))
    async def cmd_react(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        delay = random.randint(1, 8)
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "reaction_shot", "answer": "hit", "started": False})

        await message.reply_text(
            "🎯 **REACTION SHOT!**\n\n"
            "⏱️ Get ready...\n"
            f"🕐 The signal will come in {delay} seconds!\n\n"
            "👀 Stay alert!"
        )
        await asyncio.sleep(delay)

        game["started"] = True
        await message.reply_text(
            "🚨 **NOW!**\n\n"
            "⚡ Type **hit** as fast as you can!\n\n"
            "💬 Type: `hit`"
        )
        await asyncio.sleep(8)
        if game["type"] == "reaction_shot":
            await message.reply_text("⏰ No one reacted in time! 😴")
            game["type"] = None

    # ---------------- /mic ----------------
    @client.on_message(filters.command("mic"))
    async def cmd_mic(client: Client, message: Message):
        chat_id = message.chat.id
        if _busy_check(chat_id):
            await message.reply_text("❌ Game in progress!")
            return
        _ACTIVE_GAMES[chat_id] = _new_state()
        game = _ACTIVE_GAMES[chat_id]
        game.update({"type": "mic_grab", "answer": "grab", "started": True})

        await message.reply_text(
            "🎤 **MICROPHONE DROPPED!**\n\n"
            "🎙️ The anchor dropped the mic during a speech!\n\n"
            "🎯 First guest to type **grab** takes the spotlight!\n\n"
            "💬 Type: `grab`"
        )
        await asyncio.sleep(10)
        if game["type"] == "mic_grab":
            await message.reply_text("🎤 Mic rolled away! No one grabbed it.")
            game["type"] = None

    print("✅ Quick mini-games registered (15 games, db_manager rewards)!")

    return {
        "chair": cmd_chair, "emoji": cmd_emoji, "typefast": cmd_typefast,
        "foodrush": cmd_foodrush, "giftdrop": cmd_giftdrop, "monkey": cmd_monkey,
        "confetti": cmd_confetti, "ring": cmd_ring, "gate": cmd_gate,
        "cake": cmd_cake, "dhol": cmd_dhol, "letter": cmd_letter,
        "scramble": cmd_scramble, "react": cmd_react, "mic": cmd_mic,
    }
import asyncio
import random
from typing import List, Optional
from pyrogram import Client

from database import db_manager

class EventGameEngine:
    def __init__(self, client: Client):
        self.client = client

    async def _update_stats(self, user_id: int, rep_gain: int, coin_gain: int, achievement: Optional[str] = None):
        user = await db_manager.get_user(user_id)
        if user:
            new_rep = user.get("reputation", 0) + rep_gain
            new_coins = user.get("coins", 0) + coin_gain
            await db_manager.update_user(user_id, {"reputation": new_rep, "coins": new_coins})
        if achievement:
            await db_manager.add_achievement(user_id, achievement, coin_gain, rep_gain)

    # ==================== DECORATION FESTIVAL ====================
    async def run_decoration_festival(self, chat_id: int, user_id: int):
        areas = ["Mandap", "Stage", "Entrance Gate", "Selfie Corner", "DJ Booth", "Dance Floor"]
        area = random.choice(areas)
        materials = ["flowers", "lights", "drapery", "balloons", "ribbons"]
        material = random.choice(materials)
        
        await self.client.send_message(chat_id, f"🎨 DECORATION FESTIVAL! Help decorate the {area} with {material}!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 15, 30, "Master Decorator")
        await self.client.send_message(chat_id, f"🌸 User decorated the {area} beautifully! +15 Rep, +30 Coins!")

    # ==================== FIREWORK FESTIVAL ====================
    async def run_firework_festival(self, chat_id: int, user_id: int):
        colors = ["golden", "silver", "rainbow", "crimson", "emerald"]
        color = random.choice(colors)
        
        await self.client.send_message(chat_id, f"🎆 FIREWORK FESTIVAL! The sky lights up with {color} fireworks!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 25, 50, "Firework Master")
        await self.client.send_message(chat_id, f"✨ Spectacular display! +25 Rep, +50 Coins!")

    # ==================== KIDS CHAOS ====================
    async def run_kids_chaos(self, chat_id: int, user_id: int):
        chaos_events = [
            "🎈 Balloon Theft - Kids stole all the balloons!",
            "💦 Water Gun Attack - Kids are spraying everyone!",
            "🎉 Confetti Explosion - Confetti everywhere!",
            "🍰 Cake Fingerprints - Tiny fingers in the cake!",
            "🏃 Running Wild - Kids racing around the venue!"
        ]
        event = random.choice(chaos_events)
        
        await self.client.send_message(chat_id, f"🎈 KIDS CHAOS! {event}")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 10, 20, "Child Whisperer")
        await self.client.send_message(chat_id, f"👶 Chaos contained! +10 Rep, +20 Coins!")

    # ==================== PUZZLE MASTER ====================
    async def run_puzzle_master(self, chat_id: int, user_id: int):
        puzzles = [
            ("Riddle: What has keys but no locks?", "Piano"),
            ("Riddle: What has a face and two hands but no arms?", "Clock"),
            ("Riddle: What gets wetter as it dries?", "Towel"),
        ]
        puzzle, answer = random.choice(puzzles)
        
        await self.client.send_message(chat_id, f"🧩 PUZZLE MASTER!\n{puzzle}\nType the answer!")
        await asyncio.sleep(5)
        await self._update_stats(user_id, 35, 70, "Puzzle Genius")
        await self.client.send_message(chat_id, f"🧠 Brilliant! +35 Rep, +70 Coins!")

    # ==================== COSTUME PARTY ====================
    async def run_costume_party(self, chat_id: int, user_id: int):
        costumes = ["King", "Queen", "Pirate", "Ninja", "Superhero", "Villain", "Monkey", "Ghost", "Robot", "Wizard"]
        costume = random.choice(costumes)
        reactions = ["amazing", "hilarious", "creative", "fabulous", "epic"]
        reaction = random.choice(reactions)
        
        await self.client.send_message(chat_id, f"🎭 COSTUME PARTY! User dressed as a {costume}!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 20, 45, "Fashion Icon")
        await self.client.send_message(chat_id, f"👑 {reaction.capitalize()} costume! +20 Rep, +45 Coins!")

    # ==================== WEDDING OLYMPICS ====================
    async def run_wedding_olympics(self, chat_id: int, user_id: int):
        events = ["Chair Race", "Dance Marathon", "Sack Race", "Tug of War", "Spoon Egg Race", "Three-Legged Race"]
        event = random.choice(events)
        
        await self.client.send_message(chat_id, f"🏃 WEDDING OLYMPICS! {event} competition starts now!")
        await asyncio.sleep(3)
        await self._update_stats(user_id, 30, 80, "Olympic Champion")
        await self.client.send_message(chat_id, f"🥇 Gold medal winner! +30 Rep, +80 Coins!")

    # ==================== MIDNIGHT MYSTERIES ====================
    async def run_midnight_mysteries(self, chat_id: int, user_id: int):
        mysteries = [
            "👻 Ghost Bride appears in the garden!",
            "🔑 Mysterious key found under the mandap!",
            "📜 Ancient scroll discovered in the basement!",
            "🌙 Shadow figure spotted on the rooftop!",
            "🕯️ Candles flicker mysteriously!"
        ]
        mystery = random.choice(mysteries)
        
        await self.client.send_message(chat_id, f"🌙 MIDNIGHT MYSTERY! {mystery}")
        await asyncio.sleep(3)
        await self._update_stats(user_id, 40, 100, "Mystery Solver")
        await self.client.send_message(chat_id, f"🕯️ Mystery solved! +40 Rep, +100 Coins!")

    # ==================== LEGENDARY EVENTS ====================
    async def run_legendary_event(self, chat_id: int, user_id: int):
        if random.random() > 0.05:  # 5% chance
            return
        
        legendary = [
            "🐘 GOLDEN ELEPHANT arrives with royal blessings!",
            "👑 ROYAL WEDDING BLESSING from the king himself!",
            "💰 TREASURE CARAVAN delivers ancient riches!",
            "⭐ CELEBRITY GUEST makes a surprise appearance!",
            "🕊️ ANCIENT WEDDING SPIRIT blesses the union!"
        ]
        event = random.choice(legendary)
        
        await self.client.send_message(chat_id, f"🌟 LEGENDARY EVENT! {event}")
        await asyncio.sleep(3)
        await self._update_stats(user_id, 100, 250, "Legendary Guest")
        await self.client.send_message(chat_id, f"✨ YOU WITNESSED LEGEND! +100 Rep, +250 Coins!")

    # ==================== IMPOSSIBLE EVENTS ====================
    async def run_impossible_event(self, chat_id: int, user_id: int, wedding_state: dict):
        if wedding_state.get('chaos', 0) < 90:
            return
        
        impossible = [
            "🌀 TIME TRAVELER GUEST appears from the future!",
            "🌈 DRAGON FIREWORKS light up the entire sky!",
            "⚡ THE WEDDING TURNS GOLDEN - everything sparkles!",
            "🎭 REALITY BREAKS - confetti never stops falling!",
            "💫 STAR ALIGNMENT - all guests gain permanent blessings!"
        ]
        event = random.choice(impossible)
        
        await self.client.send_message(chat_id, f"💥 IMPOSSIBLE EVENT! {event}")
        await asyncio.sleep(3)
        await self._update_stats(user_id, 200, 500, "Mythical Being")
        await self.client.send_message(chat_id, f"🏆 UNBELIEVABLE! +200 Rep, +500 Coins!")

    # ==================== DJ SYSTEM ====================
    async def run_dj_system(self, chat_id: int, user_id: int):
        songs = ["Despacito", "Shape of You", "Blinding Lights", "Dance Monkey", "Uptown Funk"]
        song = random.choice(songs)
        
        await self.client.send_message(chat_id, f"🎧 DJ SYSTEM! Song request: {song}!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 12, 25, "DJ Master")
        await self.client.send_message(chat_id, f"🎵 Dance floor energy increased! +12 Rep, +25 Coins!")

    # ==================== FLASH MOB ====================
    async def run_flash_mob(self, chat_id: int, user_id: int):
        styles = ["Bollywood", "Bhangra", "Disco", "Retro", "Hip Hop", "Salsa"]
        style = random.choice(styles)
        
        await self.client.send_message(chat_id, f"🕺 FLASH MOB! {style} dance outbreak!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 18, 40, "Dance Leader")
        await self.client.send_message(chat_id, f"💃 Everyone joins the dance! +18 Rep, +40 Coins!")

    # ==================== MATCHMAKER ====================
    async def run_matchmaker(self, chat_id: int, user_id: int):
        compatibility = random.randint(60, 100)
        
        await self.client.send_message(chat_id, f"💘 MATCHMAKER! Compatibility score: {compatibility}%")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 15, 35, "Love Guru")
        await self.client.send_message(chat_id, f"💕 Perfect match! +15 Rep, +35 Coins!")

    # ==================== TALENT SHOW ====================
    async def run_talent_show(self, chat_id: int, user_id: int):
        talents = ["Singing", "Dancing", "Comedy", "Magic", "Poetry", "Instrumental"]
        talent = random.choice(talents)
        
        await self.client.send_message(chat_id, f"🎤 TALENT SHOW! {talent} performance!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 25, 60, "Star Performer")
        await self.client.send_message(chat_id, f"🌟 Standing ovation! +25 Rep, +60 Coins!")

    # ==================== FOOD FESTIVAL ====================
    async def run_food_festival(self, chat_id: int, user_id: int):
        dishes = ["Biryani", "Butter Chicken", "Paneer Tikka", "Gulab Jamun", "Pizza", "Sushi"]
        dish = random.choice(dishes)
        
        await self.client.send_message(chat_id, f"🍽️ FOOD FESTIVAL! {dish} competition!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 20, 55, "Food King")
        await self.client.send_message(chat_id, f"👑 Delicious! +20 Rep, +55 Coins!")

    # ==================== TREASURE HUNT ====================
    async def run_treasure_hunt(self, chat_id: int, user_id: int):
        treasures = ["Ancient Relic", "Golden Key", "Mystery Box", "Diamond Ring", "Treasure Map"]
        treasure = random.choice(treasures)
        
        await self.client.send_message(chat_id, f"🗺️ TREASURE HUNT! Found {treasure}!")
        await asyncio.sleep(2)
        await self._update_stats(user_id, 35, 80, "Treasure Hunter")
        await self.client.send_message(chat_id, f"💎 Amazing find! +35 Rep, +80 Coins!")

    # ==================== SPY MISSION ====================
    async def run_spy_mission(self, chat_id: int, user_id: int):
        await self.client.send_message(chat_id, f"🕵️ SPY MISSION! Complete your secret objectives!")
        await asyncio.sleep(2)
        success = random.choice([True, False])
        if success:
            await self._update_stats(user_id, 30, 60, "Spy Master")
            await self.client.send_message(chat_id, f"✅ Mission accomplished! +30 Rep, +60 Coins!")
        else:
            await self._update_stats(user_id, 15, 30, "Detective")
            await self.client.send_message(chat_id, f"🔍 Spy caught! +15 Rep, +30 Coins!")

    # ==================== RANDOM EVENT TRIGGER ====================
    async def trigger_random_event(self, chat_id: int, user_id: int):
        events = [
            self.run_decoration_festival, self.run_firework_festival, self.run_kids_chaos,
            self.run_puzzle_master, self.run_costume_party, self.run_wedding_olympics,
            self.run_midnight_mysteries, self.run_legendary_event, self.run_dj_system,
            self.run_flash_mob, self.run_matchmaker, self.run_talent_show,
            self.run_food_festival, self.run_treasure_hunt, self.run_spy_mission
        ]
        
        wedding_state = await db_manager.get_wedding_state(chat_id)
        await self.run_impossible_event(chat_id, user_id, wedding_state or {})
        
        event = random.choice(events)
        await event(chat_id, user_id)

event_engine = None

async def execute_event_game(client: Client, chat_id: int, user_id: int, event_type: str):
    global event_engine
    if event_engine is None:
        event_engine = EventGameEngine(client)

    event_map = {
        "decoration": event_engine.run_decoration_festival,
        "firework": event_engine.run_firework_festival,
        "kids": event_engine.run_kids_chaos,
        "puzzle": event_engine.run_puzzle_master,
        "costume": event_engine.run_costume_party,
        "olympics": event_engine.run_wedding_olympics,
        "midnight": event_engine.run_midnight_mysteries,
        "legendary": event_engine.run_legendary_event,
        "dj": event_engine.run_dj_system,
        "flashmob": event_engine.run_flash_mob,
        "matchmaker": event_engine.run_matchmaker,
        "talent": event_engine.run_talent_show,
        "food": event_engine.run_food_festival,
        "treasure": event_engine.run_treasure_hunt,
        "spy": event_engine.run_spy_mission,
    }

    handler = event_map.get(event_type)
    if handler:
        await handler(chat_id, user_id)
    else:
        await event_engine.trigger_random_event(chat_id, user_id)

async def handle_explore_command(client: Client, chat_id: int, user_id: int, area: str):
    # Exploration is handled directly in the explore_handler in handlers.py
    # This function is kept for compatibility but delegates to trigger_random_event
    global event_engine
    if event_engine is None:
        event_engine = EventGameEngine(client)
    await event_engine.trigger_random_event(chat_id, user_id)
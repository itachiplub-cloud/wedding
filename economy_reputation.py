import asyncio
import json
import os
from typing import Dict, Any, Optional

# --- Configuration Constants ---

DATA_DIR = "data"
REPUTATION_FILE = os.path.join(DATA_DIR, "reputation.json")
COINS_FILE = os.path.join(DATA_DIR, "coins.json")

# Currency Definitions (Keys used in JSON)
CURRENCY_KEYS = [
    "wedding_coins",
    "golden_roses",
    "gift_tokens",
    "lucky_tickets",
    "vip_passes",
    "mystery_keys",
    "treasure_maps"
]

# Reputation Ranks and Thresholds (Points required to reach the rank)
REPUTATION_RANKS = {
    0: "Guest",
    100: "VIP Guest",
    500: "Family Member",
    1500: "Close Friend",
    3000: "Wedding Celebrity",
    6000: "Wedding Hero",
    10000: "Wedding Legend",
    20000: "Royal Family",
    40000: "Mythical Guest"
}

# --- Utility Functions for Persistence (Simulating Thread Safety) ---

async def _load_data(file_path: str, default_data: Dict[str, Any]) -> Dict[str, Any]:
    """Loads data from a JSON file asynchronously."""
    if not os.path.exists(file_path):
        print(f"Warning: {os.path.basename(file_path)} not found. Using default data.")
        return default_data

    def sync_load():
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            print(f"Error decoding {os.path.basename(file_path)}. Using default data.")
            return default_data

    # Use asyncio.to_thread for blocking file I/O operations
    return await asyncio.to_thread(sync_load)

async def _save_data(file_path: str, data: Dict[str, Any]):
    """Saves data to a JSON file asynchronously."""
    def sync_save():
        # Ensure directory exists
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)

    await asyncio.to_thread(sync_save)


# --- Core System Class ---

class EconomyReputationManager:
    """
    Manages all reputation points and economic transactions for the WeddingVerse.
    Handles persistence using local JSON files.
    """

    def __init__(self):
        # Initialize data structures (assuming user IDs are strings)
        self._reputation_data: Dict[str, int] = {}
        self._coins_data: Dict[str, Dict[str, int]] = {}
        self.lock = asyncio.Lock()

    async def initialize(self):
        """Initializes the data store by loading all necessary JSON files."""
        print("Initializing Economy and Reputation Manager...")
        await self._load_reputation_data()
        await self._load_coins_data()
        print("Initialization complete.")

    async def _load_reputation_data(self):
        """Loads reputation points for all users."""
        default_rep: Dict[str, int] = {}
        self._reputation_data = await _load_data(REPUTATION_FILE, default_rep)

    async def _load_coins_data(self):
        """Loads coin balances for all users."""
        # Default structure ensures every user starts with zero balance for all currencies
        default_coin: Dict[str, int] = {key: 0 for key in CURRENCY_KEYS}
        default_all_users: Dict[str, Dict[str, int]] = {}

        # For simplicity, we assume a list of known users or load from the file structure.
        # If coins.json is empty/missing, we start fresh.
        self._coins_data = await _load_data(COINS_FILE, default_all_users)


    async def save_reputation(self):
        """Saves the current reputation state to JSON."""
        await _save_data(REPUTATION_FILE, self._reputation_data)

    async def save_coins(self):
        """Saves the current coin/economy state to JSON."""
        await _save_data(COINS_FILE, self._coins_data)


    # --- Reputation Methods ---

    def get_reputation(self, user_id: str) -> int:
        """Retrieves a user's current reputation score."""
        return self._reputation_data.get(user_id, 0)

    async def add_reputation(self, user_id: str, points: int):
        """Increases a user's reputation by the given amount and saves state."""
        if points <= 0:
            return

        async with self.lock:
            current_rep = self.get_reputation(user_id)
            new_rep = current_rep + points
            self._reputation_data[user_id] = new_rep
            await self.save_reputation()
            return True

    async def subtract_reputation(self, user_id: str, points: int) -> bool:
        """Decreases a user's reputation (e.g., for breaking rules). Returns success status."""
        if points <= 0:
            return False

        async with self.lock:
            current_rep = self.get_reputation(user_id)
            new_rep = max(0, current_rep - points) # Reputation cannot go below zero
            self._reputation_data[user_id] = new_rep
            await self.save_reputation()
            return True

    def get_rank(self, user_id: str) -> str:
        """Determines the current rank based on in-memory reputation score."""
        score = self.get_reputation(user_id)
        return self.get_rank_from_score(score)

    def get_rank_from_score(self, score: int) -> str:
        """Determines the rank for a given reputation score integer."""
        # Sort thresholds ascending and return the highest rank the score qualifies for
        sorted_ranks = sorted(REPUTATION_RANKS.items(), key=lambda item: item[0])
        result = "Guest"
        for threshold, rank in sorted_ranks:
            if score >= threshold:
                result = rank
        return result


    # --- Economy Methods ---

    def get_balance(self, user_id: str) -> Dict[str, int]:
        """Retrieves the full coin balance for a user."""
        return self._coins_data.get(user_id, {key: 0 for key in CURRENCY_KEYS})

    async def add_currency(self, user_id: str, currency: str, amount: int) -> bool:
        """Adds currency to the user's balance and saves state."""
        if amount <= 0 or currency not in CURRENCY_KEYS:
            return False

        async with self.lock:
            # Ensure user exists in coin data structure
            if user_id not in self._coins_data:
                self._coins_data[user_id] = {key: 0 for key in CURRENCY_KEYS}

            current_balance = self._coins_data[user_id].get(currency, 0)
            new_balance = current_balance + amount
            self._coins_data[user_id][currency] = new_balance
            await self.save_coins()
            return True

    async def spend_currency(self, user_id: str, currency: str, amount: int) -> bool:
        """Spends currency from the user's balance. Returns success status."""
        if amount <= 0 or currency not in CURRENCY_KEYS:
            return False

        async with self.lock:
            # Ensure user exists and has enough funds
            if user_id not in self._coins_data:
                self._coins_data[user_id] = {key: 0 for key in CURRENCY_KEYS}

            current_balance = self._coins_data[user_id].get(currency, 0)
            if current_balance >= amount:
                new_balance = current_balance - amount
                self._coins_data[user_id][currency] = new_balance
                await self.save_coins()
                return True
            else:
                # Insufficient funds
                return False

    async def display_balances(self, user_id: str) -> Dict[str, Any]:
        """Compiles all relevant economic and reputation data for display."""
        rep = self.get_reputation(user_id)
        rank = self.get_rank(user_id)
        coins = self.get_balance(user_id)

        return {
            "reputation": rep,
            "rank": rank,
            "currencies": coins
        }


# --- Example Usage (For testing/demonstration purposes within the module) ---
async def run_test():
    """A simple async function to test the manager functionality."""
    manager = EconomyReputationManager()
    await manager.initialize()

    TEST_USER = "123456789" # Example User ID

    print("\n--- Testing Reputation ---")
    # Initial state check
    initial_rep = manager.get_reputation(TEST_USER)
    print(f"Initial Rep for {TEST_USER}: {initial_rep}")

    # Gain points (e.g., from an event win)
    await manager.add_reputation(TEST_USER, 100)
    print(f"Rep after +100: {manager.get_reputation(TEST_USER)}")

    # Check rank change
    rank = manager.get_rank(TEST_USER)
    print(f"Current Rank: {rank}")

    # Simulate spending/gaining coins
    await manager.add_currency(TEST_USER, "wedding_coins", 500)
    print("\n--- Testing Economy ---")
    print("Initial Balances:", manager.get_balance(TEST_USER))

    # Successful spend (e.g., buying a gift)
    success = await manager.spend_currency(TEST_USER, "wedding_coins", 150)
    print(f"Attempted to spend 150 coins: {success}")
    print("New Balances:", manager.get_balance(TEST_USER))

    # Failed spend (insufficient funds)
    failure = await manager.spend_currency(TEST_USER, "wedding_coins", 9999)
    print(f"Attempted to spend 9999 coins: {failure}")
    print("Final Balances:", manager.get_balance(TEST_USER))

# Create singleton instance for import
economy_manager = EconomyReputationManager()

if __name__ == "__main__":
    # Clean up old data for fresh testing run (optional)
    if os.path.exists(DATA_DIR):
        import shutil
        shutil.rmtree(DATA_DIR)
    os.makedirs(DATA_DIR, exist_ok=True)

    asyncio.run(run_test())
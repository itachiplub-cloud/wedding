class WeddingPhase:
    """
    Defines the structured phases of a typical wedding, guiding the narrative flow 
    of the WeddingVerse experience.
    """
    PHASES = {
        1: {
            "name": "Invitation Ceremony",
            "description": "The formal announcement and initial gathering. Setting the tone for the celebration.",
            "key_activities": ["Sending invitations", "Initial greetings", "Setting expectations"],
            "required_preps": ["Guest list finalized", "Venue booked"]
        },
        2: {
            "name": "RSVP Registration",
            "description": "Guests confirm attendance and details are collected. The community starts forming.",
            "key_activities": ["Attendance tracking", "Dietary restrictions noted", "Group assignments"],
            "required_preps": ["Guest database updated"]
        },
        3: {
            "name": "Haldi Function",
            "description": "The ceremonial application of turmeric paste, symbolizing purification and blessings.",
            "key_activities": ["Blessing rituals", "Fun photo opportunities", "Family bonding"],
            "required_preps": ["Turmeric supplies ready"]
        },
        4: {
            "name": "Mehendi Function",
            "description": "The intricate art of henna application. A relaxed, artistic gathering.",
            "key_activities": ["Henna artistry contests", "Music and socializing", "Relaxed atmosphere"],
            "required_preps": ["Mehndi artists available", "Seating arranged"]
        },
        5: {
            "name": "Sangeet Night",
            "description": "The musical celebration. Dance, songs, and performances take center stage.",
            "key_activities": ["Dance performances", "Singing contests", "Music requests"],
            "required_preps": ["DJ setup", "Stage lighting"]
        },
        6: {
            "name": "Baraat Journey",
            "description": "The groom's grand procession to the wedding venue. High energy and fanfare.",
            "key_activities": ["Procession planning", "Music hype", "Crowd interaction"],
            "required_preps": ["Decorated route", "Sound system"]
        },
        7: {
            "name": "Bride Side Gatekeeping",
            "description": "The playful and dramatic moment of the bride's side welcoming the groom. High drama potential.",
            "key_activities": ["Challenges for the groom", "Teasing rituals", "Family banter"],
            "required_preps": ["Gate decorations", "Challenge props"]
        },
        8: {
            "name": "Joota Chupai",
            "description": "The playful theft and retrieval of the wedding shoes. A moment of comedy and negotiation.",
            "key_activities": ["Negotiation mini-game", "Bribes and promises", "Comedy"],
            "required_preps": ["Hidden 'shoes'", "Prize basket"]
        },
        9: {
            "name": "Seven Vows",
            "description": "The solemn commitment ceremony. The core emotional moment.",
            "key_activities": ["Vow exchange", "Blessings from elders", "Emotional storytelling"],
            "required_preps": ["Mandap setup", "Witnesses gathered"]
        },
        10: {
            "name": "Wedding Feast",
            "description": "The grand meal and celebration following the vows. Focus on food, socializing, and abundance.",
            "key_activities": ["Food festival mini-games", "Buffet exploration", "Socializing"],
            "required_preps": ["Catering setup", "Seating arrangements"]
        },
        11: {
            "name": "Photography Sessions",
            "description": "Capturing the memories. Fun, posed, and dramatic photo opportunities.",
            "key_activities": ["Posing challenges", "Prop usage", "Photo scavenger hunts"],
            "required_preps": ["Photographer presence (simulated)", "Props available"]
        },
        12: {
            "name": "Bouquet Toss",
            "description": "The classic game of predicting who will be next. High energy and anticipation.",
            "key_activities": ["Toss mechanics", "Guessing games", "High excitement"],
            "required_preps": ["Bouquets/props for toss"]
        },
        13: {
            "name": "Reception",
            "description": "The formal, grand reception. Dancing, speeches, and celebration.",
            "key_activities": ["First dance", "Speeches", "Dancing marathon"],
            "required_preps": ["Dance floor ready", "Microphones"]
        },
        14: {
            "name": "After Party",
            "description": "The late-night, secret gathering. High chaos and informal fun.",
            "key_activities": ["Midnight mysteries", "Secret talks", "Late-night snacks"],
            "required_preps": ["Dim lighting", "Hidden areas unlocked"]
        },
        15: {
            "name": "Award Ceremony",
            "description": "Recognizing the best moments, funniest guests, and biggest contributors.",
            "key_activities": ["Title announcements", "Achievement reveals", "Final rewards"],
            "required_preps": ["Trophy/Badge system ready", "Leaderboard compiled"]
        }
    }

    @staticmethod
    def get_phase_details(phase_number: int) -> dict | None:
        """Retrieves details for a specific wedding phase."""
        return WeddingPhase.PHASES.get(phase_number)

    @staticmethod
    def get_next_phase(current_phase_number: int) -> tuple[int, str] | None:
        """Determines the next sequential phase number and name."""
        if current_phase_number < 15:
            next_phase = current_phase_number + 1
            return next_phase, WeddingPhase.PHASES[next_phase]["name"]
        else:
            return None, "The wedding journey concludes!"

    @staticmethod
    def get_all_phases() -> list[str]:
        """Returns a list of all phase names in order."""
        return [data["name"] for data in WeddingPhase.PHASES.values()]

# Example usage check (for internal reference, not part of the output):
# print(WeddingPhase.get_phase_details(5)) 
# print(WeddingPhase.get_next_phase(14))
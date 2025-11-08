"""
agents.py

Defines Dealer, Player, HumanPlayer, and AIAgent.
AIAgent supports personalities and uses llm_utils.ask_llm_decision for structured JSON responses.
"""

from __future__ import annotations
import random
import time
from typing import List, Dict, Any, Optional
import os

from llm_utils import ask_llm_decision

# Dealer encapsulates the draw function so players cannot call it directly.
class Dealer:
    def __init__(self, name: str = "Dealer"):
        self.name = name

    def _draw_card(self) -> int:
        # Returns a random number between 2 and 11 inclusive.
        return random.randint(2, 11)

    def request_card(self, player: "Player") -> int:
        card = self._draw_card()
        player.cards.append(card)
        print(f"[Dealer] Drew a card for {player.name}: {card}")
        return card

class Player:
    def __init__(self, name: str):
        self.name = name
        self.cards: List[int] = []
        self.max_cards = 3

    def total(self) -> int:
        return sum(self.cards)

    def is_bust(self) -> bool:
        return self.total() > 21

    def can_draw(self) -> bool:
        return len(self.cards) < self.max_cards and not self.is_bust()

    def show_hand(self) -> str:
        if not self.cards:
            return "(no cards)"
        return ", ".join(str(c) for c in self.cards) + f"  (Total: {self.total()})"

class HumanPlayer(Player):
    def take_turn(self, dealer: Dealer):
        print(f"\n*** {self.name}'s turn ***")
        while self.can_draw():
            print(f"Your hand: {self.show_hand()}")
            print("Speak naturally to request a card (e.g., 'deal me the next card', 'hit', 'stand').")
            user_input = input("> ").strip().lower()
            if user_input == "":
                print("Please type a command (e.g., 'deal me a card' or 'stand').")
                continue
            if any(word in user_input for word in ("stand", "stop", "no", "hold")):
                print("You chose to stand.")
                break
            if any(word in user_input for word in ("deal", "hit", "card", "next")):
                print("You ask the dealer for a card...")
                dealer.request_card(self)
                if self.is_bust():
                    print(f"You busted with total {self.total()}!")
                    break
                if not self.can_draw():
                    print("Reached maximum allowed cards.")
                    break
                continue
            print("Couldn't understand. Say 'deal', 'hit', or 'stand' (or similar phrases).")

class AIAgent(Player):
    """
    AIAgent supports personalities:
      - 'cautious'  : lower propensity to draw
      - 'balanced'  : default heuristic
      - 'aggressive' : higher propensity to draw
      - 'gambler'   : risky (may draw even close to 21)
    If use_llm=True and OPENAI_API_KEY is set, the agent will call the LLM and expect a JSON response:
      { "draw": true|false, "reason": "text", "confidence": 0.0-1.0 }
    ask_llm_decision returns a Dict with these keys or falls back to heuristic.
    """

    def __init__(self, name: str, personality: str = "balanced", use_llm: bool = False):
        super().__init__(name)
        self.personality = personality
        # Only use LLM if explicitly requested and environment configured
        self.use_llm = use_llm and ("OPENAI_API_KEY" in os.environ)

    def heuristic_decision(self) -> Dict[str, Any]:
        t = self.total()
        draw = False
        reason = ""
        # Base thresholds per personality
        if self.personality == "cautious":
            threshold = 14
        elif self.personality == "aggressive":
            threshold = 18
        elif self.personality == "gambler":
            # gambler may draw with some chance even at high totals
            threshold = 20
        else:  # balanced
            threshold = 16

        if not self.can_draw():
            draw = False
            reason = "Cannot draw (max cards or bust)"
        else:
            if self.personality == "gambler":
                # gambler: some chance to draw even with high totals
                if t < 15:
                    draw = True
                    reason = "Gambler: low total, draw"
                elif t < threshold:
                    draw = True
                    reason = "Gambler: still under threshold"
                else:
                    draw = random.random() < 0.3
                    reason = "Gambler: risky draw" if draw else "Gambler: stands"
            else:
                if t < threshold:
                    draw = True
                    reason = f"{self.personality}: below threshold {threshold}"
                elif t < 21 and self.personality == "aggressive":
                    # aggressive might take a chance near the limit
                    draw = random.random() < 0.35
                    reason = "Aggressive: taking a risk" if draw else "Aggressive: stands"
                else:
                    draw = False
                    reason = f"{self.personality}: stands at current total"

        confidence = 0.5 + 0.5 * (1 - min(max(abs(17 - t) / 10, 0.0), 1.0))  # heuristic confidence
        return {"draw": draw, "reason": reason, "confidence": round(confidence, 2)}

    def take_turn(self, dealer: Dealer):
        print(f"\n--- {self.name} (personality={self.personality})'s turn ---")
        while self.can_draw():
            time.sleep(0.6)
            decision: Optional[dict] = None
            if self.use_llm:
                # ask_llm_decision returns structured JSON dict or raises/returns fallback dict
                decision = ask_llm_decision(self.name, self.cards, self.max_cards, self.personality)
            else:
                decision = self.heuristic_decision()

            draw = bool(decision.get("draw", False))
            reason = decision.get("reason", "")
            confidence = decision.get("confidence", 0.0)
            print(f"{self.name} decision -> draw={draw} (confidence={confidence}) reason: {reason}")

            if draw:
                print(f"{self.name}: 'Dealer, please draw a card for me.'")
                dealer.request_card(self)
                if self.is_bust():
                    print(f"{self.name} busted with total {self.total()}!")
                    break
                if not self.can_draw():
                    print(f"{self.name} has reached maximum allowed cards.")
                    break
            else:
                print(f"{self.name} decides to stand with total {self.total()}.")
                break
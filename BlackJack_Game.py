#!/usr/bin/env python3
"""
Blackjack CLI with AI agents and one AI dealer.

This version:
- Uses structured JSON outputs from LLMs (via LangChain) for agent decisions (optional).
- Supports multiple agent personalities (cautious, balanced, aggressive, gambler).
- Allows the human player to enter their name (interactive prompt or --name CLI option).
- Provides heuristic fallbacks when LLM is unavailable.
- Players cannot draw cards themselves; they must request the Dealer.
- Includes a minimal CLI to play and see results.
"""

from __future__ import annotations
import random
import sys
import time
from typing import List
import argparse
import os

from agents import HumanPlayer, AIAgent, Dealer

def play_round(num_ai_agents: int = 3, use_llm_for_ai: bool = False, human_name: str | None = None):
    dealer = Dealer()

    # Prompt for human name if not provided via CLI
    if not human_name:
        try:
            entered = input("Enter your name (or press Enter to play as 'You'): ").strip()
            human_name = entered if entered else "You"
        except (EOFError, KeyboardInterrupt):
            # Non-interactive environments: default to "You"
            human_name = "You"

    human = HumanPlayer(human_name)
    # Example personalities to diversify play
    personalities = ["balanced", "cautious", "aggressive", "gambler"]
    agents = [
        AIAgent(f"AI_Player_{i+1}", personality=personalities[i % len(personalities)], use_llm=use_llm_for_ai)
        for i in range(num_ai_agents)
    ]
    players: List = [human] + agents

    print(f"\nWelcome to Blackjack, {human.name}! (simplified). Each player may draw up to 3 cards.")
    print("Dealer draws cards (2-11) on request.")
    print(f"Players this game: {', '.join(p.name for p in players)}")
    print("Let's deal initial round: everyone gets one card to start.\n")

    # Initial deal: one card each (via dealer)
    for p in players:
        dealer.request_card(p)

    # Each player takes a turn
    for p in players:
        p.take_turn(dealer)

    # Determine winner(s)
    print("\n=== Round complete. Results: ===")
    for p in players:
        status = "BUST" if p.is_bust() else f"Total {p.total()}"
        print(f"- {p.name}: {p.show_hand()} -> {status}")

    # Compute highest total <=21
    best_score = -1
    winners: List = []
    for p in players:
        if not p.is_bust():
            t = p.total()
            if t > best_score:
                best_score = t
                winners = [p]
            elif t == best_score:
                winners.append(p)

    if best_score == -1:
        print("All players busted. No winners this round.")
    elif len(winners) == 1:
        print(f"\nWinner: {winners[0].name} with {best_score} points! Congratulations.")
    else:
        print("\nIt's a tie between: " + ", ".join(w.name for w in winners) + f" with {best_score} points each.")

def parse_args():
    parser = argparse.ArgumentParser(description="Simplified Blackjack with AI agents and an AI dealer.")
    parser.add_argument("--ai", type=int, default=3, help="Number of AI agent players (default: 3)")
    parser.add_argument("--use-llm", action="store_true", help="If set and OPENAI_API_KEY is present, AI agents will use LangChain/OpenAI to output structured JSON for decisions")
    parser.add_argument("--name", type=str, default=None, help="(Optional) Your player name. If omitted you'll be prompted.")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    if sys.version_info < (3, 12):
        print("Warning: This script targets Python 3.12+. It may run on older versions but 3.12+ is recommended.")

    use_llm_flag = args.use_llm and ("OPENAI_API_KEY" in os.environ)
    if args.use_llm and not use_llm_flag:
        print("LLM mode requested but OPENAI_API_KEY is not configured. Falling back to heuristics.")

    play_round(num_ai_agents=args.ai, use_llm_for_ai=use_llm_flag, human_name=args.name)
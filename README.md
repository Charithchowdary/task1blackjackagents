# Blackjack CLI (LangChain-powered AI agents + AI dealer)

This repository implements a simplified Blackjack command-line interface with:

- One Dealer who exclusively draws cards (players must request draws).
- Multiple AI agents plus a human player.
- AI agents that can use LangChain/OpenAI to produce structured JSON decisions.
- Advanced agent personalities (cautious, balanced, aggressive, gambler).
- Unit tests (pytest) that mock LLM responses so tests run offline.

---

## Features

- Dealer-only card draws: players cannot call the draw function directly; they must ask the dealer.
- Each player may draw up to 3 cards.
- AI agents can use LangChain (ChatOpenAI) to return strict JSON decisions:
  {
  "draw": true|false,
  "reason": "short rationale",
  "confidence": 0.0-1.0
  }
- Personality-driven heuristics when the LLM is not available: `cautious`, `balanced`, `aggressive`, `gambler`.
- Human player can enter their name via the interactive prompt or the `--name` CLI option.

---

## Requirements

- Python 3.12+ recommended (should run on 3.8+)
- Optional (for LLM decisions): LangChain and OpenAI credentials
- For tests: pytest

Install optional dependencies:

pip install -r requirements.txt

(If you only want to run heuristics, you do not need to install LangChain or set an API key.)

---

## Running the game

1. (Optional) Create and activate a virtual environment:

   python -m venv venv
   source venv/bin/activate   # macOS / Linux
   venv\Scripts\activate      # Windows

2. Install dependencies (optional LLM support):

   pip install -r requirements.txt

3. Run the game (heuristic AI, default 3 AIs):

   python BlackJack_Game.py

4. Provide your name

- Interactive prompt (recommended): When you run `python BlackJack_Game.py` without `--name`, the CLI will prompt:

  Enter your name (or press Enter to play as 'You'):

  Type your name and press Enter. If you press Enter with no input, the game will use the default name "You".

- CLI flag: Use the `--name` option to supply your player name non-interactively:

  python main.py --name "Alice"

Use the CLI flag when scripting, running in CI, or when you prefer not to be prompted.

5. Run with LangChain/OpenAI decisions (requires OPENAI_API_KEY):

   export OPENAI_API_KEY="sk-..."
   python main.py --use-llm

6. Adjust number of AI agents:

   python BlackJack_Game.py --ai 4

---

## Structured LLM JSON

When LangChain/OpenAI is enabled the LLM is prompted to return ONLY a single JSON object with the keys:
- `draw` (boolean)
- `reason` (string)
- `confidence` (float between 0 and 1)

If the model fails to return valid JSON the code falls back to a deterministic heuristic.

---

## Testing

Unit tests use pytest and mock the LLM call (`llm_utils.ask_llm_decision`) so they are offline-friendly. Run tests with:

pytest -q

---

## Development notes

- The Dealer is the single authority performing card draws (see `agents.Dealer`). Tests ensure this behavior.
- Agent personalities live in `agents.AIAgent` and can be extended.
- LLM integration lives in `llm_utils.ask_llm_decision` and enforces strict JSON parsing.

---

## Contributing

PRs and issues welcome. If you'd like additional features (betting, more complex cards, persistent game state, CI) open an issue and I can draft a design and tests.




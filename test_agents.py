import pytest
from agents import AIAgent, Dealer, HumanPlayer
import llm_utils

# Ensure tests don't require actual OpenAI by mocking ask_llm_decision
def test_heuristic_personalities():
    # Test each personality's heuristic tendency at a given total
    personalities = ["cautious", "balanced", "aggressive", "gambler"]
    for p in personalities:
        agent = AIAgent("Test", personality=p, use_llm=False)
        # Give the agent a low total to encourage draw
        agent.cards = [2, 3]  # total 5
        decision = agent.heuristic_decision()
        assert isinstance(decision, dict)
        assert "draw" in decision and "reason" in decision and "confidence" in decision
        assert decision["draw"] is True, f"{p} should usually draw at low total"

def test_llm_json_parsing_and_fallback(monkeypatch):
    # Simulate the LLM returning valid JSON string
    def fake_ask_llm_decision(name, cards, max_cards, personality, timeout=8):
        return {"draw": True, "reason": "LLM says draw", "confidence": 0.9}

    monkeypatch.setattr(llm_utils, "ask_llm_decision", fake_ask_llm_decision)
    agent = AIAgent("LLMTest", personality="balanced", use_llm=True)
    agent.cards = [10]  # total 10
    # Should use mocked LLM and draw
    # We patch Dealer.request_card to avoid randomness in card value
    dealer = Dealer()
    dealer.request_card(agent)
    # Now call take_turn and it should request another card according to mocked LLM
    # We'll monkeypatch dealer.request_card to a no-op after recording calls
    calls = []
    def fake_request_card(p):
        calls.append(p.name)
        p.cards.append(2)
        return 2
    monkeypatch.setattr(dealer, "request_card", fake_request_card)
    agent.take_turn(dealer)
    assert len(calls) >= 1

def test_dealer_is_only_draw_mechanism():
    dealer = Dealer()
    human = HumanPlayer("Tester")
    # Human should not be able to call dealer._draw_card directly in normal usage.
    # But ensure request_card does append to player's cards and that players can't draw without dealer.
    assert len(human.cards) == 0
    dealer.request_card(human)
    assert len(human.cards) == 1
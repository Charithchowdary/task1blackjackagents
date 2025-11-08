"""
llm_utils.py

Provides ask_llm_decision which asks an LLM (via LangChain ChatOpenAI if available)
to return STRICT JSON that indicates whether the agent should draw.

Expected JSON:
{
  "draw": true|false,
  "reason": "short rationale",
  "confidence": 0.0-1.0
}

If LangChain/OpenAI is not available, returns a deterministic heuristic dict.
"""

from __future__ import annotations
import json
import os
from typing import Dict, Any, List

# Try to import LangChain classes
try:
    from langchain.chat_models import ChatOpenAI
    from langchain.schema import HumanMessage, SystemMessage
    _langchain_available = True
except Exception:
    ChatOpenAI = None  # type: ignore
    HumanMessage = None  # type: ignore
    SystemMessage = None  # type: ignore
    _langchain_available = False

def _fallback_decision(name: str, cards: List[int], max_cards: int, personality: str) -> Dict[str, Any]:
    total = sum(cards)
    # Simple fallback: draw if total < 16 and can take more
    can_take_more = len(cards) < max_cards and total <= 21
    draw = can_take_more and total < 16
    reason = f"fallback heuristic: total {total}"
    confidence = 0.6
    return {"draw": draw, "reason": reason, "confidence": confidence}

def ask_llm_decision(name: str, cards: List[int], max_cards: int, personality: str, timeout: int = 8) -> Dict[str, Any]:
    """
    Request a JSON decision from the LLM. If the LLM is not available or fails to
    return valid JSON, return a fallback heuristic dict.

    Strict JSON required in the response. The system prompt instructs the model to
    reply only with a single JSON object with the keys: draw (bool), reason (string), confidence (0-1 float).
    """
    # Quick guard: if LangChain/OpenAI not configured, return fallback.
    if not _langchain_available or ("OPENAI_API_KEY" not in os.environ):
        return _fallback_decision(name, cards, max_cards, personality)

    llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.0)
    system = (
        "You are a compact Blackjack decision engine. "
        "You MUST reply with ONLY a single JSON object, and nothing else. "
        "The JSON MUST contain three keys: "
        '"draw" (boolean), "reason" (string, short), and "confidence" (a number between 0 and 1). '
        "Do not include any additional fields and do not include markdown or commentary."
    )

    prompt = (
        f'Player name: "{name}"\n'
        f'Personality: "{personality}"\n'
        f'Current cards: {cards}\n'
        f'Current total: {sum(cards)}\n'
        f'Cards drawn so far: {len(cards)} / {max_cards}\n'
        'Question: Should the player ask the dealer to draw another card? '
        'Answer by returning the JSON object as described.'
    )

    try:
        messages = [SystemMessage(content=system), HumanMessage(content=prompt)]
        resp = llm(messages, timeout=timeout)
        raw = resp.content.strip()
        # Parse JSON strictly
        decision = json.loads(raw)
        # Validate keys and types
        if not isinstance(decision, dict):
            raise ValueError("LLM returned non-object JSON")
        if "draw" not in decision or "reason" not in decision or "confidence" not in decision:
            raise ValueError("Missing keys in LLM JSON")
        # Enforce types
        draw = bool(decision["draw"])
        reason = str(decision["reason"])
        confidence = float(decision["confidence"])
        # Sanitize confidence
        if confidence < 0:
            confidence = 0.0
        if confidence > 1:
            confidence = 1.0
        return {"draw": draw, "reason": reason, "confidence": round(confidence, 3)}
    except Exception as e:
        # Any error => fallback
        print(f"[LLM] Structured JSON decision failed ({e}); using fallback heuristic.")
        return _fallback_decision(name, cards, max_cards, personality)
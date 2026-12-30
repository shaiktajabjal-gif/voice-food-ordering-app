# order_processor.py — AI-powered voice command interpreter

import json
import re
import logging
from openai import OpenAI
from menu import get_all_items, find_item

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a smart food ordering assistant for an Indian restaurant.

The restaurant menu includes:
- Starters: Paneer Tikka, Chicken 65, Veg Spring Rolls, Chicken Wings, Mushroom Manchurian
- Main Course: Butter Chicken, Paneer Butter Masala, Dal Makhani, Chicken Biryani, Veg Biryani, Fish Curry, Palak Paneer
- Breads: Butter Naan, Garlic Naan, Tandoori Roti, Paratha
- Rice & Noodles: Steamed Rice, Veg Fried Rice, Chicken Fried Rice, Hakka Noodles, Chicken Noodles
- Beverages: Mango Lassi, Masala Chai, Fresh Lime Soda, Cold Coffee, Mineral Water
- Desserts: Gulab Jamun, Kulfi, Rasgulla, Chocolate Brownie

Extract the user's intent from their voice command and return ONLY valid JSON.

Intents:
- "add"       → add item to cart
- "remove"    → remove item from cart
- "clear"     → clear entire cart
- "show_cart" → show the cart
- "checkout"  → place the order
- "menu"      → show the menu
- "search"    → search for a specific item
- "greeting"  → hello/hi
- "unknown"   → cannot understand

Return JSON in this exact format:
{
  "intent": "add",
  "items": [
    {"name": "Butter Chicken", "quantity": 2},
    {"name": "Garlic Naan",    "quantity": 3}
  ],
  "message": "Adding 2 Butter Chicken and 3 Garlic Naan to your cart!",
  "search_query": ""
}

Rules:
- If quantity is not mentioned, default to 1
- Match item names exactly to the menu (closest match)
- For "search", put the query in "search_query"
- "message" should be a friendly, conversational response
- Always return valid JSON only — no extra text"""


def process_voice_command(text: str, api_key: str) -> dict:
    """
    Send voice text to GPT and get structured intent + items.
    Falls back to rule-based parsing if no API key.
    """
    if not text or not text.strip():
        return {"intent": "unknown", "items": [], "message": "I didn't catch that. Please try again.", "search_query": ""}

    if api_key and api_key != "your_openai_api_key_here":
        return _ai_process(text, api_key)
    else:
        return _rule_based_process(text)


def _ai_process(text: str, api_key: str) -> dict:
    """Use GPT to understand the voice command."""
    try:
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": text},
            ],
            max_tokens=400,
            temperature=0.2,
        )
        raw = resp.choices[0].message.content.strip()

        # Strip markdown code fences if present
        raw = re.sub(r"```json|```", "", raw).strip()
        result = json.loads(raw)

        # Validate items against actual menu
        if result.get("items"):
            validated = []
            for item in result["items"]:
                found = find_item(item.get("name", ""))
                if found:
                    validated.append({
                        "name":     found["name"],
                        "quantity": int(item.get("quantity", 1)),
                        "price":    found["price"],
                        "emoji":    found["emoji"],
                        "id":       found["id"],
                    })
            result["items"] = validated

        return result

    except json.JSONDecodeError:
        log.error("GPT returned invalid JSON, falling back to rule-based.")
        return _rule_based_process(text)
    except Exception as e:
        log.error(f"AI processing error: {e}")
        return _rule_based_process(text)


def _rule_based_process(text: str) -> dict:
    """
    Fallback parser — works without an API key.
    Understands: add, remove, clear, checkout, show cart, menu.
    """
    t = text.lower().strip()

    # Greeting
    if any(w in t for w in ["hello", "hi ", "hey", "namaste"]):
        return {"intent": "greeting", "items": [],
                "message": "Hello! Welcome! What would you like to order today?",
                "search_query": ""}

    # Show cart
    if any(w in t for w in ["show cart", "my cart", "what's in", "cart"]):
        return {"intent": "show_cart", "items": [],
                "message": "Here is your current cart!", "search_query": ""}

    # Clear cart
    if any(w in t for w in ["clear cart", "empty cart", "remove all", "start over"]):
        return {"intent": "clear", "items": [],
                "message": "Cart cleared! Start fresh.", "search_query": ""}

    # Checkout / place order
    if any(w in t for w in ["place order", "checkout", "confirm order", "order now", "pay"]):
        return {"intent": "checkout", "items": [],
                "message": "Placing your order now!", "search_query": ""}

    # Show menu
    if any(w in t for w in ["show menu", "see menu", "what's available", "menu"]):
        return {"intent": "menu", "items": [],
                "message": "Here is our menu!", "search_query": ""}

    # Remove item
    is_remove = any(w in t for w in ["remove", "delete", "cancel", "don't want"])
    # Add item
    is_add = any(w in t for w in ["add", "order", "want", "give me", "i'll have",
                                   "get me", "bring me", "i need", "one", "two", "three"])

    # Try to find items in the text
    all_items = get_all_items()
    found_items = []
    for item in all_items:
        if item["name"].lower() in t:
            qty = _extract_quantity(t, item["name"].lower())
            found_items.append({
                "name":     item["name"],
                "quantity": qty,
                "price":    item["price"],
                "emoji":    item["emoji"],
                "id":       item["id"],
            })

    if found_items:
        intent = "remove" if is_remove else "add"
        names  = ", ".join(f"{i['quantity']}x {i['name']}" for i in found_items)
        action = "Removing" if is_remove else "Adding"
        return {
            "intent":  intent,
            "items":   found_items,
            "message": f"{action} {names} {'from' if is_remove else 'to'} your cart!",
            "search_query": "",
        }

    return {
        "intent":  "unknown",
        "items":   [],
        "message": f"Sorry, I couldn't understand \"{text}\". Try saying: 'Add 2 Butter Chicken' or 'Show menu'.",
        "search_query": "",
    }


def _extract_quantity(text: str, item_name: str) -> int:
    """Try to find a number before the item name in the text."""
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
             "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
    # Numeric
    m = re.search(r"(\d+)\s+" + re.escape(item_name), text)
    if m:
        return int(m.group(1))
    # Word number
    for word, num in words.items():
        if re.search(rf"{word}\s+{re.escape(item_name)}", text):
            return num
    return 1

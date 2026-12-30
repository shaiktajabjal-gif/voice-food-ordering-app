# cart.py — Cart management and order logic

import json
import uuid
from datetime import datetime
from pathlib import Path

ORDERS_FILE = Path("data/orders.json")
ORDERS_FILE.parent.mkdir(exist_ok=True)

DELIVERY_FEE = 40
TAX_RATE     = 0.05   # 5% GST


class Cart:
    def __init__(self):
        self.items: dict = {}   # id → {name, price, qty, emoji}

    def add(self, item: dict, qty: int = 1):
        item_id = item["id"]
        if item_id in self.items:
            self.items[item_id]["qty"] += qty
        else:
            self.items[item_id] = {
                "id":    item_id,
                "name":  item["name"],
                "price": item["price"],
                "emoji": item["emoji"],
                "qty":   qty,
            }

    def remove(self, item: dict, qty: int = 1):
        item_id = item["id"]
        if item_id in self.items:
            self.items[item_id]["qty"] -= qty
            if self.items[item_id]["qty"] <= 0:
                del self.items[item_id]

    def clear(self):
        self.items = {}

    def is_empty(self) -> bool:
        return len(self.items) == 0

    def subtotal(self) -> float:
        return sum(v["price"] * v["qty"] for v in self.items.values())

    def tax(self) -> float:
        return round(self.subtotal() * TAX_RATE, 2)

    def total(self) -> float:
        return round(self.subtotal() + self.tax() + DELIVERY_FEE, 2)

    def item_count(self) -> int:
        return sum(v["qty"] for v in self.items.values())

    def to_list(self) -> list:
        return list(self.items.values())

    def place_order(self, customer: dict) -> dict:
        """Finalise the order and save to disk."""
        order = {
            "order_id":    str(uuid.uuid4())[:8].upper(),
            "customer":    customer,
            "items":       self.to_list(),
            "subtotal":    self.subtotal(),
            "tax":         self.tax(),
            "delivery_fee": DELIVERY_FEE,
            "total":       self.total(),
            "status":      "Confirmed ✅",
            "placed_at":   datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "eta_minutes": 30,
        }
        _save_order(order)
        self.clear()
        return order


def _save_order(order: dict):
    orders = []
    if ORDERS_FILE.exists():
        try:
            orders = json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
        except Exception:
            orders = []
    orders.append(order)
    ORDERS_FILE.write_text(json.dumps(orders, indent=2), encoding="utf-8")


def load_orders() -> list:
    if ORDERS_FILE.exists():
        try:
            return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []

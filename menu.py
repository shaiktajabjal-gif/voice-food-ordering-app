# menu.py — Full restaurant menu data

MENU = {
    "Starters": [
        {"id": "S1", "name": "Paneer Tikka",         "price": 180, "emoji": "🧀", "veg": True,  "desc": "Grilled cottage cheese with spices"},
        {"id": "S2", "name": "Chicken 65",            "price": 220, "emoji": "🍗", "veg": False, "desc": "Spicy deep-fried chicken"},
        {"id": "S3", "name": "Veg Spring Rolls",      "price": 140, "emoji": "🥢", "veg": True,  "desc": "Crispy rolls with mixed vegetables"},
        {"id": "S4", "name": "Chicken Wings",         "price": 260, "emoji": "🍖", "veg": False, "desc": "Crispy spiced chicken wings"},
        {"id": "S5", "name": "Mushroom Manchurian",   "price": 160, "emoji": "🍄", "veg": True,  "desc": "Mushrooms in tangy Manchurian sauce"},
    ],
    "Main Course": [
        {"id": "M1", "name": "Butter Chicken",        "price": 320, "emoji": "🍛", "veg": False, "desc": "Creamy tomato-based chicken curry"},
        {"id": "M2", "name": "Paneer Butter Masala",  "price": 280, "emoji": "🧆", "veg": True,  "desc": "Cottage cheese in rich butter gravy"},
        {"id": "M3", "name": "Dal Makhani",           "price": 220, "emoji": "🫘", "veg": True,  "desc": "Slow-cooked black lentils"},
        {"id": "M4", "name": "Chicken Biryani",       "price": 350, "emoji": "🍚", "veg": False, "desc": "Aromatic basmati rice with spiced chicken"},
        {"id": "M5", "name": "Veg Biryani",           "price": 260, "emoji": "🍚", "veg": True,  "desc": "Fragrant rice with mixed vegetables"},
        {"id": "M6", "name": "Fish Curry",            "price": 340, "emoji": "🐟", "veg": False, "desc": "Coastal style spicy fish curry"},
        {"id": "M7", "name": "Palak Paneer",          "price": 250, "emoji": "🥬", "veg": True,  "desc": "Cottage cheese in spinach gravy"},
    ],
    "Breads": [
        {"id": "B1", "name": "Butter Naan",           "price": 50,  "emoji": "🫓", "veg": True,  "desc": "Soft leavened bread with butter"},
        {"id": "B2", "name": "Garlic Naan",           "price": 60,  "emoji": "🫓", "veg": True,  "desc": "Naan topped with garlic and butter"},
        {"id": "B3", "name": "Tandoori Roti",         "price": 35,  "emoji": "🫓", "veg": True,  "desc": "Whole wheat bread from tandoor"},
        {"id": "B4", "name": "Paratha",               "price": 55,  "emoji": "🫓", "veg": True,  "desc": "Layered whole wheat bread"},
    ],
    "Rice & Noodles": [
        {"id": "R1", "name": "Steamed Rice",          "price": 80,  "emoji": "🍚", "veg": True,  "desc": "Plain steamed basmati rice"},
        {"id": "R2", "name": "Veg Fried Rice",        "price": 160, "emoji": "🍳", "veg": True,  "desc": "Stir-fried rice with vegetables"},
        {"id": "R3", "name": "Chicken Fried Rice",    "price": 200, "emoji": "🍳", "veg": False, "desc": "Stir-fried rice with chicken"},
        {"id": "R4", "name": "Hakka Noodles",         "price": 170, "emoji": "🍜", "veg": True,  "desc": "Stir-fried noodles with vegetables"},
        {"id": "R5", "name": "Chicken Noodles",       "price": 210, "emoji": "🍜", "veg": False, "desc": "Stir-fried noodles with chicken"},
    ],
    "Beverages": [
        {"id": "V1", "name": "Mango Lassi",           "price": 90,  "emoji": "🥭", "veg": True,  "desc": "Chilled mango yogurt drink"},
        {"id": "V2", "name": "Masala Chai",           "price": 40,  "emoji": "☕", "veg": True,  "desc": "Spiced Indian tea"},
        {"id": "V3", "name": "Fresh Lime Soda",       "price": 60,  "emoji": "🍋", "veg": True,  "desc": "Refreshing lime with soda"},
        {"id": "V4", "name": "Cold Coffee",           "price": 110, "emoji": "☕", "veg": True,  "desc": "Chilled coffee with ice cream"},
        {"id": "V5", "name": "Mineral Water",         "price": 30,  "emoji": "💧", "veg": True,  "desc": "500ml bottled water"},
    ],
    "Desserts": [
        {"id": "D1", "name": "Gulab Jamun",           "price": 80,  "emoji": "🍮", "veg": True,  "desc": "Soft dumplings in sugar syrup"},
        {"id": "D2", "name": "Kulfi",                 "price": 90,  "emoji": "🍦", "veg": True,  "desc": "Traditional Indian ice cream"},
        {"id": "D3", "name": "Rasgulla",              "price": 75,  "emoji": "🍡", "veg": True,  "desc": "Soft cheese balls in sugar syrup"},
        {"id": "D4", "name": "Chocolate Brownie",     "price": 120, "emoji": "🍫", "veg": True,  "desc": "Warm brownie with vanilla ice cream"},
    ],
}


def get_all_items() -> list:
    """Return flat list of all menu items."""
    items = []
    for category, dishes in MENU.items():
        for dish in dishes:
            items.append({**dish, "category": category})
    return items


def find_item(name: str) -> dict | None:
    """Case-insensitive fuzzy search for a menu item by name."""
    name_lower = name.lower().strip()
    all_items  = get_all_items()

    # Exact match first
    for item in all_items:
        if item["name"].lower() == name_lower:
            return item

    # Partial match
    for item in all_items:
        if name_lower in item["name"].lower() or item["name"].lower() in name_lower:
            return item

    # Word match — any word in the spoken name matches
    words = name_lower.split()
    for item in all_items:
        item_words = item["name"].lower().split()
        if any(w in item_words for w in words if len(w) > 2):
            return item

    return None


def search_items(query: str) -> list:
    """Return all items matching a query string."""
    q = query.lower().strip()
    return [
        {**item, "category": cat}
        for cat, dishes in MENU.items()
        for item in dishes
        if q in item["name"].lower() or q in item["desc"].lower()
    ]

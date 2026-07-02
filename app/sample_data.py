from __future__ import annotations

import random
from datetime import date, timedelta


FIRST_NAMES = [
    "Aarav", "Diya", "Vihaan", "Mira", "Ishaan", "Anika", "Kabir", "Riya",
    "Advait", "Saanvi", "Reyansh", "Kiara", "Vivaan", "Tara", "Arjun", "Aisha",
    "Nirav", "Meera", "Yuvan", "Zoya", "Rohan", "Ira", "Dev", "Naina"
]
LAST_NAMES = [
    "Sharma", "Kapoor", "Mehta", "Rao", "Sinha", "Oberoi", "Khan", "Patel",
    "Iyer", "Malhotra", "Bose", "Nair", "Chopra", "Verma", "Das", "Gupta"
]
SEGMENTS = ["student", "creator", "professional", "founder", "family", "premium"]
REGIONS = [
    (1, "North Hub", "metro"),
    (2, "West Coast", "metro"),
    (3, "South Cluster", "growth"),
    (4, "East Belt", "growth"),
    (5, "Central Tier-2", "emerging"),
]
PRODUCTS = [
    (1, "Focus Lamp Pro", "workspace", 780, 1890),
    (2, "AeroBottle Steel", "wellness", 260, 749),
    (3, "Pocket Planner Set", "stationery", 120, 399),
    (4, "Noise Quiet Pods", "electronics", 1450, 3490),
    (5, "DeskRise Stand", "workspace", 540, 1299),
    (6, "SoftLoop Hoodie", "apparel", 690, 1799),
    (7, "Smart Habit Cards", "stationery", 95, 299),
    (8, "Mini Tripod Glow", "creator", 720, 1599),
    (9, "Mindful Tea Kit", "wellness", 310, 899),
    (10, "Urban Sling Bag", "apparel", 460, 1190),
    (11, "Creator Mic Mini", "creator", 950, 2490),
    (12, "Cable Calm Dock", "electronics", 380, 990),
]
CAMPAIGNS = [
    (1, "Back to Focus", "instagram", "2025-01-10", 42000),
    (2, "Creator Desk Week", "youtube", "2025-02-21", 68000),
    (3, "Calm Workspace", "search", "2025-04-05", 51000),
    (4, "Monsoon Reset", "email", "2025-06-01", 23000),
    (5, "Festival Growth Drop", "instagram", "2025-10-02", 81000),
]
CHANNELS = ["web", "mobile", "marketplace", "retail"]
TICKET_CATEGORIES = ["delivery", "quality", "billing", "product help", "return", "warranty"]
SENTIMENTS = ["positive", "neutral", "negative"]


def build_seed_payload(seed: int = 77) -> dict[str, list[tuple]]:
    """Return deterministic rows for the demo database."""
    rng = random.Random(seed)
    today = date(2026, 7, 1)
    start_date = today - timedelta(days=540)

    customers = []
    for cid in range(1, 241):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        segment = rng.choices(SEGMENTS, weights=[16, 20, 26, 8, 20, 10])[0]
        region_id = rng.choice(REGIONS)[0]
        signup = start_date + timedelta(days=rng.randint(0, 500))
        loyalty = max(8, min(99, int(rng.gauss(62, 18))))
        customers.append((cid, f"{first} {last}", segment, region_id, signup.isoformat(), loyalty))

    orders = []
    order_items = []
    tickets = []
    attribution = []
    inventory = []
    oid = 1
    item_id = 1
    ticket_id = 1
    attr_id = 1
    inv_id = 1

    # Restock events, with some weak spots that analytics can notice.
    for product in PRODUCTS:
        product_id = product[0]
        for month_offset in range(0, 18):
            event_day = start_date + timedelta(days=month_offset * 30 + rng.randint(0, 9))
            qty = rng.randint(80, 240)
            if product_id in (4, 11) and month_offset in (5, 11, 15):
                qty = rng.randint(18, 42)
            inventory.append((inv_id, product_id, event_day.isoformat(), "restock", qty, "scheduled replenishment"))
            inv_id += 1

    for day_index in range(1, 541):
        current = start_date + timedelta(days=day_index)
        weekday_factor = 1.25 if current.weekday() in (5, 6) else 1.0
        season_factor = 1.0
        if current.month in (10, 11):
            season_factor = 1.65
        if current.month in (4, 5):
            season_factor = 1.18
        if current.month == 2 and 10 <= current.day <= 16:
            season_factor = 1.42
        base_orders = 7 + int(weekday_factor * season_factor * rng.randint(2, 8))
        if current == date(2025, 11, 4):
            base_orders += 48
        if current == date(2026, 5, 19):
            base_orders = max(2, base_orders // 3)
        if current == date(2025, 7, 9):
            base_orders += 32

        for _ in range(base_orders):
            customer = rng.choice(customers)
            channel = rng.choices(CHANNELS, weights=[42, 30, 18, 10])[0]
            status = rng.choices(["paid", "refunded", "cancelled"], weights=[88, 7, 5])[0]
            discount = round(rng.choice([0, 0.05, 0.08, 0.12, 0.18]) * rng.uniform(0.8, 1.1), 3)
            orders.append((oid, customer[0], current.isoformat(), channel, status, discount))

            items_in_order = rng.choices([1, 2, 3], weights=[70, 24, 6])[0]
            used_products = rng.sample(PRODUCTS, items_in_order)
            order_revenue = 0.0
            for product in used_products:
                product_id, _, category, _, price = product
                qty = rng.choices([1, 2, 3], weights=[83, 14, 3])[0]
                if category in ("electronics", "creator"):
                    qty = 1
                final_price = round(price * (1 - discount), 2)
                order_items.append((item_id, oid, product_id, qty, final_price))
                item_id += 1
                order_revenue += final_price * qty
                inventory.append((inv_id, product_id, current.isoformat(), "sale", -qty, f"order {oid}"))
                inv_id += 1

            if status == "paid" and rng.random() < 0.18:
                campaign_id = rng.choice(CAMPAIGNS)[0]
                attribution.append((attr_id, campaign_id, oid, round(order_revenue * rng.uniform(0.45, 1.0), 2)))
                attr_id += 1

            # Some support spikes and negative sentiment for churn demonstrations.
            ticket_probability = 0.055
            if status == "refunded":
                ticket_probability = 0.42
            if current in (date(2025, 11, 5), date(2026, 5, 20)):
                ticket_probability += 0.28
            if rng.random() < ticket_probability:
                category = rng.choice(TICKET_CATEGORIES)
                sentiment = rng.choices(SENTIMENTS, weights=[18, 47, 35] if status == "refunded" else [25, 55, 20])[0]
                severity = rng.choices([1, 2, 3, 4, 5], weights=[22, 28, 26, 16, 8])[0]
                if sentiment == "negative":
                    severity = min(5, severity + 1)
                resolved = round(max(0.8, rng.gauss(18 + severity * 4, 9)), 1)
                tickets.append((ticket_id, customer[0], current.isoformat(), category, sentiment, severity, resolved))
                ticket_id += 1
            oid += 1

    return {
        "regions": REGIONS,
        "products": PRODUCTS,
        "customers": customers,
        "orders": orders,
        "order_items": order_items,
        "support_tickets": tickets,
        "campaigns": CAMPAIGNS,
        "campaign_attribution": attribution,
        "inventory_events": inventory,
    }

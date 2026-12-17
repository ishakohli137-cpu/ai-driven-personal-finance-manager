"""Generate realistic initial datasets for ML model training.

Clearly separated from live MySQL user records:
- ml/datasets/transactions.csv: labeled sample transactions for Model 1 (Random Forest)
  and monthly aggregate reference for Model 2 (Linear Regression).
- ml/datasets/monthly_profiles.csv: labeled/unlabeled monthly behavioral profiles for
  Model 3 (K-Means Clustering).
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

DATASET_DIR = Path(__file__).resolve().parent

CATEGORY_TEMPLATES = {
    "Food": [
        ("Swiggy food order", 180, 680),
        ("Zomato dinner delivery", 220, 850),
        ("Dominos pizza meal", 350, 900),
        ("Starbucks coffee and snack", 240, 620),
        ("BigBasket grocery delivery", 650, 2800),
        ("DMart supermarket groceries", 900, 3500),
        ("Blinkit instant groceries", 190, 950),
        ("Zepto fruits and vegetables", 160, 720),
        ("Haldirams lunch thali", 210, 540),
        ("Chai Point tea and breakfast", 90, 280),
        ("Local bakery bread and milk", 70, 260),
        ("McDonalds burger combo", 199, 550),
        ("KFC chicken bucket", 399, 980),
        ("Restaurant family dinner", 800, 2400),
        ("Cafe Coffee Day cappuccino", 180, 450),
    ],
    "Transport": [
        ("Uber cab ride to office", 140, 480),
        ("Ola auto rickshaw trip", 60, 240),
        ("Rapido bike taxi", 45, 160),
        ("Metro card recharge", 200, 1000),
        ("IndianOil petrol refill", 500, 2500),
        ("HPCL fuel station diesel", 800, 3000),
        ("City bus monthly pass", 400, 1100),
        ("Airport cab pickup", 450, 1200),
        ("FASTag highway toll recharge", 300, 1000),
        ("Bike service and engine oil", 600, 1800),
        ("Parking fee shopping mall", 40, 150),
        ("Auto fare railway station", 80, 250),
    ],
    "Shopping": [
        ("Amazon online electronics order", 799, 6500),
        ("Flipkart fashion apparel", 599, 3200),
        ("Myntra casual shirts and jeans", 899, 4500),
        ("Ajio footwear purchase", 750, 3000),
        ("Nykaa skincare and cosmetics", 450, 2200),
        ("Decathlon sports gear", 699, 3500),
        ("Reliance Trends clothing", 950, 3800),
        ("Zara weekend shopping", 1499, 5999),
        ("IKEA home decor items", 799, 4200),
        ("Croma headphones accessory", 999, 4999),
        ("Bata formal shoes", 899, 2600),
        ("Lenskart eyeglasses frame", 1200, 3500),
    ],
    "Entertainment": [
        ("Netflix monthly subscription", 199, 649),
        ("Amazon Prime Video renewal", 299, 1499),
        ("Spotify premium music plan", 119, 179),
        ("BookMyShow movie tickets", 320, 1100),
        ("PVR Cinemas IMAX show", 450, 1300),
        ("INOX multiplex popcorn and tickets", 500, 1400),
        ("PlayStation Store game purchase", 999, 3999),
        ("Disney Hotstar annual plan", 499, 1499),
        ("Bowling alley weekend outing", 600, 1800),
        ("Concert and live event pass", 900, 3200),
        ("YouTube Premium membership", 129, 189),
    ],
    "Bills": [
        ("BSES electricity bill payment", 900, 4200),
        ("Tata Power monthly electricity", 1100, 4600),
        ("JioFiber broadband internet bill", 699, 1199),
        ("Airtel postpaid mobile recharge", 399, 999),
        ("Jio prepaid mobile plan", 239, 749),
        ("Indane cooking gas cylinder", 850, 1150),
        ("Mahanagar piped gas bill", 450, 1200),
        ("Municipal water supply bill", 250, 800),
        ("Tata Play DTH recharge", 300, 650),
        ("ACT Fibernet WiFi bill", 799, 1399),
        ("Credit card utility bill payment", 1000, 3500),
    ],
    "Education": [
        ("Coursera online certification course", 1500, 4500),
        ("Udemy Python bootcamp course", 449, 1299),
        ("College semester tuition fee", 8000, 25000),
        ("Amazon academic reference books", 450, 1900),
        ("Crossword stationery and notebooks", 180, 750),
        ("Exam registration fee", 500, 2500),
        ("Unacademy test series subscription", 999, 3500),
        ("Data science workshop pass", 600, 2000),
        ("Printout and project binding", 120, 650),
        ("Library membership renewal", 300, 1200),
    ],
    "Healthcare": [
        ("Apollo Pharmacy medicines", 180, 1400),
        ("1mg online medicine order", 250, 1600),
        ("PharmEasy prescription refill", 220, 1500),
        ("Practo doctor consultation fee", 400, 1200),
        ("Dr Lal PathLabs blood test", 600, 2800),
        ("Dental clinic checkup and cleaning", 500, 2200),
        ("Eye checkup ophthalmology visit", 400, 1500),
        ("Physiotherapy session fee", 500, 1600),
        ("Health insurance premium", 1800, 5500),
        ("First aid and vitamins", 150, 750),
    ],
    "Rent": [
        ("Monthly house rent transfer", 8500, 22000),
        ("PG hostel monthly rent", 6500, 14000),
        ("Apartment maintenance charges", 1500, 4000),
        ("Flat rent UPI to landlord", 9000, 24000),
        ("Society security and upkeep fee", 1200, 3200),
        ("Co-living room rent payment", 7500, 16000),
    ],
    "Travel": [
        ("IRCTC train ticket booking", 450, 2800),
        ("IndiGo flight ticket", 3200, 9500),
        ("MakeMyTrip hotel stay", 2200, 7800),
        ("Goibibo resort reservation", 2500, 8500),
        ("RedBus intercity sleeper bus", 550, 1900),
        ("OYO weekend room booking", 1100, 3200),
        ("Airbnb vacation apartment", 2800, 7500),
        ("Vistara airline ticket", 3800, 10500),
        ("Outstation trip luggage and pass", 700, 2500),
    ],
    "Other": [
        ("ATM cash withdrawal miscellaneous", 500, 3000),
        ("Friend birthday gift", 350, 1800),
        ("Charity donation transfer", 200, 1500),
        ("Laundry and dry cleaning service", 150, 700),
        ("Courier and India Post parcel", 90, 450),
        ("Home hardware repair item", 180, 950),
        ("Salon haircut and grooming", 200, 850),
        ("Pet food and supplies", 350, 1600),
        ("Bank locker annual fee", 800, 2200),
        ("Miscellaneous household expense", 150, 900),
    ],
}


def generate_transactions_csv(output_path=None, num_months=12, seed=42):
    """Generate realistic multi-month labeled transaction CSV for Model 1 & Model 2."""
    rng = random.Random(seed)
    target = Path(output_path) if output_path else DATASET_DIR / "transactions.csv"

    start_date = date(2025, 12, 1)
    rows = []

    # Generate structured monthly transactions with slight upward trend for realistic regression
    for m_idx in range(num_months):
        year = start_date.year + (start_date.month - 1 + m_idx) // 12
        month = (start_date.month - 1 + m_idx) % 12 + 1
        month_start = date(year, month, 1)
        growth_factor = 1.0 + (m_idx * 0.025)

        for category, templates in CATEGORY_TEMPLATES.items():
            # Rent appears once per month; everyday categories appear multiple times
            count = 1 if category == "Rent" else (6 if category in ("Food", "Transport") else 3)
            for _ in range(count):
                desc, low, high = rng.choice(templates)
                base_amount = rng.uniform(low, high) * growth_factor
                amount = round(base_amount, 2)
                day_offset = rng.randint(0, 27)
                tx_date = (month_start + timedelta(days=day_offset)).isoformat()
                rows.append({
                    "description": desc,
                    "amount": amount,
                    "category": category,
                    "transaction_date": tx_date,
                })

    # Add extra varied phrasing samples per category to strengthen TF-IDF generalization
    extra_variants = [
        ("Food", "Lunch order from Swiggy", 245.00),
        ("Food", "Dinner at Zomato partner cafe", 520.00),
        ("Food", "Fresh milk bread eggs grocery", 185.00),
        ("Transport", "Morning Uber auto to metro", 110.00),
        ("Transport", "Petrol tank full fuel", 1500.00),
        ("Shopping", "Amazon Prime electronics gadget", 2150.00),
        ("Shopping", "Flipkart Big Billion shoes", 1399.00),
        ("Entertainment", "Movie ticket weekend PVR", 640.00),
        ("Entertainment", "OTT Netflix monthly plan", 499.00),
        ("Bills", "Monthly WiFi broadband recharge", 849.00),
        ("Bills", "Home electricity power bill", 2150.00),
        ("Education", "Online Python course fee", 799.00),
        ("Education", "College textbook purchase", 620.00),
        ("Healthcare", "Medical store fever tablets", 310.00),
        ("Healthcare", "Pathology lab health check", 1250.00),
        ("Rent", "Monthly flat rent payment", 12000.00),
        ("Travel", "Train ticket booking IRCTC", 1180.00),
        ("Travel", "Flight ticket holiday trip", 5400.00),
        ("Other", "Dry cleaning laundry bill", 280.00),
        ("Other", "Gift envelope for wedding", 1100.00),
    ]
    for idx in range(5):
        for cat, desc, amt in extra_variants:
            tx_date = (start_date + timedelta(days=rng.randint(0, 330))).isoformat()
            rows.append({
                "description": desc,
                "amount": round(amt * rng.uniform(0.9, 1.15), 2),
                "category": cat,
                "transaction_date": tx_date,
            })

    rows.sort(key=lambda r: r["transaction_date"])
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["description", "amount", "category", "transaction_date"])
        writer.writeheader()
        writer.writerows(rows)

    return str(target), len(rows)


def generate_monthly_profiles_csv(output_path=None, num_profiles=180, seed=42):
    """Generate realistic synthetic monthly financial profiles for Model 3 (K-Means)."""
    rng = random.Random(seed)
    target = Path(output_path) if output_path else DATASET_DIR / "monthly_profiles.csv"

    rows = []
    archetypes = [
        # Frugal / low-spending profile
        {"income": (28000, 48000), "exp_ratio": (0.35, 0.55), "food_s": 0.28, "shop_s": 0.12, "ent_s": 0.06, "tx": (14, 28)},
        # Balanced / moderate-spending profile
        {"income": (42000, 75000), "exp_ratio": (0.58, 0.76), "food_s": 0.25, "shop_s": 0.22, "ent_s": 0.12, "tx": (25, 45)},
        # Heavy / high-spending profile
        {"income": (55000, 95000), "exp_ratio": (0.80, 0.98), "food_s": 0.22, "shop_s": 0.30, "ent_s": 0.18, "tx": (38, 68)},
    ]

    for i in range(num_profiles):
        arch = archetypes[i % len(archetypes)]
        income = round(rng.uniform(*arch["income"]), 2)
        exp_ratio = rng.uniform(*arch["exp_ratio"])
        expenses = round(income * exp_ratio, 2)
        tx_freq = rng.randint(*arch["tx"])
        avg_tx = round(expenses / tx_freq, 2)
        food = round(expenses * arch["food_s"] * rng.uniform(0.85, 1.15), 2)
        shopping = round(expenses * arch["shop_s"] * rng.uniform(0.85, 1.15), 2)
        entertainment = round(expenses * arch["ent_s"] * rng.uniform(0.85, 1.15), 2)
        savings = round(income - expenses, 2)
        savings_pct = round((savings / income) * 100, 2) if income > 0 else 0.0

        rows.append({
            "monthly_income": income,
            "monthly_expenses": expenses,
            "avg_transaction_amount": avg_tx,
            "food_expenditure": food,
            "shopping_expenditure": shopping,
            "entertainment_expenditure": entertainment,
            "savings_amount": savings,
            "savings_percentage": savings_pct,
            "transaction_frequency": tx_freq,
        })

    fieldnames = [
        "monthly_income",
        "monthly_expenses",
        "avg_transaction_amount",
        "food_expenditure",
        "shopping_expenditure",
        "entertainment_expenditure",
        "savings_amount",
        "savings_percentage",
        "transaction_frequency",
    ]
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return str(target), len(rows)


if __name__ == "__main__":
    tx_path, tx_count = generate_transactions_csv()
    prof_path, prof_count = generate_monthly_profiles_csv()
    print(f"Generated {tx_count} transactions -> {tx_path}")
    print(f"Generated {prof_count} monthly profiles -> {prof_path}")

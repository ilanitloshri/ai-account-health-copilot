# generate_data.py
# Creates a made-up book of 70 accounts and saves it to data/accounts.csv.
# Every company and person in this file is fictional.
# Run it again any time: the "seed" below makes it produce the same data each time.

import os
import random
from datetime import date, timedelta

import pandas as pd

random.seed(42)  # same seed = same made-up data every run

# Separate randomness for columns added later, so adding them
# doesn't change the values of the original columns
extra_random = random.Random(7)

# The date the data is "as of" (fixed so the data doesn't change day to day)
DATA_AS_OF = date(2026, 11, 24)

# How many accounts of each type
SEGMENT_COUNTS = {"AI Startup": 35, "Bank": 18, "Asset Manager": 17}

# Building blocks for fictional company names
NAME_PARTS = {
    "AI Startup": (
        ["Neural", "Vector", "Cortex", "Lumen", "Quanta", "Synth", "Helix", "Tensor",
         "Arc", "Nova", "Prism", "Echo", "Signal", "Latent", "Pixel", "Cipher"],
        ["Labs", "AI", "Systems", "Works", "Dynamics", "Intelligence", "Robotics", "Logic"],
    ),
    "Bank": (
        ["Harborstone", "Ridgeway", "Northgate", "Silverbrook", "Ironbridge", "Kestrel",
         "Oakmont", "Bayfield", "Crescent", "Westmarch", "Clearwater", "Stonehaven"],
        ["Bank", "Bancorp", "Financial", "Savings Bank", "Trust"],
    ),
    "Asset Manager": (
        ["Granite Peak", "Bluefin", "Summit Ridge", "Larchmont", "Evergreen", "Cobalt",
         "Meridian", "Highline", "Fairhaven", "Tidewater", "Aspen Rock", "Northstar"],
        ["Capital", "Asset Management", "Investors", "Partners", "Advisors"],
    ),
}

FIRST_NAMES = ["Maya", "Daniel", "Priya", "Jonas", "Elena", "Marcus", "Aisha", "Tom",
               "Sofia", "Kenji", "Rachel", "Omar", "Laura", "Victor", "Nina", "Sam"]
LAST_NAMES = ["Chen", "Okafor", "Patel", "Lindqvist", "Garcia", "Brennan", "Haddad",
              "Novak", "Rossi", "Tanaka", "Weiss", "Morales", "Fischer", "Kim", "Shah"]
SPONSOR_TITLES = {
    "AI Startup": ["CTO", "VP Engineering", "Head of AI", "CEO"],
    "Bank": ["Chief Data Officer", "CIO", "Head of AI Strategy", "COO"],
    "Asset Manager": ["Chief Investment Officer", "CTO", "Head of Research", "COO"],
}

# Short CSM notes, by how the account is really doing
NOTES = {
    "healthy": [
        "Expanding into a second team; asked about higher usage tiers.",
        "Sponsor shared a strong internal ROI story at the last QBR.",
        "Steady adoption, no open issues. Good candidate for a case study.",
        "Champion is pushing for an enterprise-wide rollout next year.",
    ],
    "watch": [
        "Adoption has flattened after the initial rollout.",
        "New procurement lead is reviewing all AI vendor spend.",
        "Usage is steady but concentrated in one team.",
        "Champion is engaged, but the sponsor hasn't joined a call in months.",
    ],
    "at_risk": [
        "Executive sponsor left; no replacement identified yet.",
        "Repeated latency complaints; escalated twice this quarter.",
        "Evaluating a competitor in a parallel pilot.",
        "Budget freeze announced; renewal under review.",
    ],
}


def make_company_name(segment, used_names):
    """Combine two name parts until we get a name not used yet."""
    first_parts, second_parts = NAME_PARTS[segment]
    while True:
        name = f"{random.choice(first_parts)} {random.choice(second_parts)}"
        if name not in used_names:
            used_names.add(name)
            return name


def pick_contract_type(segment):
    """AI startups lean toward usage contracts; financial firms lean toward seats."""
    if segment == "AI Startup":
        return random.choices(["Usage", "Mixed", "Seat"], weights=[50, 35, 15])[0]
    return random.choices(["Seat", "Mixed", "Usage"], weights=[50, 35, 15])[0]


def pick_arr(segment):
    """Annual contract value in US dollars, rounded to the nearest $5,000."""
    low, high = {"AI Startup": (50_000, 600_000),
                 "Bank": (300_000, 2_500_000),
                 "Asset Manager": (150_000, 1_500_000)}[segment]
    return round(random.uniform(low, high) / 5_000) * 5_000


def make_account(account_number, segment, used_names):
    """Build one made-up account. Its hidden health decides how its signals look."""
    # Hidden "true" health: about half healthy, 30% watch, 20% at risk
    health = random.choices(["healthy", "watch", "at_risk"], weights=[50, 30, 20])[0]

    contract_type = pick_contract_type(segment)
    arr = pick_arr(segment)

    # Seat signals (only for Seat and Mixed contracts)
    seats_purchased = None
    seats_active = None
    if contract_type in ("Seat", "Mixed"):
        seats_purchased = random.randint(50, 400) if segment == "AI Startup" else random.randint(200, 3000)
        use_rate = {"healthy": (0.75, 1.0), "watch": (0.5, 0.8), "at_risk": (0.2, 0.55)}[health]
        seats_active = int(seats_purchased * random.uniform(*use_rate))

    # Usage signals (only for Usage and Mixed contracts)
    usage_vs_commit_pct = None   # actual usage as % of what they committed to
    usage_trend_90d_pct = None   # change in usage over the last 90 days
    if contract_type in ("Usage", "Mixed"):
        usage_vs_commit_pct = round(random.uniform(*{
            "healthy": (90, 135), "watch": (65, 95), "at_risk": (25, 65)}[health]))
        usage_trend_90d_pct = round(random.uniform(*{
            "healthy": (5, 45), "watch": (-12, 8), "at_risk": (-55, -12)}[health]))

    # Support signals (last 90 days)
    open_tickets = random.randint(*{"healthy": (0, 3), "watch": (1, 6), "at_risk": (4, 14)}[health])
    sev1_tickets = random.randint(*{"healthy": (0, 0), "watch": (0, 1), "at_risk": (1, 4)}[health])

    # Relationship signals
    sponsor_status = random.choices(
        ["Engaged", "Quiet", "Left company"],
        weights={"healthy": [85, 15, 0], "watch": [40, 55, 5], "at_risk": [15, 45, 40]}[health])[0]
    survey_score = random.randint(*{"healthy": (8, 10), "watch": (6, 8), "at_risk": (2, 6)}[health])
    days_since_qbr = random.randint(*{"healthy": (10, 80), "watch": (60, 150), "at_risk": (100, 240)}[health])

    # Last call with the executive sponsor: recent if engaged, long ago if quiet or gone
    days_since_sponsor_call = extra_random.randint(*{
        "Engaged": (5, 45), "Quiet": (60, 180), "Left company": (90, 270)}[sponsor_status])

    # Dates
    renewal_date = DATA_AS_OF + timedelta(days=random.randint(7, 365))
    contract_start = renewal_date - timedelta(days=365 * random.randint(1, 3))

    return {
        "account_id": f"ACC-{account_number:03d}",
        "account_name": make_company_name(segment, used_names),
        "segment": segment,
        "contract_type": contract_type,
        "arr_usd": arr,
        "contract_start": contract_start,
        "renewal_date": renewal_date,
        "seats_purchased": seats_purchased,
        "seats_active": seats_active,
        "usage_vs_commit_pct": usage_vs_commit_pct,
        "usage_trend_90d_pct": usage_trend_90d_pct,
        "open_tickets": open_tickets,
        "sev1_tickets_90d": sev1_tickets,
        "exec_sponsor": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
        "exec_sponsor_title": random.choice(SPONSOR_TITLES[segment]),
        "sponsor_status": sponsor_status,
        "last_sponsor_call_date": DATA_AS_OF - timedelta(days=days_since_sponsor_call),
        "last_survey_score": survey_score,
        "last_qbr_date": DATA_AS_OF - timedelta(days=days_since_qbr),
        "csm_note": random.choice(NOTES[health]),
    }


# Build all accounts, then shuffle so segments are mixed together
segments = [seg for seg, count in SEGMENT_COUNTS.items() for _ in range(count)]
random.shuffle(segments)
used_names = set()
accounts = [make_account(i + 1, seg, used_names) for i, seg in enumerate(segments)]

# Turn the list into a table and save it
table = pd.DataFrame(accounts)
table["seats_purchased"] = table["seats_purchased"].astype("Int64")  # whole numbers, blanks allowed
table["seats_active"] = table["seats_active"].astype("Int64")
table["usage_vs_commit_pct"] = table["usage_vs_commit_pct"].astype("Int64")
table["usage_trend_90d_pct"] = table["usage_trend_90d_pct"].astype("Int64")

# ---------------------------------------------------------------------------
# Planted patterns, extra account columns, and 12 months of usage history.
# This part has its own randomness, so the columns above never change.
# ---------------------------------------------------------------------------
pattern_random = random.Random(2026)

MONTHS = [str(m) for m in pd.period_range(end="2026-11", periods=12, freq="M")]  # Dec 2025 to Nov 2026

# Rough price per million tokens for each model tier, with input and output blended together
TIER_PRICE_PER_MILLION = {"small": 0.20, "medium": 4.00, "large": 8.00}


def pick(candidates, column, how_many, largest, taken):
    """Pick the accounts with the largest (or smallest) value in a column, skipping ones already picked."""
    free = candidates[~candidates["account_id"].isin(taken)]
    chosen = list(free.sort_values(column, ascending=not largest)["account_id"].head(how_many))
    taken.update(chosen)
    return chosen


# Choose the planted accounts from signals they already show, so each story holds together
taken = set()
usage_accounts = table[table["contract_type"] != "Seat"]
seat_accounts = table[table["seats_purchased"].notna()].copy()
seat_accounts["seat_use_rate"] = seat_accounts["seats_active"] / seat_accounts["seats_purchased"]
large_seat_accounts = seat_accounts[seat_accounts["seats_purchased"] >= 150]

PATTERNS = {}
for account_id in pick(usage_accounts, "usage_trend_90d_pct", 8, largest=False, taken=taken):
    PATTERNS[account_id] = "Declining"
for account_id in pick(usage_accounts, "usage_trend_90d_pct", 8, largest=True, taken=taken):
    PATTERNS[account_id] = "Fast-growing"
for account_id in pick(usage_accounts, "usage_vs_commit_pct", 6, largest=True, taken=taken):
    PATTERNS[account_id] = "Overage every month"
for account_id in pick(large_seat_accounts, "seat_use_rate", 6, largest=False, taken=taken):
    PATTERNS[account_id] = "Stalled adoption"


def champion_and_use_cases(account, pattern):
    """Day-to-day champion engagement (High/Medium/Low) and number of live use cases."""
    if pattern == "Fast-growing":
        return "High", pattern_random.randint(4, 8)
    if pattern == "Overage every month":
        return pattern_random.choice(["High", "Medium"]), pattern_random.randint(3, 6)
    if pattern == "Declining":
        return pattern_random.choices(["Low", "Medium"], weights=[70, 30])[0], pattern_random.randint(1, 3)
    if pattern == "Stalled adoption":
        return "Low", pattern_random.randint(1, 2)
    # Everyone else: follow how happy they were in the last survey
    score = account["last_survey_score"]
    champion = "High" if score >= 8 else "Medium" if score >= 6 else "Low"
    return champion, pattern_random.randint(2, 5)


def monthly_growth_rates(account, pattern):
    """How much token use changes going into each month (index 1 to 11)."""
    trend = account["usage_trend_90d_pct"]
    if pd.isna(trend):  # seat-only contracts have no usage trend: keep them roughly flat
        g = pattern_random.uniform(-0.01, 0.02)
    else:  # monthly rate that matches the 90-day trend already in the data
        g = (1 + trend / 100) ** (1 / 3) - 1
    if pattern == "Stalled adoption":
        g = pattern_random.uniform(-0.01, 0.01)

    rates = [0.0] * 12
    for i in range(1, 12):
        if pattern == "Fast-growing":
            rates[i] = g                                    # growing all year
        else:
            rates[i] = g if i >= 9 else g / 3               # gentle drift, then the recent trend
    return rates


def monthly_usage(account, pattern):
    """12 rows of usage for one account: tokens by tier, cache hits, errors and overage."""
    # Part of the contract paid as committed token spend: Usage = all of it, Mixed = half, Seat = none
    usage_share = {"Usage": 1.0, "Mixed": 0.5, "Seat": 0.0}[account["contract_type"]]
    monthly_commit = account["arr_usd"] * usage_share / 12

    # Token spend in the latest month
    if usage_share > 0:
        latest_spend = monthly_commit * account["usage_vs_commit_pct"] / 100
    else:  # seat contracts: token use scales with active seats
        latest_spend = account["seats_active"] * pattern_random.uniform(3, 12)

    # Work backwards from the latest month to build the year
    rates = monthly_growth_rates(account, pattern)
    spend = [0.0] * 12
    spend[11] = latest_spend
    for i in range(11, 0, -1):
        spend[i - 1] = spend[i] / (1 + rates[i])
    if pattern == "Declining":
        # Start just under the commitment, stay flat for half a year, then fall steadily to today's level
        start = monthly_commit * pattern_random.uniform(0.85, 0.95)
        step = (latest_spend / start) ** (1 / 5)
        spend = [start if i <= 6 else start * step ** (i - 6) for i in range(12)]
    spend = [s * pattern_random.uniform(0.96, 1.04) for s in spend]  # a little month-to-month noise
    if pattern == "Overage every month":
        spend = [max(s, monthly_commit * pattern_random.uniform(1.06, 1.18)) for s in spend]

    # Which model tiers the account uses (share of tokens). Startups lean on the small, cheap tier.
    if account["segment"] == "AI Startup":
        shares = [pattern_random.uniform(0.4, 0.6), pattern_random.uniform(0.25, 0.4), pattern_random.uniform(0.1, 0.2)]
    else:
        shares = [pattern_random.uniform(0.2, 0.35), pattern_random.uniform(0.4, 0.55), pattern_random.uniform(0.15, 0.25)]
    shares = [s / sum(shares) for s in shares]
    price_per_million = sum(share * price for share, price in zip(shares, TIER_PRICE_PER_MILLION.values()))

    cache_base = pattern_random.uniform(25, 65) + (10 if pattern == "Fast-growing" else 0)
    error_base = pattern_random.uniform(0.2, 0.8) + 0.3 * account["sev1_tickets_90d"]

    rows = []
    for i, month in enumerate(MONTHS):
        total_tokens_m = spend[i] / price_per_million  # millions of tokens
        error_rate = error_base + (pattern_random.uniform(0.5, 1.5) if pattern == "Declining" and i >= 8 else 0)
        rows.append({
            "account_id": account["account_id"],
            "month": month,
            "tokens_small_m": round(total_tokens_m * shares[0], 1),
            "tokens_medium_m": round(total_tokens_m * shares[1], 1),
            "tokens_large_m": round(total_tokens_m * shares[2], 1),
            "cache_hit_rate_pct": round(min(95, max(0, cache_base + pattern_random.uniform(-4, 4)))),
            "api_error_rate_pct": round(error_rate * pattern_random.uniform(0.85, 1.15), 2),
            "overage_usd": round(max(0, spend[i] - monthly_commit)) if usage_share > 0 else 0,
        })
    return rows


# Add the new account columns and build the monthly table
champions, use_cases, monthly_rows = [], [], []
for _, account in table.iterrows():
    pattern = PATTERNS.get(account["account_id"], "")
    champion, live_use_cases = champion_and_use_cases(account, pattern)
    champions.append(champion)
    use_cases.append(live_use_cases)
    monthly_rows.extend(monthly_usage(account, pattern))

table["champion_engagement"] = champions
table["live_use_cases"] = use_cases
table["planted_pattern"] = [PATTERNS.get(a, "") for a in table["account_id"]]  # answer key for checking
monthly = pd.DataFrame(monthly_rows)

os.makedirs("data", exist_ok=True)
table.to_csv("data/accounts.csv", index=False)
monthly.to_csv("data/monthly_usage.csv", index=False)
print(f"Saved {len(table)} fictional accounts to data/accounts.csv (data as of {DATA_AS_OF})")
print(f"Saved {len(monthly)} monthly rows to data/monthly_usage.csv ({MONTHS[0]} to {MONTHS[-1]})")

# app.py
# The AI Account Health Copilot web app.
# Three tabs: book overview, sortable account table, and an account page with usage charts.
# Run it with:  .venv/bin/streamlit run app.py

import os
from datetime import date

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

# The date the made-up data is "as of" (matches generate_data.py)
DATA_AS_OF = date(2026, 11, 24)

st.set_page_config(page_title="AI Account Health Copilot", layout="wide")


def get_api_key(name):
    """Find an API key: Streamlit secrets first (when online), then the .env file (on this Mac)."""
    try:
        if name in st.secrets:
            return st.secrets[name]
    except FileNotFoundError:  # no secrets file on this computer, which is normal locally
        pass
    load_dotenv()
    return os.getenv(name)


def secrets_format_problem():
    """If the Streamlit secrets box exists but has a formatting mistake, describe it. Otherwise None."""
    try:
        "any name" in st.secrets  # forces Streamlit to read the secrets box
    except FileNotFoundError as error:
        if "pars" in str(error).lower():  # "Error parsing secrets file ...": it exists but can't be read
            return str(error).split(": ", 1)[-1]  # only the part that says which line and column
    return None


@st.cache_data  # read the file once, not on every click
def load_accounts():
    """Read the account file and add a few helpful calculated columns."""
    accounts = pd.read_csv(
        "data/accounts.csv",
        parse_dates=["contract_start", "renewal_date", "last_qbr_date", "last_sponsor_call_date"],
    )
    as_of = pd.Timestamp(DATA_AS_OF)
    accounts["days_to_renewal"] = (accounts["renewal_date"] - as_of).dt.days
    accounts["days_since_sponsor_call"] = (as_of - accounts["last_sponsor_call_date"]).dt.days
    accounts["seat_use_pct"] = (accounts["seats_active"] / accounts["seats_purchased"] * 100).round()
    accounts["planted_pattern"] = accounts["planted_pattern"].fillna("None planted")
    return accounts


@st.cache_data
def load_monthly_usage():
    """Read the 12 months of usage per account (tokens, cache hits, errors, overage)."""
    return pd.read_csv("data/monthly_usage.csv")


accounts = load_accounts()
monthly = load_monthly_usage()

# ---- Header ----
st.title("AI Account Health Copilot")
st.caption(f"Book of business for a Strategic CSM · fictional data as of {DATA_AS_OF:%B %d, %Y}")

# ---- "How to read this" panel: what drives the cost of the AI features ----
with st.expander("How to read this: what the AI costs"):
    st.markdown(
        "1. A token is a small piece of text, about ¾ of a word: **input tokens** are everything we send "
        "to Claude (our instructions plus one account's data), and **output tokens** are everything Claude "
        "writes back (the summary and next steps).\n"
        "2. Output tokens cost about 5x as much as input tokens, so long answers add more to the bill "
        "than long prompts.\n"
        "3. Each model has its own price per token: more capable models like Opus cost more, while faster, "
        "lighter models like Haiku cost much less.\n"
        "4. The gaps aren't even: Opus costs about 2x Sonnet, but Sonnet costs about 20x Haiku, so matching "
        "the model to the task is one of the biggest ways to control cost.\n"
        "5. Caching saves the part of the prompt that stays the same across requests (our instructions for "
        "all 70 accounts): the first request costs about 1.25x to store it, then each later account re-reads "
        "it at about 10% of the normal price, and only that account's own data is paid in full."
    )

# ---- Filters (left sidebar) ----
st.sidebar.header("Filters")
segments = st.sidebar.multiselect(
    "Segment", sorted(accounts["segment"].unique()), default=sorted(accounts["segment"].unique()))
contract_types = st.sidebar.multiselect(
    "Contract type", sorted(accounts["contract_type"].unique()), default=sorted(accounts["contract_type"].unique()))
renewal_window = st.sidebar.slider("Renewing within (days)", 0, 365, 365, step=15)
patterns = st.sidebar.multiselect(
    "Planted pattern (answer key)", sorted(accounts["planted_pattern"].unique()),
    default=sorted(accounts["planted_pattern"].unique()))

shown = accounts[
    accounts["segment"].isin(segments)
    & accounts["contract_type"].isin(contract_types)
    & (accounts["days_to_renewal"] <= renewal_window)
    & accounts["planted_pattern"].isin(patterns)
]

# ---- Key check (left sidebar): shows whether the API keys were found, never the keys themselves ----
# Hidden from visitors. To see it, add ?debug=1 to the end of the app's address.
if st.query_params.get("debug") == "1":
    st.sidebar.divider()
    st.sidebar.header("Connections")
    format_problem = secrets_format_problem()
    if format_problem:
        st.sidebar.error(
            "The Streamlit Secrets box has a formatting mistake, so no keys could be read. "
            f"Details: {format_problem}. Each line must look like  NAME = \"value\"  "
            "with straight quotes (\" not “ ”).")
    for key_name, service in [("ANTHROPIC_API_KEY", "Claude"), ("EXA_API_KEY", "Exa news search")]:
        if get_api_key(key_name):
            st.sidebar.success(f"{service} key found")
        else:
            st.sidebar.warning(f"{service} key missing. Add {key_name} to Streamlit secrets "
                               "(online) or the .env file (on your Mac).")

# The dashboard has three tabs
overview_tab, table_tab, account_tab = st.tabs(["Book overview", "Accounts", "Account page"])

# ---- Tab 1: Book overview ----
with overview_tab:
    renewing_soon = shown[shown["days_to_renewal"] <= 90]
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Accounts", len(shown))
    col2.metric("Total ARR", f"${shown['arr_usd'].sum() / 1_000_000:.1f}M")
    col3.metric("Renewals ≤ 90d", len(renewing_soon))
    col4.metric("ARR renewing ≤ 90d", f"${renewing_soon['arr_usd'].sum() / 1_000_000:.1f}M")
    col5.metric("Sponsor not engaged", int((shown["sponsor_status"] != "Engaged").sum()))

    # Accounts and ARR by segment
    by_segment = shown.groupby("segment").agg(accounts=("account_id", "count"), arr_usd=("arr_usd", "sum"))
    by_segment["arr_millions"] = (by_segment["arr_usd"] / 1_000_000).round(1)
    left, right = st.columns(2)
    with left:
        st.markdown("**Accounts by segment**")
        st.bar_chart(by_segment["accounts"], horizontal=True)
    with right:
        st.markdown("**ARR by segment ($M)**")
        st.bar_chart(by_segment["arr_millions"], horizontal=True)

    # Who renews in the next 90 days, soonest first
    st.markdown("**Renewals in the next 90 days**")
    if renewing_soon.empty:
        st.info("No renewals in the next 90 days for these filters.")
    else:
        st.dataframe(
            renewing_soon.sort_values("days_to_renewal"),
            hide_index=True,
            width="stretch",
            column_order=["account_name", "segment", "contract_type", "arr_usd", "renewal_date",
                          "days_to_renewal", "sponsor_status", "champion_engagement", "csm_note"],
            column_config={
                "account_name": "Account",
                "segment": "Segment",
                "contract_type": "Contract",
                "arr_usd": st.column_config.NumberColumn("ARR", format="dollar"),
                "renewal_date": st.column_config.DateColumn("Renewal date", format="MMM D, YYYY"),
                "days_to_renewal": st.column_config.NumberColumn("Days to renewal"),
                "sponsor_status": "Sponsor",
                "champion_engagement": "Champion",
                "csm_note": st.column_config.TextColumn("CSM note", width="large"),
            },
        )

# ---- Tab 2: Sortable account table ----
with table_tab:
    st.caption("Click any column header to sort. Blank seat or usage cells mean that measure "
               "isn't part of the account's contract.")
    st.dataframe(
        shown.sort_values("days_to_renewal"),
        hide_index=True,
        width="stretch",  # fill the page width
        height=600,
        column_order=[
            "account_name", "segment", "contract_type", "arr_usd", "days_to_renewal",
            "seat_use_pct", "usage_vs_commit_pct", "usage_trend_90d_pct",
            "open_tickets", "sev1_tickets_90d", "sponsor_status", "days_since_sponsor_call",
            "champion_engagement", "live_use_cases", "last_survey_score", "planted_pattern", "csm_note",
        ],
        column_config={
            "account_name": "Account",
            "segment": "Segment",
            "contract_type": "Contract",
            "arr_usd": st.column_config.NumberColumn("ARR", format="dollar"),
            "days_to_renewal": st.column_config.NumberColumn("Days to renewal"),
            "seat_use_pct": st.column_config.NumberColumn("Seats used", format="%d%%"),
            "usage_vs_commit_pct": st.column_config.NumberColumn("Usage vs commit", format="%d%%"),
            "usage_trend_90d_pct": st.column_config.NumberColumn("Usage trend (90d)", format="%+d%%"),
            "open_tickets": "Open tickets",
            "sev1_tickets_90d": "Sev-1 (90d)",
            "sponsor_status": "Sponsor",
            "days_since_sponsor_call": st.column_config.NumberColumn("Days since sponsor call"),
            "champion_engagement": "Champion",
            "live_use_cases": st.column_config.NumberColumn("Live use cases"),
            "last_survey_score": st.column_config.NumberColumn("Survey (0-10)"),
            "planted_pattern": "Planted pattern",
            "csm_note": st.column_config.TextColumn("CSM note", width="large"),
        },
    )

# ---- Tab 3: Account page with usage over time ----
with account_tab:
    if shown.empty:
        st.info("No accounts match the filters.")
    else:
        picked_name = st.selectbox("Pick an account", sorted(shown["account_name"]))
        account = shown[shown["account_name"] == picked_name].iloc[0]

        st.subheader(account["account_name"])
        st.caption(f"{account['segment']} · {account['contract_type']} contract · "
                   f"Sponsor: {account['exec_sponsor']} ({account['exec_sponsor_title']}) · "
                   f"Planted pattern: {account['planted_pattern']}")

        # Key facts about the account
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("ARR", f"${account['arr_usd']:,.0f}")
        col2.metric("Renews in", f"{account['days_to_renewal']} days")
        col3.metric("Seats used", "n/a" if pd.isna(account["seat_use_pct"]) else f"{account['seat_use_pct']:.0f}%")
        col4.metric("Champion", account["champion_engagement"])
        col5.metric("Live use cases", account["live_use_cases"])
        st.info(f"CSM note: {account['csm_note']}")

        # 12 months of usage
        history = monthly[monthly["account_id"] == account["account_id"]].set_index("month")
        left, right = st.columns(2)
        with left:
            st.markdown("**Tokens per month by model tier (millions)**")
            st.line_chart(history[["tokens_small_m", "tokens_medium_m", "tokens_large_m"]].rename(
                columns={"tokens_small_m": "Small", "tokens_medium_m": "Medium", "tokens_large_m": "Large"}))
            st.markdown("**Cache hit rate (%)**")
            st.line_chart(history["cache_hit_rate_pct"])
        with right:
            st.markdown("**Overage charged per month ($)**")
            if history["overage_usd"].sum() > 0:
                st.bar_chart(history["overage_usd"])
            else:
                st.info("No overage in the last 12 months.")
            st.markdown("**API error rate (%)**")
            st.line_chart(history["api_error_rate_pct"])

"""
Personal Expense and Budget Analysis - Web App (Streamlit)
Subject: Exploratory Data Analysis

Run:  python -m streamlit run app.py
"""

import os
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

DATA_FILE = "transactions.csv"
BUDGET_FILE = "budgets.csv"
COLUMNS = ["date", "type", "category", "description", "amount", "payment_method"]
PAYMENT_METHODS = ["UPI", "Cash", "Credit Card", "Debit Card", "Net Banking", "Other"]

st.set_page_config(page_title="Expense & Budget Analyzer", page_icon="💰", layout="wide")


# ---------------- storage ----------------
def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    return pd.DataFrame(columns=COLUMNS)


def save_data(df):
    df.to_csv(DATA_FILE, index=False)


def load_budgets():
    if os.path.exists(BUDGET_FILE):
        return pd.read_csv(BUDGET_FILE)
    return pd.DataFrame(columns=["category", "budget"])


def save_budgets(b):
    b.to_csv(BUDGET_FILE, index=False)


# ---------------- cleaning (vectorized string operations) ----------------
def standardize_category(series):
    return (series.astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
            .str.title())


def clean(df):
    d = df.copy()
    d["category"] = standardize_category(d["category"])
    d["description"] = d["description"].astype(str).str.strip()
    d["payment_method"] = d["payment_method"].astype(str).str.strip()
    d["type"] = d["type"].astype(str).str.strip().str.title()
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    d["amount"] = pd.to_numeric(d["amount"], errors="coerce")
    d = d.dropna(subset=["date", "amount"])
    d["month"] = d["date"].dt.to_period("M").astype(str)
    return d


SAMPLE = [
    ("2026-10-01", "Income", "salary", "Part-time pay", 20000, "UPI"),
    ("2026-10-03", "Expense", "  food ", "Lunch and groceries", 3500, "Cash"),
    ("2026-10-05", "Expense", "TRANSPORT", "Metro card", 1200, "UPI"),
    ("2026-10-10", "Expense", "Entertainment", "Movie", 1500, "Credit Card"),
    ("2026-10-15", "Expense", "shopping", "Clothes", 4000, "Credit Card"),
    ("2026-11-01", "Income", "Salary", "Part-time pay", 20000, "UPI"),
    ("2026-11-04", "Expense", "Food", "Groceries", 5200, "UPI"),
    ("2026-11-09", "Expense", "transport", "Cab rides", 2100, "UPI"),
    ("2026-11-12", "Expense", "entertainment", "Subscriptions", 2500, "Credit Card"),
    ("2026-11-20", "Expense", "Shopping", "Online order", 5500, "Credit Card"),
    ("2026-12-01", "Income", "Salary", "Part-time pay", 20000, "UPI"),
    ("2026-12-03", "Expense", "FOOD", "Eating out", 4800, "Debit Card"),
    ("2026-12-06", "Expense", "Transport", "Fuel", 1500, "Cash"),
    ("2026-12-08", "Expense", "Entertainment", "Concert", 3000, "Credit Card"),
]

# ---------------- session state ----------------
if "df" not in st.session_state:
    st.session_state.df = load_data()
if "budgets" not in st.session_state:
    st.session_state.budgets = load_budgets()

st.title("💰 Personal Expense & Budget Analyzer")
st.caption("Enter your transactions, set budgets, and see where your money goes.")

tab_add, tab_budget, tab_dash, tab_data = st.tabs(
    ["➕ Add Transaction", "🎯 Budgets", "📊 Dashboard", "🗂️ All Data"]
)

# ---------------- TAB 1: add transaction ----------------
with tab_add:
    st.subheader("Add a transaction")
    with st.form("add_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        t_date = c1.date_input("Transaction date", value=date.today())
        t_type = c2.radio("Type", ["Expense", "Income"], horizontal=True)
        c3, c4 = st.columns(2)
        t_cat = c3.text_input("Expense category", placeholder="e.g. Food, Rent, Salary")
        t_amt = c4.number_input("Amount", min_value=0.0, step=100.0, format="%.2f")
        t_desc = st.text_input("Description", placeholder="e.g. Lunch with friends")
        t_pay = st.selectbox("Payment method", PAYMENT_METHODS)
        submitted = st.form_submit_button("Add transaction", type="primary")

    if submitted:
        if not t_cat.strip():
            st.error("Please enter a category.")
        elif t_amt <= 0:
            st.error("Amount must be greater than zero.")
        else:
            row = pd.DataFrame([{
                "date": t_date.strftime("%Y-%m-%d"), "type": t_type,
                "category": t_cat, "description": t_desc,
                "amount": t_amt, "payment_method": t_pay,
            }])
            st.session_state.df = pd.concat([st.session_state.df, row], ignore_index=True)
            save_data(st.session_state.df)
            st.success("Transaction added!")

    st.divider()
    if st.button("Load sample data (for demo)"):
        sample = pd.DataFrame(SAMPLE, columns=COLUMNS)
        st.session_state.df = pd.concat([st.session_state.df, sample], ignore_index=True)
        save_data(st.session_state.df)
        for cat, amt in [("Food", 8000), ("Entertainment", 2000), ("Shopping", 4000), ("Transport", 2500)]:
            b = st.session_state.budgets
            if cat not in b["category"].values:
                st.session_state.budgets = pd.concat(
                    [b, pd.DataFrame([{"category": cat, "budget": amt}])], ignore_index=True)
        save_budgets(st.session_state.budgets)
        st.success("Sample data and budgets loaded. Check the Dashboard tab.")

# ---------------- TAB 2: budgets ----------------
with tab_budget:
    st.subheader("Monthly budget per category")
    with st.form("budget_form", clear_on_submit=True):
        b1, b2 = st.columns(2)
        b_cat = b1.text_input("Category", placeholder="e.g. Food")
        b_amt = b2.number_input("Monthly budget", min_value=0.0, step=500.0, format="%.2f")
        b_sub = st.form_submit_button("Set budget", type="primary")
    if b_sub:
        if not b_cat.strip() or b_amt <= 0:
            st.error("Enter a category and a budget above zero.")
        else:
            cat = standardize_category(pd.Series([b_cat]))[0]
            b = st.session_state.budgets
            b = b[b["category"] != cat]
            st.session_state.budgets = pd.concat(
                [b, pd.DataFrame([{"category": cat, "budget": b_amt}])], ignore_index=True)
            save_budgets(st.session_state.budgets)
            st.success(f"Budget for {cat} set to {b_amt:,.0f}.")

    if st.session_state.budgets.empty:
        st.info("No budgets yet.")
    else:
        st.dataframe(st.session_state.budgets, hide_index=True)
        if st.button("Clear all budgets"):
            st.session_state.budgets = pd.DataFrame(columns=["category", "budget"])
            save_budgets(st.session_state.budgets)
            st.rerun()

# ---------------- TAB 3: dashboard ----------------
with tab_dash:
    if st.session_state.df.empty:
        st.info("No data yet. Add a transaction or load the sample data from the first tab.")
    else:
        d = clean(st.session_state.df)
        months = sorted(d["month"].unique())
        choice = st.selectbox("Month", ["All months"] + months)
        view = d if choice == "All months" else d[d["month"] == choice]

        income = view.loc[view["type"] == "Income", "amount"].sum()
        expense = view.loc[view["type"] == "Expense", "amount"].sum()
        savings = income - expense
        m1, m2, m3 = st.columns(3)
        m1.metric("Total income", f"{income:,.0f}")
        m2.metric("Total expenses", f"{expense:,.0f}")
        m3.metric("Savings", f"{savings:,.0f}",
                  delta=f"{(savings / income * 100):.0f}% of income" if income else None)

        # monthly income, expenses, savings
        st.subheader("Monthly income, expenses and savings")
        monthly = d.pivot_table(index="month", columns="type", values="amount",
                                aggfunc="sum", fill_value=0)
        for col in ("Income", "Expense"):
            if col not in monthly.columns:
                monthly[col] = 0
        monthly["Savings"] = monthly["Income"] - monthly["Expense"]
        st.dataframe(monthly[["Income", "Expense", "Savings"]])

        exp_all = d[d["type"] == "Expense"]
        if exp_all.empty:
            st.warning("No expenses recorded yet.")
        else:
            # pivot table
            st.subheader("Monthly expense summary (pivot table)")
            pivot = exp_all.pivot_table(index="month", columns="category", values="amount",
                                        aggfunc="sum", fill_value=0)
            pivot["Total"] = pivot.sum(axis=1)
            st.dataframe(pivot)

            # budget check
            st.subheader("Budget check")
            budgets = dict(zip(st.session_state.budgets["category"],
                               st.session_state.budgets["budget"]))
            rows = []
            pv = pivot.drop(columns="Total")
            if choice != "All months":
                pv = pv.loc[[choice]] if choice in pv.index else pv.iloc[0:0]
            for month, r in pv.iterrows():
                for cat, spent in r.items():
                    lim = budgets.get(cat)
                    if lim is not None and spent > lim:
                        rows.append({"Month": month, "Category": cat, "Spent": spent,
                                     "Budget": lim, "Over by": spent - lim})
            if not budgets:
                st.info("Set budgets in the Budgets tab to see over-budget categories.")
            elif rows:
                st.error(f"{len(rows)} budget overrun(s) found - possible unnecessary spending:")
                st.dataframe(pd.DataFrame(rows), hide_index=True)
            else:
                st.success("All categories are within budget.")

            # charts
            st.subheader("Visualizations")
            view_exp = view[view["type"] == "Expense"]
            ch1, ch2 = st.columns(2)

            with ch1:
                totals = view_exp.groupby("category")["amount"].sum()
                if totals.sum() > 0:
                    fig, ax = plt.subplots(figsize=(5, 4))
                    ax.pie(totals, labels=totals.index, autopct="%1.1f%%", startangle=90)
                    ax.set_title("Expenses by category")
                    st.pyplot(fig)

            with ch2:
                fig, ax = plt.subplots(figsize=(5, 4))
                monthly[["Income", "Expense"]].plot(kind="bar", ax=ax)
                ax.set_title("Monthly income vs expenses")
                ax.set_xlabel("Month")
                ax.set_ylabel("Amount")
                ax.tick_params(axis="x", rotation=0)
                st.pyplot(fig)

            avg = pivot.drop(columns="Total").mean()
            comp = pd.DataFrame({"Avg monthly spend": avg})
            if budgets:
                comp["Budget"] = pd.Series(budgets).reindex(comp.index)
            fig, ax = plt.subplots(figsize=(10, 4))
            comp.plot(kind="bar", ax=ax)
            ax.set_title("Average monthly spend vs budget by category")
            ax.set_xlabel("Category")
            ax.set_ylabel("Amount")
            ax.tick_params(axis="x", rotation=0)
            st.pyplot(fig)

# ---------------- TAB 4: all data ----------------
with tab_data:
    st.subheader("All transactions")
    if st.session_state.df.empty:
        st.info("Nothing here yet.")
    else:
        cleaned = clean(st.session_state.df)
        st.caption("Shown after standardizing category names. Original data is kept in transactions.csv.")
        st.dataframe(cleaned.drop(columns="month"), hide_index=True)
        if st.button("Delete ALL transactions"):
            st.session_state.df = pd.DataFrame(columns=COLUMNS)
            save_data(st.session_state.df)
            st.rerun()

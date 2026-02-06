import streamlit as st
import pandas as pd
import random
import plotly.express as px
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(page_title="Apex Trading Factory", layout="wide")

# --- CUSTOM CSS FOR UI/UX ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #1e2130; padding: 15px; border-radius: 10px; border: 1px solid #3e4253; }
    </style>
    """, unsafe_allow_html=True)


# --- SIMULATION ENGINE ---
def run_simulation(num_accounts, win_rate, take_profit, stop_loss, max_drawdown, profit_target):
    all_trades_log = []
    account_summaries = []
    total_funded = 0
    total_blown = 0

    for account_id in range(1, num_accounts + 1):
        balance = 0
        max_balance = 0
        trailing_threshold = -max_drawdown
        trail_cap = 100
        status = "ACTIVE"
        day, wins_today, losses_today = 1, 0, 0
        gross_profit, gross_loss, total_wins, total_losses = 0, 0, 0, 0
        min_distance_to_death = max_drawdown

        for trade_num in range(1, 1001):  # Limit trades per account
            # Trade Logic
            if random.random() < (win_rate / 100):
                result, pnl = "WIN", take_profit
                gross_profit += take_profit
                total_wins += 1
                wins_today += 1
            else:
                result, pnl = "LOSS", -stop_loss
                gross_loss += stop_loss
                total_losses += 1
                losses_today += 1

            balance += pnl
            if balance > max_balance:
                max_balance = balance

            # Apex Trailing Logic
            theoretical_floor = max_balance - max_drawdown
            if theoretical_floor > trail_cap: theoretical_floor = trail_cap
            if theoretical_floor > trailing_threshold: trailing_threshold = theoretical_floor

            distance_to_death = balance - trailing_threshold
            min_distance_to_death = min(min_distance_to_death, distance_to_death)

            if balance <= trailing_threshold:
                status = "BLOWN"
            elif balance >= profit_target:
                status = "PASSED"

            all_trades_log.append({
                "Account": f"Acc_{account_id}", "Trade": trade_num, "Balance": balance,
                "Floor": trailing_threshold, "Status": status
            })

            if status != "ACTIVE": break

            # Daily constraints
            if losses_today >= 1 or wins_today >= 3:
                day += 1
                wins_today, losses_today = 0, 0

        if status == "PASSED":
            total_funded += 1
        else:
            total_blown += 1

        account_summaries.append({
            "Account": f"Acc_{account_id}",
            "Status": status,
            "Days": day,
            "Final Balance": balance,
            "Safety Buffer": min_distance_to_death
        })

    return pd.DataFrame(all_trades_log), pd.DataFrame(account_summaries), total_funded, total_blown


# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Simulation Settings")
num_accs = st.sidebar.slider("Number of Accounts", 1, 100, 20)
wr = st.sidebar.slider("Win Rate (%)", 0, 100, 85)
tp = st.sidebar.number_input("Take Profit ($)", value=100)
sl = st.sidebar.number_input("Stop Loss ($)", value=400)
mdd = st.sidebar.number_input("Max Drawdown ($)", value=2500)
pt = st.sidebar.number_input("Profit Target ($)", value=4000)

if st.sidebar.button("🚀 Run Factory Simulation"):
    df_trades, df_summary, funded, blown = run_simulation(num_accs, wr, tp, sl, mdd, pt)
    survival_rate = (funded / num_accs) * 100

    # --- TOP METRICS ---
    st.title("🏭 Apex Factory Report")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Survival Rate", f"{survival_rate}%")
    col2.metric("Passed", funded)
    col3.metric("Blown", blown)
    col4.metric("Avg. Days to Pass", round(df_summary[df_summary['Status'] == 'PASSED']['Days'].mean(), 1))

    # --- VERDICT ---
    if survival_rate > 80:
        st.success("🚀 **VERDICT: GOLD MINE.** This is a printed salary.")
    elif survival_rate > 50:
        st.warning("⚠️ **VERDICT: RISKY.** You will lose half your fleet.")
    else:
        st.error("🛑 **VERDICT: DEATH TRAP.** Do not trade this.")

    # --- VISUALS ---
    st.subheader("📈 Account Growth Trajectories")
    fig = px.line(df_trades, x="Trade", y="Balance", color="Account",
                  title="Equity Curves (All Accounts)", template="plotly_dark")
    # Add a horizontal line for target
    fig.add_hline(y=pt, line_dash="dot", line_color="green", annotation_text="Target")
    st.plotly_chart(fig, use_container_width=True)

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("📊 Status Distribution")
        fig_pie = px.pie(df_summary, names='Status', color='Status',
                         color_discrete_map={'PASSED': '#2ecc71', 'BLOWN': '#e74c3c'})
        st.plotly_chart(fig_pie)

    with col_b:
        st.subheader("🛡️ Safety Buffer Analysis")
        fig_hist = px.histogram(df_summary, x="Safety Buffer", nbins=10,
                                title="Min Distance to Death", color_discrete_sequence=['#f1c40f'])
        st.plotly_chart(fig_hist)

    # --- DATA TABLES ---
    st.subheader("📋 Account Scorecard")
    st.dataframe(df_summary, use_container_width=True)
else:
    st.info("Adjust the settings in the sidebar and click 'Run Simulation' to begin.")
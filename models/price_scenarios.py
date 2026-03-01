import pandas as pd
import numpy as np
import os

# ------------------------------------------------------------
# Filter and aggregate data for chart visualization
# ------------------------------------------------------------
# - Filters by CET date range
# - Aggregates generation and demand
# - Computes mean price per hour
# - Returns JSON-ready structure
# ------------------------------------------------------------

# Determine project base directory dynamically
# (ensures script works regardless of execution location)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
file_path = os.path.join(BASE_DIR, "data", "data_2.csv")

def load_price_scenarios():
    # ------------------------------------------------------------
    # Load price scenario dataset
    # ------------------------------------------------------------
    # - Reads CSV file
    # - Converts first column to datetime
    # - Sets datetime column as index
    # - Returns DataFrame of scenarios
    # ------------------------------------------------------------
    df = pd.read_csv(file_path)
    df.iloc[:, 0] = pd.to_datetime(df.iloc[:, 0])
    df = df.set_index(df.columns[0])
    return df


def expected_value_on_date(df, date="2020-04-01"):
    # ------------------------------------------------------------
    # Compute expected price on a specific date
    # ------------------------------------------------------------
    # - Extracts all scenario prices for given date
    # - Returns mean (expected value under equal probability)
    # ------------------------------------------------------------
    prices = df.loc[date]
    return prices.mean()


def perfect_trading_profit(price_series):
    # ------------------------------------------------------------
    # Perfect Foresight Trading Strategy (Profit Only)
    # ------------------------------------------------------------
    # Assumptions:
    # - Unlimited liquidity
    # - No transaction costs
    # - Can buy/sell 1 unit
    # - Perfect knowledge of tomorrow's price
    # Strategy:
    # - Buy if tomorrow's price is higher
    # - Sell if price increased from yesterday
    # ------------------------------------------------------------

    profit = 0
    holding = False
    buy_price = 0

    n = len(price_series)

    for i in range(n):

        today = price_series.iloc[i]

        # -------------------------
        # 1️⃣ SELL if price dropped
        # -------------------------
        if i > 0:
            yesterday = price_series.iloc[i - 1]

            if holding and today > yesterday:
                profit += today - buy_price
                holding = False

        # -------------------------
        # 2️⃣ BUY if tomorrow higher
        # -------------------------
        if i < n - 1:
            tomorrow = price_series.iloc[i + 1]

            if not holding and tomorrow > today:
                buy_price = today
                holding = True

    # -------------------------
    # 3️⃣ Force sell last day
    # -------------------------
    if holding:
        profit += price_series.iloc[-1] - buy_price

    return round(profit, 2)

def perfect_trading_detailed(price_series):
    # ------------------------------------------------------------
    # Perfect Foresight Trading Strategy (Detailed Log)
    # ------------------------------------------------------------
    # Same logic as perfect_trading_profit(),
    # but returns structured daily trade history for javascript
    # including cumulative profit tracking.
    # ------------------------------------------------------------

    holding = False
    buy_price = 0
    cumulative_profit = 0

    results = []
    n = len(price_series)

    for i in range(n):

        date = price_series.index[i]
        today = price_series.iloc[i]

        day_record = {
            "date": date.strftime("%Y-%m-%d"),
            "price": float(today),
            "actions": []
        }

        # -------------------------
        # 1️⃣ SELL if price increased from yesterday
        # -------------------------
        if i > 0:
            yesterday = price_series.iloc[i - 1]

            if holding and today > yesterday:
                trade_profit = float(today - buy_price)
                cumulative_profit += trade_profit
                holding = False

                day_record["actions"].append({
                    "type": "sell",
                    "buy_price": round(buy_price, 2),
                    "sell_price": round(float(today), 2),
                    "trade_profit": round(trade_profit, 2),
                    "cumulative_profit": round(cumulative_profit, 2)
                })

        # -------------------------
        # 2️⃣ BUY if tomorrow higher
        # -------------------------
        if i < n - 1:
            tomorrow = price_series.iloc[i + 1]

            if not holding and tomorrow > today:
                buy_price = today
                holding = True

                day_record["actions"].append({
                    "type": "buy",
                    "buy_price": round(float(today), 2),
                    "cumulative_profit": round(cumulative_profit, 2)
                })

        results.append(day_record)

    # -------------------------
    # 3️⃣ Force sell last day
    # -------------------------
    if holding:
        last_price = price_series.iloc[-1]
        trade_profit = float(last_price - buy_price)
        cumulative_profit += trade_profit

        results[-1]["actions"].append({
            "type": "sell",
            "buy_price": round(buy_price, 2),
            "sell_price": round(float(last_price), 2),
            "trade_profit": round(trade_profit, 2),
            "cumulative_profit": round(cumulative_profit, 2)
        })

    return results

def calculate_all_profits(df):
    # ------------------------------------------------------------
    # Calculate perfect trading profit for all scenarios
    # ------------------------------------------------------------
    # - Applies strategy to each scenario column
    # - Returns:
    #     profits per scenario
    #     best-performing scenario
    # ------------------------------------------------------------

    profits = {}

    for col in df.columns:
        profits[col] = perfect_trading_profit(df[col])

    best_scenario = max(profits, key=profits.get)

    return profits, best_scenario


def call_option_value(df, strike=55, date="2020-04-01"):
    # ------------------------------------------------------------
    # Value European Call Option (Scenario-Based)
    # ------------------------------------------------------------
    # Payoff = max(price - strike, 0)
    # Expected value = average payoff across scenarios
    # ------------------------------------------------------------

    prices = df.loc[date]
    payoffs = np.maximum(prices - strike, 0)
    return round(payoffs.mean(), 2)
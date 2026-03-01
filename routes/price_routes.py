from flask import Blueprint, render_template
from models.price_scenarios import (
    load_price_scenarios,
    expected_value_on_date,
    perfect_trading_profit,
    calculate_all_profits,
    call_option_value,
    perfect_trading_detailed
)

# ============================================================
# Price Scenario Routes (Flask Blueprint)
# ------------------------------------------------------------
# Responsibilities:
# - Load simulated price scenarios
# - Compute expected values
# - Evaluate trading strategy performance
# - Value call option
# - Serve interactive scenario visualization
# ============================================================

price_bp = Blueprint("price", __name__)

# Load all price scenarios into memory
df = load_price_scenarios()

# Compute expected price on default valuation date
expected_value = expected_value_on_date(df)
# Evaluate perfect trading profit for specific scenario
scenario_77_profit = perfect_trading_profit(df["Scenarij_77"])
# Compute profits for all scenarios and find best one
all_profits, best_scenario = calculate_all_profits(df)
# Compute European call option value (scenario-based)
option_value = call_option_value(df)

# ------------------------------------------------------------
# Price Scenario Dashboard Page
# ------------------------------------------------------------
# Prepares:
# - Raw scenario data
# - Trading details
# - Performance metrics
# For frontend visualization
# ------------------------------------------------------------
@price_bp.route("/price-scenarios")
def price_page():

    scenarios_dict = {}
    trading_details = {}

    for col in df.columns:
        scenarios_dict[col] = df[col].tolist()
        trading_details[col] = perfect_trading_detailed(df[col])

    scenario_dates = df.index.strftime("%Y-%m-%d").tolist()

    return render_template(
        "price.html",
        expected_value=round(expected_value, 2),
        scenario_77_profit=scenario_77_profit,
        best_scenario=best_scenario,
        best_profit=all_profits[best_scenario],
        option_value=option_value,

        scenarios_dict=scenarios_dict,
        scenario_dates=scenario_dates,
        scenario_names=list(df.columns),
        trading_details=trading_details   # 👈 NEW
    )
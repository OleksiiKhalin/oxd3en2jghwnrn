from flask import Blueprint, render_template, request, jsonify
from models.energy_market import (
    load_market_data,
    calculate_statistics,
    filter_chart_data,
    check_and_fix_generation_data
)
import pandas as pd
import os

# ============================================================
# Energy Market Routes (Flask Blueprint)
# ------------------------------------------------------------
# Responsibilities:
# - Load and clean market dataset
# - Apply DST & quality checks
# - Compute statistics
# - Serve interactive chart data
# ============================================================


# Determine project root directory dynamically
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
file_path = os.path.join(BASE_DIR, "data", "data_1.csv")

market_bp = Blueprint("market", __name__)

df = load_market_data(file_path)

# ✅ Apply quality check
df, fix_info = check_and_fix_generation_data(df)

stats = calculate_statistics(df)

# ------------------------------------------------------------
# Market Dashboard Page
# ------------------------------------------------------------
# Provides statistics and date boundaries for UI
# ------------------------------------------------------------
@market_bp.route("/market")
def market_page():

    min_date = df["timestamp"].min().strftime("%Y-%m-%d")
    max_date = df["timestamp"].max().strftime("%Y-%m-%d")

    return render_template(
        "market.html",
        min_date=min_date,
        max_date=max_date,
        default_start="2019-07-01",
        default_end="2019-07-31",
        fix_info=fix_info,
        **stats
    )


# ------------------------------------------------------------
# Chart Data Endpoint (AJAX)
# ------------------------------------------------------------
# Receives UTC date range from frontend,
# converts to CET, and returns aggregated data
# ------------------------------------------------------------
@market_bp.route("/market/chart-data", methods=["POST"])
def chart_data():
    start = pd.to_datetime(request.json["start"], utc=True)
    end = pd.to_datetime(request.json["end"], utc=True)

    # Convert to CET
    start = start.tz_convert("Europe/Ljubljana")
    end = end.tz_convert("Europe/Ljubljana")

    data = filter_chart_data(df, start, end)

    return jsonify(data)
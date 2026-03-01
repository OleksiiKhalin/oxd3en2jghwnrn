import pandas as pd
from helpers.handle_dst import find_cet_dst_transitions, apply_cet_dst_handling, remove_cet_dst_handling, \
    add_utc_series_column, update_cet

# ============================================================
# Energy Market Data Processing Module
# ------------------------------------------------------------
# Responsibilities:
# - Load and standardize raw market CSV data
# - Clean generation data (DST, missing, duplicates)
# - Generate aligned UTC timestamps
# - Calculate yearly energy statistics
# - Prepare data for chart visualization
# ============================================================

def load_market_data(filepath):
    # ------------------------------------------------------------
    # Load and normalize raw energy market CSV file
    # ------------------------------------------------------------
    # - Renames columns to standardized names
    # - Converts timestamp column to datetime
    # - Converts consumption to MWh
    # - Derives calendar attributes (year, month, hour, weekday)
    # ------------------------------------------------------------
    df = pd.read_csv(filepath)

    df = df.rename(columns={df.columns[0]: "timestamp"})
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    df = df.rename(columns={
        df.columns[1]: "price",
        df.columns[2]: "solar",
        df.columns[3]: "hydro",
        df.columns[4]: "wind",
        df.columns[5]: "nuclear",
        df.columns[6]: "lignite",
        df.columns[7]: "consumption"
    })

    # convert to MWh
    df["consumption"] = df["consumption"]/1000

    df["year"] = df["timestamp"].dt.year
    df["month"] = df["timestamp"].dt.month
    df["hour"] = df["timestamp"].dt.hour
    df["weekday"] = df["timestamp"].dt.weekday

    return df


def check_and_fix_generation_data(df):
    # ------------------------------------------------------------
    # Validate and clean generation dataset
    # ------------------------------------------------------------
    # Steps:
    # 1) Handle DST inconsistencies using handle_dst
    # 2) Fix missing generation values
    # 3) Fix zero-generation anomalies
    # 4) Remove duplicate timestamps
    # 5) Regenerate aligned UTC/CET timeline using handle_dst
    # ------------------------------------------------------------

    df = df.copy()

    df = apply_cet_dst_handling(df)

    generation_cols = ["solar", "hydro", "wind", "nuclear", "lignite"]

    missing_fixed = []
    zero_gen_fixed = []
    duplicates_removed = []

    # -----------------------
    # 2️⃣ Detect missing values
    # -----------------------
    missing_mask = df[generation_cols].isna().any(axis=1)

    if missing_mask.any():
        missing_fixed = df.loc[missing_mask, "timestamp"].astype(str).tolist()
        df[generation_cols] = df[generation_cols].ffill()

    # -----------------------
    # 3️⃣ Detect zero total generation
    # -----------------------
    total_generation = df[generation_cols].sum(axis=1)
    zero_mask = total_generation == 0

    if zero_mask.any():
        zero_gen_fixed = df.loc[zero_mask, "timestamp"].astype(str).tolist()
        df.loc[zero_mask, generation_cols] = df[generation_cols].ffill()

    df = remove_cet_dst_handling(df)
    df = add_utc_series_column(df)
    df = update_cet(df)

    # -----------------------
    # 1️⃣ Detect and remove duplicate timestamps
    # -----------------------
    duplicate_mask = df.duplicated(subset="utc_generated", keep="first")

    if duplicate_mask.any():
        duplicates_removed = df.loc[duplicate_mask, "utc_generated"].astype(str).tolist()
        df = df.drop_duplicates(subset="utc_generated", keep="first")

    fix_info = {
        "duplicates_removed": duplicates_removed,
        "missing_hours_fixed": missing_fixed,
        "zero_generation_hours_fixed": zero_gen_fixed,
        "total_fixed_hours": len(
            set(missing_fixed + zero_gen_fixed)
        ),
        "total_duplicates_removed": len(duplicates_removed)
    }

    return df, fix_info

def calculate_statistics(df):
    # ------------------------------------------------------------
    # Calculate energy market statistics for 2019
    # ------------------------------------------------------------
    # - Baseload price (year + monthly)
    # - Peakload monthly prices (8-20h weekdays)
    # - Total & average generation per source
    # - Total consumption
    # - Weighted average consumer price
    # ------------------------------------------------------------

    df_2019 = df[df["year"] == 2019].copy()

    # Baseload = average price over all hours
    baseload_year = df_2019["price"].mean()
    baseload_month = df_2019.groupby("month")["price"].mean()

    # Peakload definition:
    # Weekdays (Mon–Fri), hours 08:00–19:59
    peak_mask = (
        (df_2019["hour"] >= 8) &
        (df_2019["hour"] < 20) &
        (df_2019["weekday"] < 5)
    )

    peakload_month = df_2019[peak_mask].groupby("month")["price"].mean()

    production_totals = df_2019[["solar","hydro","wind","nuclear","lignite"]].sum()
    consumption_total = df_2019["consumption"].sum() / 1000

    production_avg = df_2019[["solar","hydro","wind","nuclear","lignite"]].mean()
    # Weighted average price paid by consumer X
    weighted_sum = (df_2019["price"] * df_2019["consumption"]).sum()
    total_consumption = df_2019["consumption"].sum()

    consumption_avg = weighted_sum / total_consumption

    return {
        "baseload_year": round(baseload_year, 2),
        "baseload_month": baseload_month.round(2).to_dict(),
        "peakload_month": peakload_month.round(2).to_dict(),
        "production_totals": production_totals.round(2).to_dict(),
        "consumption_total": round(consumption_total,2),
        "production_avg": production_avg.round(2).to_dict(),
        "consumption_avg": round(consumption_avg,2)
    }


def filter_chart_data(df, start, end):
    # ------------------------------------------------------------
    # Filter and aggregate data for chart visualization
    # ------------------------------------------------------------
    # - Filters by CET date range
    # - Aggregates generation and demand
    # - Computes mean price per hour
    # - Returns JSON-ready structure
    # ------------------------------------------------------------

    mask = (df["cet_updated"] >= start) & (df["cet_updated"] <= end)
    filtered = df[mask]

    grouped = filtered.groupby("cet_updated").sum(numeric_only=True)


    return {
        "timestamps": grouped.index.strftime("%Y-%m-%d %H:%M").tolist(),

        # Generation
        "solar": grouped["solar"].tolist(),
        "hydro": grouped["hydro"].tolist(),
        "wind": grouped["wind"].tolist(),
        "nuclear": grouped["nuclear"].tolist(),
        "lignite": grouped["lignite"].tolist(),

        # Demand
        "demand": grouped["consumption"].tolist(),

        # Price (mean instead of sum!)
        "price": filtered.groupby("cet_updated")["price"].mean().tolist()
    }


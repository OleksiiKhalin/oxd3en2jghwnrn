import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import calendar

# ============================================================
# CET / DST Handling Utilities
# ------------------------------------------------------------
# This module provides helper functions to:
# - Detect DST transitions (CET/CEST)
# - Insert missing DST hour (March)
# - Flag duplicate DST hour (October)
# - Generate aligned UTC time series
# - Rebuild CET timestamps safely from UTC
# ============================================================

def find_cet_dst_transitions(years, tz_name="Europe/Ljubljana"):
    # ------------------------------------------------------------
    # Detect DST transition hours for given years (CET/CEST)
    # ------------------------------------------------------------
    # DST rules (Europe):
    # - Starts: Last Sunday of March at 02:00 (hour skipped)
    # - Ends:   Last Sunday of October at 02:00 (hour repeated)
    # ------------------------------------------------------------

    # ---------------------------------
    # Normalize input to iterable list of ints
    # ---------------------------------
    if isinstance(years, (int, np.integer)):
        years = [int(years)]

    elif isinstance(years, (list, tuple, set)):
        years = list(years)

    elif isinstance(years, np.ndarray):
        years = years.tolist()

    elif isinstance(years, pd.Series):
        years = years.tolist()

    else:
        raise TypeError(
            "Input must be int, list, tuple, set, numpy.ndarray, or pandas.Series"
        )

    # Dictionary to store DST transition timestamps per year
    results = {}

    for year in years:

        # --- LAST SUNDAY OF MARCH ---
        march_last_day = calendar.monthrange(year, 3)[1]
        march_last = datetime(year, 3, march_last_day)

        while march_last.weekday() != 6:  # Sunday
            march_last -= timedelta(days=1)

        missing_hour = datetime(year, 3, march_last.day, 2, 0)

        # --- LAST SUNDAY OF OCTOBER ---
        october_last_day = calendar.monthrange(year, 10)[1]
        october_last = datetime(year, 10, october_last_day)

        while october_last.weekday() != 6:
            october_last -= timedelta(days=1)

        duplicate_hour = datetime(year, 10, october_last.day, 2, 0)

        results[year] = {
            "dst_start_missing_hour": missing_hour,
            "dst_end_duplicate_hour": duplicate_hour
        }

    return results

def apply_cet_dst_handling(df, year_col="year", ts_col="timestamp", tz_name="Europe/Ljubljana"):
    # ------------------------------------------------------------
    # Applies CET DST corrections to dataframe
    # ------------------------------------------------------------
    # - Inserts artificial missing hour (March DST start)
    # - Flags duplicated hour (October DST end)
    # ------------------------------------------------------------

    df = df.copy()

    # Initialize flags
    df["missing_hour_inserted"] = 0
    df["duplicate_hour_flag"] = 0

    # Get unique years
    years = df[year_col].unique()
    transitions = find_cet_dst_transitions(years, tz_name)

    rows_to_insert = []

    for year in years:

        missing_hour = transitions[year]["dst_start_missing_hour"]
        duplicate_hour = transitions[year]["dst_end_duplicate_hour"]

        year_mask = df[year_col] == year
        df_year = df[year_mask]

        # -------------------------------------------------
        # 1️⃣ INSERT MISSING HOUR (if data exists before it)
        # -------------------------------------------------
        if (df_year[ts_col] < missing_hour).any():

            # Check if missing hour already exists
            if not (df_year[ts_col] == missing_hour).any():

                new_row = {col: 999 for col in df.columns}
                new_row[ts_col] = missing_hour
                new_row[year_col] = year
                new_row["missing_hour_inserted"] = 1
                new_row["duplicate_hour_flag"] = 0

                rows_to_insert.append(new_row)

        # -------------------------------------------------
        # 2️⃣ FLAG DUPLICATE HOUR (October 02:00)
        # -------------------------------------------------
        duplicate_mask = (
                (df[year_col] == year) &
                (df[ts_col] == duplicate_hour)
        )

        df.loc[duplicate_mask, "duplicate_hour_flag"] = 1

    # Insert missing rows
    if rows_to_insert:
        df = pd.concat([df, pd.DataFrame(rows_to_insert)], ignore_index=True)

    # Sort by timestamp
    df = df.sort_values(ts_col).reset_index(drop=True)

    return df

def remove_cet_dst_handling(
    df,
    missing_flag_col="missing_hour_inserted",
    duplicate_flag_col="duplicate_hour_flag"
):
    # ------------------------------------------------------------
    # Reverts DST adjustments
    # ------------------------------------------------------------
    # - Removes inserted missing-hour rows
    # - Drops DST flag columns
    # - Restores clean chronological dataframe
    # ------------------------------------------------------------

    df = df.copy()

    # ---------------------------------
    # 1️⃣ Remove inserted missing-hour rows
    # ---------------------------------
    if missing_flag_col in df.columns:
        df = df[df[missing_flag_col] != 1]

    # ---------------------------------
    # 2️⃣ Drop flag columns
    # ---------------------------------
    cols_to_drop = [
        col for col in [missing_flag_col, duplicate_flag_col]
        if col in df.columns
    ]

    df = df.drop(columns=cols_to_drop)

    # ---------------------------------
    # 3️⃣ Reset index and sort
    # ---------------------------------
    if "timestamp" in df.columns:
        df = df.sort_values("timestamp")

    df = df.reset_index(drop=True)

    return df

def add_utc_series_column(
    df,
    ts_col="timestamp",
    cet_tz="Europe/Ljubljana",
    new_col="utc_generated"
):
    # ------------------------------------------------------------
    # Generates continuous UTC time series column
    # ------------------------------------------------------------
    # - Converts CET timestamps to UTC
    # - Builds hourly UTC range
    # - Aligns range length with dataframe
    # ------------------------------------------------------------

    df = df.copy()
    df = df.sort_values(ts_col).reset_index(drop=True)

    # Ensure datetime
    df[ts_col] = pd.to_datetime(df[ts_col])

    # Localize if naive
    if df[ts_col].dt.tz is None:
        df[ts_col] = df[ts_col].dt.tz_localize(
            cet_tz,
            ambiguous="infer",
            nonexistent="shift_forward"
        )

    # ---------------------------------
    # 1️⃣ Get min/max in CET
    # ---------------------------------
    min_cet = df[ts_col].min()
    max_cet = df[ts_col].max()

    # ---------------------------------
    # 2️⃣ Convert to UTC
    # ---------------------------------
    min_utc = min_cet.tz_convert("UTC")
    max_utc = max_cet.tz_convert("UTC")

    # ---------------------------------
    # 3️⃣ Generate UTC range (+2 hours)
    # ---------------------------------
    utc_range = pd.date_range(
        start=min_utc,
        end=max_utc + pd.Timedelta(hours=2),
        freq="H",
        tz="UTC"
    )

    # ---------------------------------
    # 4️⃣ Trim if longer than dataframe
    # ---------------------------------
    if len(utc_range) > len(df):
        utc_range = utc_range[:len(df)]

    # ---------------------------------
    # 5️⃣ Insert as new column
    # ---------------------------------
    df[new_col] = utc_range

    return df

def update_cet(
    df,
    utc_col="utc_generated",
    cet_col="cet_updated",
    cet_tz="Europe/Ljubljana"
):
    # ------------------------------------------------------------
    # Reconstruct CET timestamps from UTC column
    # ------------------------------------------------------------
    # - Converts UTC → CET (DST aware)
    # - Rebuilds year/month/hour/weekday columns
    # ------------------------------------------------------------

    df = df.copy()

    # ---------------------------------
    # 1️⃣ Ensure UTC column is timezone aware
    # ---------------------------------
    df[utc_col] = pd.to_datetime(df[utc_col])

    if df[utc_col].dt.tz is None:
        df[utc_col] = df[utc_col].dt.tz_localize("UTC")

    # ---------------------------------
    # 2️⃣ Convert UTC → CET (DST safe)
    # ---------------------------------
    df[cet_col] = df[utc_col].dt.tz_convert(cet_tz)

    # ---------------------------------
    # 3️⃣ Derive updated calendar columns
    # ---------------------------------
    df["year"] = df[cet_col].dt.year
    df["month"] = df[cet_col].dt.month
    df["hour"] = df[cet_col].dt.hour
    df["weekday"] = df[cet_col].dt.weekday  # Monday=0, Sunday=6

    return df


if __name__ == "__main__":
    # Single year
    print(find_cet_dst_transitions(2025))

    # Multiple years
    print(find_cet_dst_transitions([2023, 2024, 2025]))
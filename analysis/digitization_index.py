# Scores each surveyed business on a Digitization Index and checks whether it
# actually correlates with self-reported revenue growth.
#
# usage: python digitization_index.py path/to/responses.csv

import sys

import pandas as pd
from scipy import stats

DIGITIZATION_COLUMNS = [
    "has_website",
    "accepts_digital_payment",
    "has_inventory_software",
    "active_social_media",
    "sells_online_platform",
]

REVENUE_TREND_SCORE = {
    "increased_significantly": 2,
    "increased_somewhat": 1,
    "stayed_same": 0,
    "decreased_somewhat": -1,
    "decreased_significantly": -2,
    "dont_know": None,
}

MIN_RESPONSES_FOR_CORRELATION = 10


def load_responses(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df[~df["response_id"].str.startswith("SAMPLE", na=False)]
    if df.empty:
        raise ValueError(
            "No real responses in this file, only SAMPLE rows. "
            "Go collect actual survey data before running this."
        )
    return df


def compute_digitization_index(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["digitization_index"] = (
        df[DIGITIZATION_COLUMNS].sum(axis=1) / len(DIGITIZATION_COLUMNS) * 100
    )
    return df


def correlate_with_revenue(df: pd.DataFrame) -> dict:
    """Returns the correlation result as a dict instead of printing, so this is
    actually testable. main() handles printing it."""
    df = df.copy()
    df["revenue_score"] = df["revenue_trend"].map(REVENUE_TREND_SCORE)
    valid = df.dropna(subset=["revenue_score", "digitization_index"])

    if len(valid) < MIN_RESPONSES_FOR_CORRELATION:
        return {
            "n": len(valid),
            "enough_data": False,
        }

    r, p = stats.pearsonr(valid["digitization_index"], valid["revenue_score"])
    by_sector = valid.groupby("sector")["digitization_index"].mean().round(1).sort_values(ascending=False)

    return {
        "n": len(valid),
        "enough_data": True,
        "pearson_r": round(float(r), 3),
        "p_value": round(float(p), 3),
        "mean_index_by_sector": by_sector.to_dict(),
    }


def main():
    if len(sys.argv) != 2:
        print("Usage: python digitization_index.py path/to/responses.csv")
        sys.exit(1)

    df = load_responses(sys.argv[1])
    df = compute_digitization_index(df)
    result = correlate_with_revenue(df)

    if not result["enough_data"]:
        print(
            f"Only {result['n']} valid responses, need at least "
            f"{MIN_RESPONSES_FOR_CORRELATION} for a meaningful correlation. "
            "Collect more data before drawing conclusions."
        )
        return

    print(f"n = {result['n']}")
    print(f"Pearson r (digitization index vs. revenue trend) = {result['pearson_r']}, p = {result['p_value']}")
    print("\nMean digitization index by sector:")
    for sector, mean_index in result["mean_index_by_sector"].items():
        print(f"  {sector}: {mean_index}")


if __name__ == "__main__":
    main()

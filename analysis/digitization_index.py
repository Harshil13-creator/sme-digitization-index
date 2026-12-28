# Scores each surveyed business on a Digitization Index and checks whether it
# actually correlates with self-reported revenue growth.
#
# usage: python digitization_index.py path/to/responses.csv

import sys

import numpy as np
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
    df = pd.read_csv(path, dtype={"response_id": "string"})
    required = {"response_id", "sector", "years_operating", "employees", "revenue_trend", *DIGITIZATION_COLUMNS}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    df["response_id"] = df["response_id"].str.strip()
    df = df[~df["response_id"].str.startswith("SAMPLE", na=False)]
    if df.empty:
        raise ValueError(
            "No real responses in this file, only SAMPLE rows. "
            "Go collect actual survey data before running this."
        )
    if df["response_id"].isna().any() or df["response_id"].eq("").any() or df["response_id"].duplicated().any():
        raise ValueError("Each real response needs a unique, nonempty response_id")
    if df["sector"].isna().any() or df["sector"].str.strip().eq("").any():
        raise ValueError("Each response needs a sector")
    df["sector"] = df["sector"].str.strip().str.lower().replace({"agro": "agriculture"})
    for column in ["years_operating", "employees"]:
        values = pd.to_numeric(df[column], errors="coerce")
        if values.isna().any() or not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"{column} must contain finite, nonnegative numbers")
        df[column] = values
    if not df["employees"].between(1, 50).all() or (df["employees"] % 1 != 0).any():
        raise ValueError("employees must be a whole number between 1 and 50")
    if not df["revenue_trend"].isin(REVENUE_TREND_SCORE).all():
        raise ValueError("revenue_trend must use a documented response code (use dont_know for unknown)")
    return df


def compute_digitization_index(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for column in DIGITIZATION_COLUMNS:
        values = pd.to_numeric(df[column], errors="coerce")
        invalid = (df[column].notna() & values.isna()) | (values.notna() & ~values.isin([0, 1]))
        if invalid.any():
            raise ValueError(f"{column} must be 0, 1, or missing")
        df[column] = values
    df["digitization_index"] = (
        df[DIGITIZATION_COLUMNS].sum(axis=1, min_count=len(DIGITIZATION_COLUMNS)) / len(DIGITIZATION_COLUMNS) * 100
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

    defined = valid["digitization_index"].nunique() > 1 and valid["revenue_score"].nunique() > 1
    r, p = stats.pearsonr(valid["digitization_index"], valid["revenue_score"]) if defined else (None, None)
    rho, spearman_p = stats.spearmanr(valid["digitization_index"], valid["revenue_score"]) if defined else (None, None)
    by_sector = valid.groupby("sector")["digitization_index"].mean().round(1).sort_values(ascending=False)

    return {
        "n": len(valid),
        "enough_data": True,
        "correlation_defined": defined,
        "pearson_r": round(float(r), 3) if defined else None,
        "p_value": float(p) if defined else None,
        "spearman_rho": round(float(rho), 3) if defined else None,
        "spearman_p_value": float(spearman_p) if defined else None,
        "mean_index_by_sector": by_sector.to_dict(),
    }


def adjusted_revenue_association(df: pd.DataFrame) -> dict:
    """Exploratory OLS on ordinal revenue scores, controlling for firm age and sector.

    Coefficients describe association, not a causal effect or percent revenue growth.
    Classical intervals assume independent, homoskedastic residuals.
    """
    frame = df.copy()
    frame["revenue_score"] = frame["revenue_trend"].map(REVENUE_TREND_SCORE)
    frame["years_operating"] = pd.to_numeric(frame["years_operating"], errors="coerce")
    frame = frame.dropna(subset=["revenue_score", "digitization_index", "years_operating", "sector"])
    frame = frame[np.isfinite(frame["years_operating"]) & frame["years_operating"].ge(0)]
    if len(frame) < MIN_RESPONSES_FOR_CORRELATION:
        return {"n": len(frame), "estimable": False, "reason": "Fewer than 10 complete responses"}
    sectors = pd.get_dummies(frame["sector"], prefix="sector", drop_first=True, dtype=float)
    design = pd.DataFrame({
        "intercept": 1.0,
        "digitization_per_20_points": frame["digitization_index"] / 20,
        "years_operating": frame["years_operating"],
    }, index=frame.index).join(sectors)
    x = design.to_numpy(dtype=float)
    y = frame["revenue_score"].to_numpy(dtype=float)
    if not np.isfinite(x).all() or np.linalg.matrix_rank(x) < x.shape[1] or len(y) <= x.shape[1]:
        return {"n": len(frame), "estimable": False, "reason": "Insufficient independent variation or residual degrees of freedom"}
    coefficients, *_ = np.linalg.lstsq(x, y, rcond=None)
    residuals = y - x @ coefficients
    degrees = len(y) - x.shape[1]
    covariance = (residuals @ residuals / degrees) * np.linalg.inv(x.T @ x)
    errors = np.sqrt(np.maximum(np.diag(covariance), 0))
    critical = stats.t.ppf(0.975, degrees)
    estimates = {}
    for name, coefficient, error in zip(design.columns, coefficients, errors):
        estimates[name] = {
            "coefficient": float(coefficient),
            "ci_95": [float(coefficient - critical * error), float(coefficient + critical * error)],
            "p_value": float(2 * stats.t.sf(abs(coefficient / error), degrees)) if error > 0 else None,
        }
    return {"n": len(frame), "estimable": True, "residual_df": degrees,
            "reference_sector": sorted(frame["sector"].unique())[0], "estimates": estimates}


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
            f"{MIN_RESPONSES_FOR_CORRELATION} complete observations before computing correlations. "
            "Collect more data before drawing conclusions."
        )
        return

    print(f"n = {result['n']}")
    if result["correlation_defined"]:
        print(f"Pearson r = {result['pearson_r']}, p = {result['p_value']:.4g}")
        print(f"Spearman rho = {result['spearman_rho']}, p = {result['spearman_p_value']:.4g}")
    else:
        print("Correlation is undefined: the index or revenue score has no variation.")
    print("\nMean digitization index by sector:")
    for sector, mean_index in result["mean_index_by_sector"].items():
        print(f"  {sector}: {mean_index}")
    adjusted = adjusted_revenue_association(df)
    print("\nAssociation adjusted for firm age and sector:")
    if adjusted["estimable"]:
        effect = adjusted["estimates"]["digitization_per_20_points"]
        print(f"  Revenue-score change per 20 index points: {effect['coefficient']:.3f}")
        print(f"  95% CI: {effect['ci_95'][0]:.3f} to {effect['ci_95'][1]:.3f}; n = {adjusted['n']}")
    else:
        print(f"  Not estimable: {adjusted['reason']}")
    print("\nExploratory associations only; self-reported ordinal outcomes and convenience sampling cannot establish causation.")


if __name__ == "__main__":
    main()

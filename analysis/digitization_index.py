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
    required = {
        "response_id", "sector", "years_operating", "employees", "revenue_trend",
        "is_inara_client", *DIGITIZATION_COLUMNS,
    }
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
    client_flag = pd.to_numeric(df["is_inara_client"], errors="coerce")
    if client_flag.isna().any() or not client_flag.isin([0, 1]).all():
        raise ValueError("is_inara_client must be 0 or 1 for every response, no exceptions")
    df["is_inara_client"] = client_flag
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
        "interviewer_bias_check": interviewer_bias_check(valid),
    }


def interviewer_bias_check(valid: pd.DataFrame) -> dict:
    """Compares Inara Tech clients against everyone else on both the index and the
    revenue outcome. If clients report meaningfully higher revenue trends for the
    same digitization level, that's consistent with them telling the interviewer
    (who is also their vendor) what he wants to hear -- a real threat here, not a
    textbook one, since recruitment runs partly through the same client list."""
    groups = {flag: g for flag, g in valid.groupby("is_inara_client")}
    clients, non_clients = groups.get(1.0), groups.get(0.0)
    if clients is None or non_clients is None or len(clients) < 3 or len(non_clients) < 3:
        return {"comparable": False, "reason": "Need at least 3 responses on each side of the client split"}
    index_t, index_p = stats.ttest_ind(clients["digitization_index"], non_clients["digitization_index"], equal_var=False)
    revenue_t, revenue_p = stats.ttest_ind(clients["revenue_score"], non_clients["revenue_score"], equal_var=False)
    return {
        "comparable": True,
        "n_clients": len(clients),
        "n_non_clients": len(non_clients),
        "mean_revenue_score_clients": round(float(clients["revenue_score"].mean()), 3),
        "mean_revenue_score_non_clients": round(float(non_clients["revenue_score"].mean()), 3),
        "revenue_score_gap_p_value": float(revenue_p),
        "mean_index_clients": round(float(clients["digitization_index"].mean()), 1),
        "mean_index_non_clients": round(float(non_clients["digitization_index"].mean()), 1),
        "index_gap_p_value": float(index_p),
    }


def adjusted_revenue_association(df: pd.DataFrame) -> dict:
    """Exploratory OLS on ordinal revenue scores, controlling for firm age, sector,
    and whether the respondent is an Inara Tech client.

    Coefficients describe association, not a causal effect or percent revenue growth.
    Classical intervals assume independent, homoskedastic residuals. The client flag
    is in here as a control, not an afterthought: if it comes out with a real effect,
    that's a sign the convenience sample is contaminated by interviewer bias, and the
    digitization coefficient next to it should be read with that in mind.
    """
    frame = df.copy()
    frame["revenue_score"] = frame["revenue_trend"].map(REVENUE_TREND_SCORE)
    frame["years_operating"] = pd.to_numeric(frame["years_operating"], errors="coerce")
    frame = frame.dropna(subset=["revenue_score", "digitization_index", "years_operating", "sector", "is_inara_client"])
    frame = frame[np.isfinite(frame["years_operating"]) & frame["years_operating"].ge(0)]
    if len(frame) < MIN_RESPONSES_FOR_CORRELATION:
        return {"n": len(frame), "estimable": False, "reason": "Fewer than 10 complete responses"}
    sectors = pd.get_dummies(frame["sector"], prefix="sector", drop_first=True, dtype=float)
    design = pd.DataFrame({
        "intercept": 1.0,
        "digitization_per_20_points": frame["digitization_index"] / 20,
        "years_operating": frame["years_operating"],
        "is_inara_client": frame["is_inara_client"],
    }, index=frame.index).join(sectors)
    x = design.to_numpy(dtype=float)
    y = frame["revenue_score"].to_numpy(dtype=float)
    if not np.isfinite(x).all() or np.linalg.matrix_rank(x) < x.shape[1] or len(y) <= x.shape[1]:
        return {"n": len(frame), "estimable": False, "reason": "Insufficient independent variation or residual degrees of freedom"}
    xtx_inv = np.linalg.inv(x.T @ x)
    coefficients, *_ = np.linalg.lstsq(x, y, rcond=None)
    residuals = y - x @ coefficients
    degrees = len(y) - x.shape[1]
    covariance = (residuals @ residuals / degrees) * xtx_inv
    errors = np.sqrt(np.maximum(np.diag(covariance), 0))
    critical = stats.t.ppf(0.975, degrees)
    estimates = {}
    for name, coefficient, error in zip(design.columns, coefficients, errors):
        estimates[name] = {
            "coefficient": float(coefficient),
            "ci_95": [float(coefficient - critical * error), float(coefficient + critical * error)],
            "p_value": float(2 * stats.t.sf(abs(coefficient / error), degrees)) if error > 0 else None,
        }
    return {
        "n": len(frame),
        "estimable": True,
        "residual_df": degrees,
        "reference_sector": sorted(frame["sector"].unique())[0],
        "estimates": estimates,
        "influence": influence_diagnostics(x, residuals, xtx_inv, response_ids=frame.get("response_id")),
    }


def influence_diagnostics(x: np.ndarray, residuals: np.ndarray, xtx_inv: np.ndarray, response_ids=None) -> dict:
    """Flags responses that are single-handedly swinging the regression. With a
    sample this small, OLS output that isn't checked for this isn't trustworthy --
    one business can otherwise carry the whole result."""
    n, p = x.shape
    leverage = np.einsum("ij,jk,ik->i", x, xtx_inv, x)
    mse = float(residuals @ residuals) / (n - p)
    with np.errstate(divide="ignore", invalid="ignore"):
        cooks_d = (residuals ** 2 / (p * mse)) * (leverage / (1 - leverage) ** 2)
    cooks_d = np.nan_to_num(cooks_d, nan=0.0, posinf=0.0)
    leverage_threshold = 2 * p / n
    cooks_threshold = 4 / n
    flagged_mask = (leverage > leverage_threshold) | (cooks_d > cooks_threshold)
    flagged_indices = np.flatnonzero(flagged_mask)
    ids = list(response_ids) if response_ids is not None else list(range(n))
    return {
        "n_flagged": int(flagged_mask.sum()),
        "flagged_response_ids": [str(ids[i]) for i in flagged_indices],
        "max_leverage": round(float(leverage.max()), 3),
        "max_cooks_distance": round(float(cooks_d.max()), 3),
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

    bias_check = result["interviewer_bias_check"]
    print("\nInara Tech client vs. non-client check (interviewer bias):")
    if bias_check["comparable"]:
        print(f"  clients (n={bias_check['n_clients']}): mean revenue score {bias_check['mean_revenue_score_clients']}")
        print(f"  non-clients (n={bias_check['n_non_clients']}): mean revenue score {bias_check['mean_revenue_score_non_clients']}")
        print(f"  gap p-value: {bias_check['revenue_score_gap_p_value']:.3g} "
              f"({'flag this before trusting the main result' if bias_check['revenue_score_gap_p_value'] < 0.1 else 'no strong sign of it here'})")
    else:
        print(f"  Not checkable yet: {bias_check['reason']}")

    adjusted = adjusted_revenue_association(df)
    print("\nAssociation adjusted for firm age, sector, and client status:")
    if adjusted["estimable"]:
        effect = adjusted["estimates"]["digitization_per_20_points"]
        print(f"  Revenue-score change per 20 index points: {effect['coefficient']:.3f}")
        print(f"  95% CI: {effect['ci_95'][0]:.3f} to {effect['ci_95'][1]:.3f}; n = {adjusted['n']}")
        client_effect = adjusted["estimates"]["is_inara_client"]
        print(f"  Client-status coefficient: {client_effect['coefficient']:.3f} "
              f"(95% CI: {client_effect['ci_95'][0]:.3f} to {client_effect['ci_95'][1]:.3f}) -- "
              "large and significant here means the convenience sample is biased, not that being a client helps revenue.")
        influence = adjusted["influence"]
        if influence["n_flagged"]:
            print(f"  Warning: {influence['n_flagged']} response(s) are disproportionately driving this result "
                  f"(ids: {', '.join(influence['flagged_response_ids'])}) -- check them before reporting this number anywhere.")
    else:
        print(f"  Not estimable: {adjusted['reason']}")
    print("\nExploratory associations only; self-reported ordinal outcomes and convenience sampling cannot establish causation.")


if __name__ == "__main__":
    main()

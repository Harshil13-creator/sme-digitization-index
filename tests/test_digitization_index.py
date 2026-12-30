import numpy as np
import pandas as pd
import pytest

from analysis.digitization_index import (
    adjusted_revenue_association,
    compute_digitization_index,
    correlate_with_revenue,
    influence_diagnostics,
    interviewer_bias_check,
    load_responses,
)

BASE_COLUMNS = "response_id,sector,years_operating,employees,revenue_band,is_inara_client,has_website,accepts_digital_payment,has_inventory_software,active_social_media,sells_online_platform,revenue_trend,recent_digital_adoption,notes\n"

SAMPLE_CSV = BASE_COLUMNS + "SAMPLE-1,retail,5,3,25K-100K,0,0,1,0,1,0,increased_somewhat,,SAMPLE ROW\n"


def _row(response_id="R001", sector="retail", years=3, employees=2, trend="increased_somewhat",
         digit=(1, 1, 0, 0, 0), client=0):
    return f"{response_id},{sector},{years},{employees},<25K,{client},{digit[0]},{digit[1]},{digit[2]},{digit[3]},{digit[4]},{trend},,\n"


class TestLoadResponses:
    def test_rejects_sample_only_file(self, tmp_path):
        path = tmp_path / "sample_only.csv"
        path.write_text(SAMPLE_CSV)
        with pytest.raises(ValueError, match="No real responses"):
            load_responses(str(path))

    def test_keeps_real_rows_drops_sample_rows(self, tmp_path):
        path = tmp_path / "mixed.csv"
        path.write_text(SAMPLE_CSV + _row())
        df = load_responses(str(path))
        assert len(df) == 1
        assert df.iloc[0]["response_id"] == "R001"

    def test_rejects_missing_columns(self, tmp_path):
        path = tmp_path / "bad.csv"
        path.write_text("response_id,sector\nR001,retail\n")
        with pytest.raises(ValueError, match="Missing columns"):
            load_responses(str(path))

    def test_rejects_duplicate_response_id(self, tmp_path):
        path = tmp_path / "dupe.csv"
        path.write_text(BASE_COLUMNS + _row("R001") + _row("R001"))
        with pytest.raises(ValueError, match="unique"):
            load_responses(str(path))

    def test_rejects_blank_sector(self, tmp_path):
        path = tmp_path / "bad.csv"
        path.write_text(BASE_COLUMNS + _row(sector=""))
        with pytest.raises(ValueError, match="sector"):
            load_responses(str(path))

    def test_normalizes_agro_to_agriculture(self, tmp_path):
        path = tmp_path / "ok.csv"
        path.write_text(BASE_COLUMNS + _row(sector="agro"))
        df = load_responses(str(path))
        assert df.iloc[0]["sector"] == "agriculture"

    @pytest.mark.parametrize("years", ["-1", "abc", "inf"])
    def test_rejects_invalid_years_operating(self, tmp_path, years):
        path = tmp_path / "bad.csv"
        path.write_text(BASE_COLUMNS + _row(years=years))
        with pytest.raises(ValueError, match="years_operating"):
            load_responses(str(path))

    @pytest.mark.parametrize("employees", [0, 51, 2.5])
    def test_rejects_employees_outside_valid_range(self, tmp_path, employees):
        path = tmp_path / "bad.csv"
        path.write_text(BASE_COLUMNS + _row(employees=employees))
        with pytest.raises(ValueError, match="employees"):
            load_responses(str(path))

    def test_rejects_undocumented_revenue_trend_code(self, tmp_path):
        path = tmp_path / "bad.csv"
        path.write_text(BASE_COLUMNS + _row(trend="went_up_a_lot"))
        with pytest.raises(ValueError, match="revenue_trend"):
            load_responses(str(path))

    @pytest.mark.parametrize("client", ["2", "yes", ""])
    def test_rejects_invalid_is_inara_client(self, tmp_path, client):
        path = tmp_path / "bad.csv"
        path.write_text(BASE_COLUMNS + _row(client=client))
        with pytest.raises(ValueError, match="is_inara_client"):
            load_responses(str(path))

    def test_accepts_is_inara_client_zero_or_one(self, tmp_path):
        path = tmp_path / "ok.csv"
        path.write_text(BASE_COLUMNS + _row(client=1))
        df = load_responses(str(path))
        assert df.iloc[0]["is_inara_client"] == 1.0


class TestComputeDigitizationIndex:
    def test_scores_zero_to_hundred(self):
        df = pd.DataFrame(
            [
                {"has_website": 1, "accepts_digital_payment": 1, "has_inventory_software": 1,
                 "active_social_media": 1, "sells_online_platform": 1},
                {"has_website": 0, "accepts_digital_payment": 0, "has_inventory_software": 0,
                 "active_social_media": 0, "sells_online_platform": 0},
                {"has_website": 1, "accepts_digital_payment": 1, "has_inventory_software": 0,
                 "active_social_media": 0, "sells_online_platform": 0},
            ]
        )
        result = compute_digitization_index(df)
        assert result["digitization_index"].tolist() == [100.0, 0.0, 40.0]

    def test_rejects_values_other_than_zero_or_one(self):
        df = pd.DataFrame(
            [{"has_website": 2, "accepts_digital_payment": 1, "has_inventory_software": 0,
              "active_social_media": 0, "sells_online_platform": 0}]
        )
        with pytest.raises(ValueError, match="must be 0, 1, or missing"):
            compute_digitization_index(df)

    def test_missing_column_value_makes_index_nan_not_zero(self):
        df = pd.DataFrame(
            [{"has_website": None, "accepts_digital_payment": 1, "has_inventory_software": 1,
              "active_social_media": 1, "sells_online_platform": 1}]
        )
        result = compute_digitization_index(df)
        assert pd.isna(result["digitization_index"].iloc[0])


class TestCorrelateWithRevenue:
    def _make_df(self, n, varied_index=True):
        trends = ["decreased_somewhat", "stayed_same", "increased_somewhat", "increased_significantly"]
        index_values = [i * 100 / (n - 1) if (varied_index and n > 1) else 50.0 for i in range(n)]
        sectors = (["retail", "construction"] * (n // 2 + 1))[:n]
        return pd.DataFrame(
            {
                "digitization_index": index_values,
                "revenue_trend": [trends[i % len(trends)] for i in range(n)],
                "sector": sectors,
                "is_inara_client": [i % 2 for i in range(n)],
            }
        )

    def test_reports_not_enough_data_below_threshold(self):
        result = correlate_with_revenue(self._make_df(5))
        assert result["enough_data"] is False
        assert result["n"] == 5

    def test_computes_both_correlations_at_threshold(self):
        result = correlate_with_revenue(self._make_df(10))
        assert result["enough_data"] is True
        assert result["correlation_defined"] is True
        assert "pearson_r" in result and "spearman_rho" in result
        assert "mean_index_by_sector" in result

    def test_flags_correlation_undefined_when_index_has_no_variation(self):
        result = correlate_with_revenue(self._make_df(10, varied_index=False))
        assert result["enough_data"] is True
        assert result["correlation_defined"] is False
        assert result["pearson_r"] is None
        assert result["spearman_rho"] is None

    def test_drops_rows_with_unmapped_revenue_trend(self):
        df = self._make_df(12)
        df.loc[0, "revenue_trend"] = "dont_know"
        result = correlate_with_revenue(df)
        assert result["n"] == 11

    def test_includes_interviewer_bias_check(self):
        result = correlate_with_revenue(self._make_df(10))
        assert result["interviewer_bias_check"]["comparable"] is True


class TestInterviewerBiasCheck:
    def _make_df(self, n, client_revenue_boost=0.0):
        trends = [-2, -1, 0, 1, 2]
        rows = []
        for i in range(n):
            is_client = i % 2
            rows.append({
                "digitization_index": 50.0,
                "revenue_score": trends[i % len(trends)] + (client_revenue_boost if is_client else 0.0),
                "is_inara_client": is_client,
            })
        return pd.DataFrame(rows)

    def test_not_comparable_with_too_few_on_one_side(self):
        df = self._make_df(4)
        df["is_inara_client"] = 1  # everyone a client, no non-client side
        result = interviewer_bias_check(df)
        assert result["comparable"] is False

    def test_comparable_with_enough_on_both_sides(self):
        result = interviewer_bias_check(self._make_df(10))
        assert result["comparable"] is True
        assert result["n_clients"] >= 3 and result["n_non_clients"] >= 3

    def test_flags_a_real_gap_between_clients_and_non_clients(self):
        result = interviewer_bias_check(self._make_df(20, client_revenue_boost=5.0))
        assert result["comparable"] is True
        assert result["mean_revenue_score_clients"] > result["mean_revenue_score_non_clients"]
        assert result["revenue_score_gap_p_value"] < 0.05


class TestAdjustedRevenueAssociation:
    def _make_df(self, n):
        trends = ["decreased_somewhat", "stayed_same", "increased_somewhat", "increased_significantly"]
        sectors = (["retail", "construction", "agriculture"] * (n // 3 + 1))[:n]
        return pd.DataFrame(
            {
                "response_id": [f"R{i:03d}" for i in range(n)],
                "digitization_index": [i * 100 / (n - 1) for i in range(n)],
                "years_operating": [1 + (i % 7) for i in range(n)],
                "revenue_trend": [trends[i % len(trends)] for i in range(n)],
                "sector": sectors,
                "is_inara_client": [i % 2 for i in range(n)],
            }
        )

    def test_not_estimable_below_threshold(self):
        result = adjusted_revenue_association(self._make_df(5))
        assert result["estimable"] is False
        assert result["n"] == 5

    def test_estimable_with_enough_varied_data(self):
        result = adjusted_revenue_association(self._make_df(15))
        assert result["estimable"] is True
        assert "digitization_per_20_points" in result["estimates"]
        assert "is_inara_client" in result["estimates"]
        coefficient_entry = result["estimates"]["digitization_per_20_points"]
        assert "ci_95" in coefficient_entry and "p_value" in coefficient_entry
        assert "influence" in result

    def test_not_estimable_when_a_regressor_has_no_variation(self):
        df = self._make_df(15)
        df["years_operating"] = 3  # constant, collinear with the intercept
        result = adjusted_revenue_association(df)
        assert result["estimable"] is False


class TestInfluenceDiagnostics:
    def test_flags_an_extreme_leverage_point(self):
        n, p = 12, 2
        x = np.column_stack([np.ones(n), np.arange(n, dtype=float)])
        x[-1, 1] = 1000.0  # one wildly extreme x value -> high leverage
        xtx_inv = np.linalg.inv(x.T @ x)
        residuals = np.zeros(n)
        residuals[-1] = 5.0
        result = influence_diagnostics(x, residuals, xtx_inv)
        assert result["n_flagged"] >= 1
        assert str(n - 1) in result["flagged_response_ids"]

    def test_no_flags_when_nothing_stands_out(self):
        n, p = 20, 2
        x = np.column_stack([np.ones(n), np.linspace(0, 1, n)])
        xtx_inv = np.linalg.inv(x.T @ x)
        residuals = np.full(n, 0.01)
        result = influence_diagnostics(x, residuals, xtx_inv)
        assert result["n_flagged"] == 0

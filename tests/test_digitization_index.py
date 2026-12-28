import io

import pandas as pd
import pytest

from analysis.digitization_index import (
    compute_digitization_index,
    correlate_with_revenue,
    load_responses,
)

SAMPLE_CSV = """response_id,sector,years_operating,employees,revenue_band,has_website,accepts_digital_payment,has_inventory_software,active_social_media,sells_online_platform,revenue_trend,recent_digital_adoption,notes
SAMPLE-1,retail,5,3,25K-100K,0,1,0,1,0,increased_somewhat,,SAMPLE ROW
"""


def test_load_responses_rejects_sample_only_file(tmp_path):
    path = tmp_path / "sample_only.csv"
    path.write_text(SAMPLE_CSV)

    with pytest.raises(ValueError, match="No real responses"):
        load_responses(str(path))


def test_load_responses_keeps_real_rows_drops_sample_rows(tmp_path):
    csv_content = SAMPLE_CSV + "R001,retail,3,2,<25K,1,1,0,0,0,increased_somewhat,,\n"
    path = tmp_path / "mixed.csv"
    path.write_text(csv_content)

    df = load_responses(str(path))

    assert len(df) == 1
    assert df.iloc[0]["response_id"] == "R001"


def test_compute_digitization_index_scores_zero_to_hundred():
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


class TestCorrelateWithRevenue:
    def _make_df(self, n, index_values=None):
        if index_values is None:
            index_values = [i * 100 / (n - 1) if n > 1 else 0 for i in range(n)]
        trends = ["decreased_somewhat", "stayed_same", "increased_somewhat", "increased_significantly"]
        sectors = ["retail", "construction"] * (n // 2 + 1)
        return pd.DataFrame(
            {
                "digitization_index": index_values,
                "revenue_trend": [trends[i % len(trends)] for i in range(n)],
                "sector": sectors[:n],
            }
        )

    def test_reports_not_enough_data_below_threshold(self):
        df = self._make_df(5)
        result = correlate_with_revenue(df)
        assert result["enough_data"] is False
        assert result["n"] == 5

    def test_computes_correlation_at_threshold(self):
        df = self._make_df(10)
        result = correlate_with_revenue(df)
        assert result["enough_data"] is True
        assert result["n"] == 10
        assert "pearson_r" in result
        assert "mean_index_by_sector" in result

    def test_drops_rows_with_unmapped_revenue_trend(self):
        df = self._make_df(12)
        df.loc[0, "revenue_trend"] = "dont_know"
        result = correlate_with_revenue(df)
        assert result["n"] == 11

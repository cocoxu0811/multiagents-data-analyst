"""Unit tests for the tool layer — db_tools, analysis_tools, viz_tools."""

import csv
import json
import tempfile
from pathlib import Path

import pytest

from app.tools.db_tools import (
    clear_connection_cache,
    execute_sql,
    get_column_stats,
    inspect_schema,
)
from app.tools.analysis_tools import (
    anomaly_detection,
    correlation_analysis,
    descriptive_stats,
    trend_analysis,
)
from app.tools.viz_tools import generate_echart_option, recommend_chart_type


@pytest.fixture
def sample_csv(tmp_path: Path) -> str:
    """Create a minimal CSV for testing."""
    fp = tmp_path / "sales.csv"
    with open(fp, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["month", "product", "revenue", "quantity"])
        writer.writerows([
            ["2024-01", "Widget", 1200, 30],
            ["2024-02", "Widget", 1500, 40],
            ["2024-03", "Widget", 1100, 28],
            ["2024-04", "Gadget", 2500, 50],
            ["2024-05", "Gadget", 2800, 55],
            ["2024-06", "Gadget", 100, 2],  # anomaly
        ])
    return str(fp)


@pytest.fixture(autouse=True)
def cleanup():
    yield
    clear_connection_cache()


# ---- db_tools ----

class TestDbTools:
    def test_inspect_schema(self, sample_csv: str):
        result = json.loads(inspect_schema.invoke({"file_path": sample_csv}))
        assert result["row_count"] == 6
        col_names = [c["name"] for c in result["columns"]]
        assert "month" in col_names
        assert "revenue" in col_names
        assert len(result["sample_rows"]) <= 5

    def test_execute_sql_select(self, sample_csv: str):
        inspect_schema.invoke({"file_path": sample_csv})
        result = json.loads(
            execute_sql.invoke({
                "file_path": sample_csv,
                "sql": "SELECT product, SUM(revenue) as total FROM sales GROUP BY product",
            })
        )
        assert "error" not in result
        assert result["row_count"] == 2

    def test_execute_sql_forbidden(self, sample_csv: str):
        inspect_schema.invoke({"file_path": sample_csv})
        result = json.loads(
            execute_sql.invoke({
                "file_path": sample_csv,
                "sql": "DROP TABLE sales",
            })
        )
        assert "error" in result

    def test_get_column_stats(self, sample_csv: str):
        inspect_schema.invoke({"file_path": sample_csv})
        result = json.loads(
            get_column_stats.invoke({"file_path": sample_csv, "column_name": "revenue"})
        )
        assert result["count"] == 6
        assert float(result["min_val"]) == 100


# ---- analysis_tools ----

class TestAnalysisTools:
    @pytest.fixture
    def query_result_json(self) -> str:
        return json.dumps({
            "columns": ["month", "revenue", "quantity"],
            "data": [
                {"month": "2024-01", "revenue": 1200, "quantity": 30},
                {"month": "2024-02", "revenue": 1500, "quantity": 40},
                {"month": "2024-03", "revenue": 1100, "quantity": 28},
                {"month": "2024-04", "revenue": 2500, "quantity": 50},
                {"month": "2024-05", "revenue": 2800, "quantity": 55},
                {"month": "2024-06", "revenue": 100, "quantity": 2},
            ],
        })

    def test_descriptive_stats(self, query_result_json: str):
        result = json.loads(descriptive_stats.invoke({"data_json": query_result_json}))
        assert "revenue" in result

    def test_trend_analysis(self, query_result_json: str):
        result = json.loads(
            trend_analysis.invoke({
                "data_json": query_result_json,
                "time_column": "month",
                "value_column": "revenue",
            })
        )
        assert "direction" in result
        assert result["data_points"] == 6

    def test_correlation_analysis(self, query_result_json: str):
        result = json.loads(
            correlation_analysis.invoke({
                "data_json": query_result_json,
                "columns": "revenue,quantity",
            })
        )
        assert "revenue" in result
        assert "quantity" in result

    def test_anomaly_detection(self, query_result_json: str):
        result = json.loads(
            anomaly_detection.invoke({
                "data_json": query_result_json,
                "value_column": "revenue",
                "threshold": 1.5,
            })
        )
        assert result["total_points"] == 6
        assert result["anomaly_count"] >= 0


# ---- viz_tools ----

class TestVizTools:
    @pytest.fixture
    def data_json(self) -> str:
        return json.dumps({
            "columns": ["product", "revenue"],
            "data": [
                {"product": "Widget", "revenue": 3800},
                {"product": "Gadget", "revenue": 5400},
            ],
        })

    def test_recommend_chart_type(self, data_json: str):
        result = json.loads(
            recommend_chart_type.invoke({
                "data_json": data_json,
                "analysis_context": "Product revenue comparison",
            })
        )
        assert len(result) > 0
        types = [r["type"] for r in result]
        assert "bar" in types or "pie" in types

    def test_generate_bar_chart(self, data_json: str):
        result = json.loads(
            generate_echart_option.invoke({
                "data_json": data_json,
                "chart_type": "bar",
                "x_field": "product",
                "y_field": "revenue",
                "title": "Revenue by Product",
            })
        )
        assert "series" in result
        assert result["series"][0]["type"] == "bar"

    def test_generate_pie_chart(self, data_json: str):
        result = json.loads(
            generate_echart_option.invoke({
                "data_json": data_json,
                "chart_type": "pie",
                "x_field": "product",
                "y_field": "revenue",
                "title": "Revenue Share",
            })
        )
        assert result["series"][0]["type"] == "pie"

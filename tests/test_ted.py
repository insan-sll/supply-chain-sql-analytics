import duckdb
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from scsql.ted import SNAPSHOT, TABLE, build_ted, load_ted_questions, snapshot_meta

APP = "../app.py"


@pytest.fixture(scope="module")
def ted():
    con = build_ted()
    yield con
    con.close()


@pytest.fixture(scope="module")
def ted_results(ted):
    return {q.id: ted.execute(q.sql).df() for q in load_ted_questions()}


@pytest.fixture(scope="module")
def raw():
    df = pd.read_csv(SNAPSHOT, dtype={"cpv_division": str})
    return df


def test_snapshot_loads_with_nulls_kept(ted, raw):
    n, priced, total = ted.execute(f"SELECT COUNT(*), COUNT(awarded_value), SUM(awarded_value) FROM {TABLE}").fetchone()
    assert n == len(raw) == snapshot_meta()["notices"]
    assert priced == raw["awarded_value"].notna().sum()
    assert float(total) == pytest.approx(raw["awarded_value"].sum())
    # Unpriced notices stay NULL, never zero.
    assert ted.execute(f"SELECT COUNT(*) FROM {TABLE} WHERE awarded_value <= 0").fetchone()[0] == 0
    assert ted.execute(f"SELECT COUNT(*) FROM {TABLE} WHERE cpv_division NOT IN ('31', '34', '42')").fetchone()[0] == 0


def test_schema_rejects_estimated_or_placeholder_values():
    ted = build_ted()  # its own connection, so the rejected rows cannot leak into other tests
    with pytest.raises(duckdb.ConstraintException):
        ted.execute(
            f"INSERT INTO {TABLE} VALUES ('x', DATE '2026-12-01', 'B', NULL, NULL, '34', NULL, 0.01, 'total-value', 'EUR', 'u')"
        )
    with pytest.raises(duckdb.ConstraintException):
        ted.execute(f"INSERT INTO {TABLE} VALUES ('y', DATE '2026-12-01', 'B', NULL, NULL, '34', NULL, 500, NULL, 'EUR', 'u')")
    ted.close()


def test_three_queries_load_with_headers():
    qs = load_ted_questions()
    assert [q.id for q in qs] == ["01_cpv_spend_breakdown", "02_buyer_concentration_hhi", "03_top_awards_pareto"]
    assert all(q.title and q.question and q.method for q in qs)


def test_cpv_breakdown_counts_everything_but_sums_only_priced(ted_results, raw):
    df = ted_results["01_cpv_spend_breakdown"]
    assert df["notices"].sum() == len(raw)
    assert df["priced_notices"].sum() == raw["awarded_value"].notna().sum()
    assert (df["notices"] == df["priced_notices"] + df["unpriced_notices"]).all()
    assert df["awarded_eur"].sum() == pytest.approx(raw["awarded_value"].sum(), abs=3)
    assert df["share_of_value_pct"].sum() == pytest.approx(100, abs=0.2)


def test_hhi_matches_a_direct_computation(ted_results, raw):
    df = ted_results["02_buyer_concentration_hhi"]
    by_buyer = raw.dropna(subset=["awarded_value"]).groupby("buyer")["awarded_value"].sum()
    expected = ((100 * by_buyer / by_buyer.sum()) ** 2).sum()
    assert df["buyer_hhi"].iloc[0] == pytest.approx(expected, abs=0.1)
    assert len(df) == len(by_buyer)  # buyers with no priced notice have no share
    assert df["cumulative_share_pct"].iloc[-1] == pytest.approx(100, abs=0.1)


def test_pareto_ranks_only_priced_notices(ted_results, raw):
    df = ted_results["03_top_awards_pareto"]
    assert len(df) == raw["awarded_value"].notna().sum()
    assert df["awarded_eur"].is_monotonic_decreasing
    assert df["cumulative_share_pct"].is_monotonic_increasing
    assert df["cumulative_share_pct"].iloc[-1] == pytest.approx(100, abs=0.1)
    head = df[df["pareto_head"]]
    assert 0 < len(head) < len(df)
    assert head["cumulative_share_pct"].iloc[-2] < 80 <= head["cumulative_share_pct"].iloc[-1]


def test_ted_mode_renders_every_page():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.radio(key="mode").set_value("Real Public EU TED Awards (Live SQL)").run()
    assert not at.exception
    assert len(at.metric) == 4 and "Snapshot of the 100" in at.info[0].value

    at.sidebar.radio[0].set_value("3 SQL queries").run()
    for i in range(3):
        at.sidebar.selectbox[0].set_value(i).run()
        assert not at.exception, i
        assert at.dataframe, i

    at.sidebar.radio[0].set_value("SQL playground").run()
    at.button[0].click().run()
    assert not at.exception and at.dataframe
    at.text_area[0].set_value("SELECT * FROM orders").run()  # ERP tables are not in the TED database
    at.button[0].click().run()
    assert at.error

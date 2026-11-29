"""查询词和聚类判定。不连数据库、不访问网络。"""
from datetime import datetime, timezone, timedelta

from app.search.cluster import should_attach
from app.search.names import fresh_names, parse_published_ms
from app.search.queries import QUERY_LIMIT, full_queries, search_suffix


def test_full_query_pack_is_72_and_fits():
    moment = datetime(2026, 11, 26, 8, 0, tzinfo=timezone(timedelta(hours=8)))
    rows = full_queries(moment)
    assert len(rows) == 72
    assert all(len(row["query"]) <= QUERY_LIMIT for row in rows)
    invest = [row for row in rows if row["kind"] == "company" and row["category"] == "invest"]
    assert len(invest) == 15
    assert all("融资 上市" in row["stem"] for row in invest)
    assert " after:2026-11-24 " in search_suffix(moment)


def test_high_similarity_same_entity_attaches():
    assert should_attach(0.95, 1_000, 1_000, {"openai"}, {"openai"}, None)


def test_different_entities_do_not_attach():
    assert not should_attach(0.99, 1_000, 1_000, {"openai"}, {"asml"}, None)


def test_gray_zone_without_model_does_not_attach():
    assert not should_attach(0.8, 1_000, 1_000, {"openai"}, {"openai"}, None)


def test_gray_zone_with_model_yes_attaches():
    assert should_attach(0.8, 1_000, 1_000, {"openai"}, {"openai"}, True)


def test_outside_72h_does_not_attach():
    gap = 73 * 60 * 60 * 1000
    assert not should_attach(0.99, gap, 0, set(), set(), True)


def test_parse_search_date():
    from datetime import datetime, timezone

    expected = int(datetime(2026, 11, 26, tzinfo=timezone.utc).timestamp() * 1000)
    assert parse_published_ms("2026-11-26T00:00:00Z") == expected


def test_hot_names_skip_tracked_companies():
    names = fresh_names(["OpenAI 发布新模型", "Figaro Robotics 完成融资"])
    assert "OpenAI" not in names
    assert "Figaro" in names

"""查询词和聚类判定。不连数据库、不访问网络。"""
from datetime import datetime, timezone, timedelta

from app.search.cluster import should_attach
from app.search.names import fresh_names, parse_published_ms
from app.search.queries import QUERY_LIMIT, full_queries, search_suffix
from app.search.small_model import _parse_title_summary, is_valid_summary, is_valid_title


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


def test_clean_two_line_output_parses():
    text = (
        "标题：北大团队发布开源新模型\n"
        "摘要：北京大学团队发布开源新模型，参数规模 100B。该模型在多项公开测试中领先。"
    )
    title, summary = _parse_title_summary(text)
    assert title == "北大团队发布开源新模型"
    assert summary.startswith("北京大学团队发布开源新模型")


def test_thinking_chain_before_labels_is_recovered():
    text = (
        "我们需要回答中文。任务：作为科技新闻编辑写标题和摘要，只输出两行。"
        "标题：智谱页面显示股价293港元并披露多期财务数据 "
        "摘要：材料显示智谱为沪深港通标的，页面报价293.000，时间标注为11月26日16:00。"
    )
    title, summary = _parse_title_summary(text)
    assert title == "智谱页面显示股价293港元并披露多期财务数据"
    assert "293.000" in summary
    assert "我们需要" not in title
    assert "我们需要" not in summary


def test_single_line_thinking_chain_is_rejected():
    text = (
        "我们需要回答用户中文。任务：作为科技新闻编辑，根据同一事件多篇报道写中文标题，"
        "只输出两行格式。需要根据材料，不编造。"
    )
    assert _parse_title_summary(text) == ("", "")


def test_plain_short_output_without_labels_is_kept():
    title, summary = _parse_title_summary("OpenAI 发布新一代模型\nOpenAI 今天发布新一代模型，推理能力提升。")
    assert title == "OpenAI 发布新一代模型"
    assert summary == "OpenAI 今天发布新一代模型，推理能力提升。"


def test_think_tags_are_stripped():
    text = "<think>先想一下用户要什么</think>\n标题：英伟达发布新架构\n摘要：英伟达发布新架构，主打能效比。首批产品明年出货。"
    title, summary = _parse_title_summary(text)
    assert title == "英伟达发布新架构"
    assert "think" not in summary


def test_title_validation_rules():
    assert is_valid_title("北京印发具身智能机器人产业行动方案")
    assert not is_valid_title("")
    assert not is_valid_title("我们需要回答中文标题和摘要")
    assert not is_valid_title("标题：这是标题")
    long_title = "北京印发具身智能机器人产业行动方案 提出2028年目标与20万台年产能" * 3
    assert len(long_title) > 80
    assert not is_valid_title(long_title)


def test_summary_validation_rules():
    assert is_valid_summary("北京市经信局印发行动方案，提出到2028年培育不少于5家国际一流企业，京津冀产能占全国25%。")
    assert not is_valid_summary("材料显示，页面报价293.000。")
    assert not is_valid_summary("我们需要回答用户，只输出两行格式，标题：x 摘要：y")

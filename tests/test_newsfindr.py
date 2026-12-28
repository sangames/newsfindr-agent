from datetime import datetime, timedelta, timezone

import pytest

from newsfindr.briefing import SCREEN, make_briefing, plan_queries
from newsfindr.profiles import create_sample, find_interests
from newsfindr.search import Article, clean_url, to_article

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def article(name: str, days_old: int = 1) -> Article:
    return Article(f"https://news.example/{name}", f"Title {name}", "Example News", NOW - timedelta(days=days_old), f"Snippet {name}")


class FakeModel:
    """Accepts the given IDs, and records what it was sent."""

    def __init__(self, accept=("1", "2", "3", "4"), summaries=()):
        self.accept, self.summaries, self.sent = accept, summaries, []

    def __call__(self, instructions, payload):
        self.sent.append(payload)
        if "candidates" in payload:
            return {"accepted": [{"id": i, "reason": f"Reason {i}"} for i in self.accept]}
        if "articles" in payload:
            return {"summaries": [{"id": i, "summary": text} for i, text in self.summaries]}
        return {"queries": ["second query"]}


def brief(model, articles):
    return make_briefing("ev news", ["Energy"], model, lambda queries: articles, NOW)


def test_newest_three_come_first():
    items = brief(FakeModel(), [article("a", 5), article("b", 1), article("c", 9), article("d", 3)])
    assert [i.article.title for i in items] == ["Title b", "Title d", "Title a"]


def test_old_and_future_news_is_dropped():
    items = brief(FakeModel(), [article("old", 31), article("future", -1), article("ok")])
    assert [i.article.title for i in items] == ["Title ok"]


def test_an_id_the_model_made_up_is_dropped():
    assert [i.article.title for i in brief(FakeModel(accept=("99", "1")), [article("a")])] == ["Title a"]


def test_nothing_accepted_gives_an_empty_briefing():
    assert brief(FakeModel(accept=()), [article("a")]) == []


def test_a_missing_summary_falls_back_to_the_snippet():
    items = brief(FakeModel(summaries=[("1", "Written")]), [article("a", 1), article("b", 2)])
    assert [i.summary for i in items] == ["Written", "Snippet b"]


@pytest.mark.parametrize("answer", [{}, {"accepted": "all"}, {"accepted": ["1", None, {"id": "1"}]}])
def test_a_malformed_answer_accepts_nothing(answer):
    def model(instructions, payload):
        return answer if instructions == SCREEN else {}
    assert brief(model, [article("a")]) == []


def test_the_request_is_always_searched_first():
    assert plan_queries(FakeModel(), "ev news", []) == ["ev news", "second query"]
    assert plan_queries(lambda *_: {"queries": None}, "ev news", []) == ["ev news"]


def test_an_empty_request_is_refused():
    with pytest.raises(ValueError):
        make_briefing("  ", [], FakeModel())


def test_the_model_never_sees_the_email(tmp_path):
    create_sample(tmp_path / "readers.db")
    interests = find_interests(tmp_path / "readers.db", " Asha@Example.com ")
    assert interests == ["Technology", "Business"]
    model = FakeModel()
    make_briefing("ai", interests, model, lambda queries: [article("a")], NOW)
    assert model.sent and "@" not in str(model.sent)


def test_unknown_reader_has_no_interests(tmp_path):
    create_sample(tmp_path / "readers.db")
    assert find_interests(tmp_path / "readers.db", "nobody@example.com") == []


def test_links_are_cleaned_and_unsafe_ones_refused():
    assert clean_url("https://News.example/a?utm_source=x&id=7#top") == "https://news.example/a?id=7"
    for bad in ("javascript:alert(1)", "https://user:pw@news.example/", "", "https://["):
        assert clean_url(bad) is None


def test_a_result_without_a_date_is_dropped():
    hit = {"url": "https://news.example/a", "title": "A", "date": "2026-11-30T10:00:00+00:00", "source": "Example", "body": "Text"}
    assert to_article(hit).publisher == "Example"
    assert to_article(hit | {"date": None}) is None

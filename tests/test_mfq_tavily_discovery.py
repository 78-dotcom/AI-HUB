from web.tavily_search_api import (
    DISCOVERY_DIRECTIONS,
    DISCOVERY_QUERIES,
    DISCOVERY_QUERY_VERSION,
    _normalize_result,
)


def test_discovery_covers_exactly_eight_project_directions():
    assert len(DISCOVERY_DIRECTIONS) == 8
    assert set(DISCOVERY_DIRECTIONS) == set(DISCOVERY_QUERIES)
    assert "AMERICAN_FOOTBALL" in DISCOVERY_QUERIES
    assert DISCOVERY_QUERIES["AMERICAN_FOOTBALL"][0] == "NFL_NCAA"


def test_discovery_queries_prioritize_open_licenses_and_keep_nba_com():
    assert DISCOVERY_QUERY_VERSION == "open-license-and-rights-v2"
    assert all("open-license" in query.lower() for _, query in DISCOVERY_QUERIES.values())
    assert "nba.com" in DISCOVERY_QUERIES["NBA"][1].lower()
    assert "openfootball" in DISCOVERY_QUERIES["FOOTBALL"][1].lower()
    assert "nflverse" in DISCOVERY_QUERIES["AMERICAN_FOOTBALL"][1].lower()
    assert "retrosheet" in DISCOVERY_QUERIES["MLB"][1].lower()


def test_normalize_result_rejects_non_https_and_invalid_urls():
    assert _normalize_result({"url": "http://example.com/a"}) is None
    assert _normalize_result({"url": "javascript:alert(1)"}) is None
    assert _normalize_result({"url": "not a url"}) is None


def test_normalize_result_bounds_untrusted_search_content():
    result = _normalize_result({
        "url": "https://example.com/archive",
        "title": "x" * 700,
        "content": "y" * 7000,
        "published_date": "z" * 100,
        "score": 0.8,
    })
    assert result is not None
    assert len(result["title"]) == 500
    assert len(result["content"]) == 6000
    assert len(result["published_date"]) == 80
    assert result["score"] == 0.8

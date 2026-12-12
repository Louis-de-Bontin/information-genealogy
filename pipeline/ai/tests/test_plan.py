from ai_layer.plan import D1_ORIGIN_END, RECENT_WINDOW_START, query_plan


def test_demo_claim_matches_ezra_windows():
    plan = query_plan("85 percent of Facebook videos are watched without sound", cache_mode="offline")
    assert plan.input_kind == "claim_text"
    assert plan.cache_mode == "offline"
    assert plan.roles == ["main", "recent_window", "origin_window"]
    assert [call.role for call in plan.calls] == plan.roles
    assert plan.calls[0].num_results == 100
    assert plan.calls[1].start_published_date == RECENT_WINDOW_START
    assert plan.calls[2].end_published_date == D1_ORIGIN_END
    assert plan.calls[2].origin_strategy is None
    assert plan.highlights_query == plan.claim_text


def test_other_claim_leaves_origin_end_to_data():
    plan = query_plan("Most people mute short videos")
    assert plan.calls[0].num_results == 50
    assert plan.calls[2].end_published_date is None
    assert plan.calls[2].origin_strategy == "first_year_with_3_figure_hits"
    assert plan.cache_mode == "normal"


def test_article_url_starts_with_seed():
    plan = query_plan("https://digiday.com/media/silent-world-facebook-video/")
    assert plan.input_kind == "article_url"
    assert plan.calls[0].role == "seed"
    assert plan.calls[1].query_from == "seed_claim_core"
    assert plan.calls[1].query == ""
    assert any("seed_page.claim_core" in warning for warning in plan.warnings)


def test_mario_post_searches_the_claim_in_the_post():
    plan = query_plan("https://x.com/MarioNawfal/status/2124677596520518112", cache_mode="offline")
    assert plan.input_kind == "social_post_url"
    assert plan.raw.startswith("https://x.com/MarioNawfal/")
    assert "Alice Huang" in plan.claim_text
    assert [call.role for call in plan.calls] == ["main", "recent_window", "origin_window"]
    assert plan.calls[0].query == plan.claim_text
    assert plan.cache_mode == "offline"
    assert any("cannot fetch" in warning for warning in plan.warnings)


def test_x_url_plans_no_search():
    plan = query_plan("https://x.com/digiday/status/123")
    assert plan.input_kind == "social_post_url"
    assert plan.calls == []
    assert plan.warnings
    assert "SOURCE_NOT_AVAILABLE" in plan.warnings[0]


def test_synthesis_is_opt_in_and_snapshot_ignored():
    plan = query_plan(
        "85% of Facebook videos are watched without sound",
        include_synthesis=True,
        snapshot_as_of="2026-10-25T00:00:00Z",
    )
    roles = [call.role for call in plan.calls]
    assert roles == ["main", "recent_window", "origin_window", "synthesis"]
    assert plan.snapshot_as_of == "2026-10-25T00:00:00Z"
    assert any("D14" in warning for warning in plan.warnings)

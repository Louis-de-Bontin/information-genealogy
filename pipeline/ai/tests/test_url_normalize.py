from ai_layer.url_normalize import looks_like_url, normalize_url


def test_http_and_https_share_the_same_key():
    assert normalize_url("http://bbc.com/news/article") == normalize_url(
        "https://www.bbc.com/news/article"
    )


def test_normalize_strips_tracking_and_www():
    assert (
        normalize_url("https://www.example.com/path/?utm_source=x&keep=1")
        == "https://example.com/path?keep=1"
    )


def test_twitter_alias_to_x():
    assert normalize_url("https://twitter.com/foo/status/1") == "https://x.com/foo/status/1"


def test_trailing_slash_trimmed():
    assert normalize_url("https://example.com/foo/") == "https://example.com/foo"


def test_looks_like_url():
    assert looks_like_url("https://nytimes.com/a")
    assert looks_like_url("nytimes.com/article")
    assert not looks_like_url("humans use 10% of brain")
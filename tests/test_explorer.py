from agent.explorer import normalize_url, is_excluded_url, extract_base_url

def test_normalize_url_strips_pagination():
    assert normalize_url("https://example.com/list?page=2") == "https://example.com/list"
    assert normalize_url("https://example.com/list?page=2&sort=name") == "https://example.com/list?sort=name"

def test_normalize_url_strips_fragment():
    assert normalize_url("https://example.com/page#section") == "https://example.com/page"

def test_normalize_url_preserves_other_params():
    assert normalize_url("https://example.com/search?q=hello") == "https://example.com/search?q=hello"

def test_is_excluded_url_logout():
    assert is_excluded_url("https://example.com/logout") is True
    assert is_excluded_url("https://example.com/signout") is True
    assert is_excluded_url("https://example.com/sign-out") is True

def test_is_excluded_url_files():
    assert is_excluded_url("https://example.com/file.pdf") is True
    assert is_excluded_url("https://example.com/photo.jpg") is True
    assert is_excluded_url("https://example.com/data.xlsx") is True

def test_is_excluded_url_external():
    assert is_excluded_url("https://google.com/search", base_url="https://example.com") is True

def test_is_excluded_url_normal():
    assert is_excluded_url("https://example.com/dashboard", base_url="https://example.com") is False

def test_extract_base_url():
    assert extract_base_url("https://example.com/some/path?q=1") == "https://example.com"
    assert extract_base_url("https://app.example.com/login") == "https://app.example.com"

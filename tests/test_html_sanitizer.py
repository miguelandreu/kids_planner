from kids_planner.html_sanitizer import has_visible_text, sanitize_html


def test_script_and_style_content_removed():
    out = sanitize_html("<p>hi</p><script>alert(1)</script><style>p{x:y}</style>")
    assert "alert" not in out and "p{x:y}" not in out and "<p>hi</p>" in out


def test_img_removed():
    assert "img" not in sanitize_html('<p>a</p><img src="http://t.example/p.gif">')


def test_event_and_style_attributes_removed():
    out = sanitize_html('<p onclick="x()" style="color:red">a</p>')
    assert "onclick" not in out and "style" not in out


def test_dangerous_hrefs_dropped():
    out = sanitize_html('<a href="javascript:alert(1)">a</a><a href="data:text/html,x">b</a>')
    assert "javascript" not in out and "data:" not in out


def test_https_link_kept_with_rel():
    out = sanitize_html('<a href="https://example.com/x">ok</a>')
    assert 'href="https://example.com/x"' in out
    assert 'rel="noopener noreferrer"' in out


def test_form_and_iframe_removed():
    out = sanitize_html('<form action="http://e.com"><input name="a">secret</form><iframe src="http://e.com">z</iframe>')
    assert "form" not in out and "iframe" not in out and "input" not in out


def test_comments_removed():
    assert "hidden" not in sanitize_html("<p>a</p><!-- hidden -->")


def test_allowed_tags_and_text_kept():
    out = sanitize_html("<ul><li><strong>Parque</strong></li></ul> texto")
    assert "<ul><li><strong>Parque</strong></li></ul>" in out and "texto" in out


def test_has_visible_text():
    assert not has_visible_text("<p> </p>")
    assert has_visible_text("<p>a</p>")

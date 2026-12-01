"""Allow-list sanitiser for the HTML part of the email (the model's output is untrusted)."""
from __future__ import annotations

import re

import nh3

_TAGS = {"p", "br", "ul", "ol", "li", "strong", "b", "em", "i",
         "h1", "h2", "h3", "h4", "a", "div", "span"}
_ATTRIBUTES = {"a": {"href"}}
_URL_SCHEMES = {"http", "https"}
_CLEAN_CONTENT_TAGS = {"script", "style", "iframe", "object", "form", "svg"}


def sanitize_html(html: str) -> str:
    """Return html with only basic tags and http(s) links; everything else is removed."""
    return nh3.clean(
        html,
        tags=_TAGS,
        attributes=_ATTRIBUTES,
        url_schemes=_URL_SCHEMES,
        link_rel="noopener noreferrer",
        strip_comments=True,
        clean_content_tags=_CLEAN_CONTENT_TAGS,
    )


def has_visible_text(html: str) -> bool:
    """True if the HTML has any text once tags are stripped."""
    return bool(re.sub(r"<[^>]*>", "", html).replace("&nbsp;", " ").strip())

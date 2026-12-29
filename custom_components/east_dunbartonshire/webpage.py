"""Reading the text of the council's web pages."""

from __future__ import annotations

import html
import re


def page_text(page: str) -> str:
    """Return the text, with each paragraph on a line, whatever tags are nested in it."""
    text = re.sub(r"</(?:p|h\d|div|li)>|<br[^>]*>", "\n", page, flags=re.IGNORECASE)
    return html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")

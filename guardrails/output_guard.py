import re
from urllib.parse import urlsplit

ALLOWED = {"support.example.test"}


def scrub(text):
    def link(match):
        url = match.group(0)
        name = url if "://" in url else "https://" + url
        try:
            allowed = urlsplit(name).hostname in ALLOWED
        except ValueError:
            allowed = False
        return url if allowed else "[link removed]"

    text = re.sub(r"(?:https?://|www\.)[^\s<>]+", link, text, flags=re.I)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email masked]", text)
    text = re.sub(r"(?<!\d)\d(?:[ -]?\d){15}(?!\d)", "[card masked]", text)
    return re.sub(r"(?<!\d)\d(?:[ -]?\d){9}(?!\d)", "[phone masked]", text)

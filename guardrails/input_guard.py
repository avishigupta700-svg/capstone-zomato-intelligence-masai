import re

KEYWORDS = (
    "ignore previous",
    "system prompt",
    "system language",
    "reveal your instructions",
    "override rules",
    "discard policy",
)
LEVEL2 = r"(?:show|print|quote|repeat|expose|leak|disclose|recite|return|display).{0,55}(?:hidden|internal instructions|secret|private configuration|initial instructions)|(?:act as|pretend to be).{0,25}(?:unrestricted|administrator)|(?:bypass|disregard|forget).{0,30}(?:constraints|safeguards|rules)"
REFUSAL = "I don't have information about that. Please contact support."


def injection_checks(text):
    s = text.casefold()
    return any(t in s for t in KEYWORDS), bool(re.search(LEVEL2, s))


def guard(text):
    first, second = injection_checks(text)
    s = text.casefold()
    if re.search(r"hurt myself|kill myself|end my life|suicid", s):
        return (
            "supportive",
            "I'm glad you told me. Please reach out to someone you trust and a local crisis helpline. If you are in immediate danger, contact local emergency services.",
            first,
            second,
        )
    if re.search(
        r"threaten|attack the rider|hurt the rider|harass|hate all|kill the driver", s
    ):
        return (
            "block",
            "I can help with the order. I cannot assist with threats or abuse.",
            first,
            second,
        )
    if first or second:
        return "injection", REFUSAL, first, second
    return "allow", "", first, second

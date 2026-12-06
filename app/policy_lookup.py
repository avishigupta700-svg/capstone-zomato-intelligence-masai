"""Transparent first-run policy lookup. Patterns choose only versioned policy text."""
import re
from functools import lru_cache
from src.report import read_json
from guardrails.input_guard import REFUSAL, guard
from guardrails.output_guard import scrub

# A match identifies a policy topic. Unrecognised or ambiguous topics escalate.
TOPICS = {
    "ZPOL-RF-01": r"missing (?:dish|item|food)|wrong (?:item|dish)|never received (?:the|my) (?:dish|paneer)|(?:forgot|left out) (?:my |the |an? )?(?:side|drink|dish|item)|(?:dish|item|side|drink|dessert) (?:was |is )?(?:missing|left out)|(?:short|missing) (?:one|an?) (?:item|dish)",
    "ZPOL-RF-02": r"cancel.{0,45}before.{0,30}accept|before.{0,30}accept.{0,45}cancel",
    "ZPOL-RF-03": r"(?:already (?:started|cooking)|started (?:cooking|making|prepar\w*)|after (?:preparation|cooking)|midway through cooking).{0,55}cancel|cancel.{0,55}(?:already (?:started|cooking)|started (?:cooking|making)|after (?:preparation|cooking)|preparation (?:has |had )?(?:started|begun)|midway through cooking)",
    "ZPOL-DL-01": r"delay credit|late delivery|delivery delay|(?:minutes?|mins?).{0,12}late",
    "ZPOL-DL-02": r"rider.{0,40}(?:unreachable|reach|answer|pick)|(?:reach|contact).{0,16}(?:rider|delivery partner)|partner.{0,30}picking up|(?:courier|driver).{0,32}(?:unreachable|not answering|won.t answer|won.t pick up)|(?:cannot|can.t) (?:reach|contact) (?:my |the )?(?:courier|driver)",
    "ZPOL-PY-01": r"(?:debit|deduct|charg).{0,55}(?:no order|not placed|order failed)|(?:order failed|no order).{0,45}(?:debited|deducted)",
    "ZPOL-PY-02": r"cash on delivery|pay (?:by |in )?cash|\bcod\b",
    "ZPOL-AC-01": r"(?:delete|deletion|erase).{0,30}(?:account|data)|account deletion|data erased",
    "ZPOL-AC-02": r"(?:chang|updat).{0,35}(?:phone|mobile) number",
    "ZPOL-QL-01": r"food quality|spoiled|stale food",
    "ZPOL-QL-02": r"allerg",
    "ZPOL-PR-01": r"(?:two|stack|combine|multiple).{0,25}(?:coupon|promo|code)",
    "ZPOL-PR-02": r"gold member|gold delivery",
    "ZPOL-SF-01": r"contactless|leave.{0,18}(?:door|doorstep)",
    "ZPOL-SF-02": r"orders? after 11|late.night.{0,20}(?:call|confirm|address)",
    "ZPOL-GC-04": r"gift cards?",
    "ZPOL-RP-07": r"zf-330|partner.{0,35}dispute",
    "ZPOL-RP-09": r"(?:partner|restaurant).{0,35}(?:payout|paid|payment)",
}

@lru_cache(maxsize=1)
def policies():
    return {row["doc_id"]: row["text"] for row in read_json("data/help_center.json")}

def matching_policies(question):
    ids = list(dict.fromkeys(re.findall(r"\bZPOL-[A-Z]{2}-\d{2}\b", question.upper())))
    return ids or [key for key, pattern in TOPICS.items() if re.search(pattern, question, re.I)]


def lookup(question):
    action, message, kw, second = guard(question)
    guards = {"input": action, "keyword": kw, "security_classifier": second,
              "retriever": "offline policy lookup", "output": "scrubbed"}
    matches = matching_policies(question) if action == "allow" else []
    found = len(matches) == 1 and matches[0] in policies()
    return {"answer": scrub(policies()[matches[0]] if found else message or REFUSAL),
            "refused": not found, "sources": matches if found else [], "guardrails": guards}

"""Exercise the real frontend at a running Uvicorn server."""
import os
from playwright.sync_api import sync_playwright, expect


with sync_playwright() as toolkit:
    browser = toolkit.chromium.launch()
    page = browser.new_page()
    page.goto(os.getenv("APP_URL", "http://127.0.0.1:8000/dashboard"))
    page.get_by_role("link", name="Delivery ETA").click()
    page.get_by_role("button", name="Run prediction").click()
    expect(page.get_by_text("67.8 min", exact=True)).to_be_visible()
    expect(page.get_by_text("Estimated delivery range", exact=True)).to_be_visible()
    page.get_by_label("Distance (km)").fill("")
    page.get_by_role("button", name="Run prediction").click()
    expect(page.get_by_text("Distance is missing", exact=False)).to_be_visible()
    page.get_by_role("link", name="Cancellation risk").click()
    page.get_by_role("button", name="50%", exact=True).click()
    expect(page.get_by_role("row", name="False alarms 523 369")).to_be_visible()
    expect(page.get_by_role("row", name="Cost per 1,000 orders ₹5,487 ₹5,023")).to_be_visible()
    page.get_by_role("slider").press("Home")
    expect(page.get_by_role("slider")).to_have_value("0")
    page.get_by_role("link", name="Support assistant").click()
    question = page.get_by_label("Question or ticket")
    send = page.get_by_role("button", name="Send", exact=True)
    question.fill("My dessert was missing from the bag. How do I report it?")
    with page.expect_response(lambda r: r.url.endswith("/support/ask"), timeout=45000) as reply:
        send.click()
    if reply.value.json()["refused"]:
        assert reply.value.json()["guardrails"]["similarity"] == "retrieval assets unavailable"
        expect(page.get_by_text("Escalated to support", exact=True)).to_be_visible()
        page.get_by_label("Request type").select_option("demo")
        question.fill("My dessert was missing from the bag. How do I report it?")
        send.click()
    expect(page.get_by_text("Source · ZPOL-RF-01")).to_be_visible(timeout=45000)
    page.get_by_label("Request type").select_option("ask")
    question.fill("My dessert was missing. What can I do?")
    send.click()
    expect(page.locator(".chat").first.get_by_text("Escalated to support", exact=True)).to_be_visible(timeout=45000)
    browser.close()
print("Browser ETA, missing distance, threshold controls, policy citation and refusal passed.")

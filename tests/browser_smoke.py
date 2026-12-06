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
    page.get_by_label("Question or ticket").fill("My dessert was missing. What can I do?")
    page.get_by_role("button", name="Send", exact=True).click()
    expect(page.get_by_text("Source · ZPOL-RF-01")).to_be_visible()
    browser.close()
print("Browser ETA, missing distance, threshold controls and policy citation passed.")

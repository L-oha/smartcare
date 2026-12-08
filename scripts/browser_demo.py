"""Exercise the core patient journey in a browser against a demo instance."""
import os
import sys
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.getenv("PLAYWRIGHT_CHROME_EXECUTABLE") or None
    )
    page = browser.new_page()
    page.goto(sys.argv[1])
    email = f"smoke-{uuid4().hex}@example.com"
    password = uuid4().hex

    def button(label, parent=page):
        return parent.get_by_role("button", name=label, exact=True)

    button("Create account").click()
    page.get_by_label("Full name").fill("Demo Patient")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    button("Create account", page.locator("form")).click()
    expect(page.get_by_role("heading", name="Hello, Demo.")).to_be_visible()
    button("Sign out").click()
    button("Sign in").click()
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    button("Sign in", page.locator("form")).click()
    expect(page.get_by_role("heading", name="Hello, Demo.")).to_be_visible()
    button("AI Assistant").click()
    page.locator("textarea").fill("Family medicine in the afternoon")
    button("Find suitable times").click()
    expect(page.locator(".aiResult .slot").first).to_be_visible()
    button("Providers").click()
    button("View availability").first.click()
    expect(button("Book").first).to_be_visible()
    original = page.locator(".slot").first.inner_text()
    page.once("dialog", lambda dialog: dialog.accept("Routine demo appointment"))
    button("Book").first.click()
    expect(page.locator(".status.confirmed")).to_be_visible()
    button("Cancel").click()
    expect(page.locator(".status.cancelled")).to_be_visible()
    button("Providers").click()
    button("View availability").first.click()
    expect(page.locator(".slot").first).to_be_visible()
    assert page.locator(".slot").first.inner_text() == original
    browser.close()
    print("Browser journey passed: registration, sign-in, assistant, booking, and cancellation")

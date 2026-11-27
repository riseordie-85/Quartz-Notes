#!/usr/bin/env python3
"""A sign-in the server no longer accepts (it ran out, or the account changed) takes the web app back to the
sign-in screen with a note saying why, instead of a dead end reading "Couldn't load your notes".

Usage: signin_test.py BASE_URL OUT_DIR (after seed.py)
"""
import asyncio
import sys

from playwright.async_api import async_playwright, expect

BASE, OUT = sys.argv[1].rstrip("/"), sys.argv[2]
EMAIL, PASSWORD = "demo@test.local", "testpass123"

# Keeps the sign-in the browser has, but spoils its signature: the server turns it down, though it hasn't
# run out as far as the browser can tell. That's what a browser sees when its sign-in is no longer accepted.
SPOIL_JS = """() => {
  const saved = JSON.parse(localStorage.getItem("pocketbase_auth"))
  const [head, body, sig] = saved.token.split(".")
  saved.token = [head, body, sig.slice(0, -4) + (sig.endsWith("AAAA") ? "BBBB" : "AAAA")].join(".")
  localStorage.setItem("pocketbase_auth", JSON.stringify(saved))
}"""


def ok(msg):
    print("ok:", msg)


async def sign_in(page):
    await page.fill("input[type=email]", EMAIL)
    await page.fill("input[type=password]", PASSWORD)
    await page.click("button[type=submit]")
    await expect(page.get_by_role("heading", name="Quick notes")).to_be_visible()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await (await browser.new_context(viewport={"width": 1280, "height": 860})).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        await page.goto(BASE)
        await sign_in(page)
        ok("signed in")

        await page.evaluate(SPOIL_JS)
        await page.reload()
        await expect(page.locator("form.card")).to_be_visible()
        await expect(page.get_by_role("status")).to_contain_text("signed out")
        await expect(page.get_by_text("Couldn't load your notes")).to_have_count(0)
        await page.screenshot(path=f"{OUT}/s01_signed_out.png")
        ok("a sign-in the server turns down goes back to the sign-in screen, saying why")

        await sign_in(page)
        await expect(page.locator("article.note").first).to_be_visible()
        await page.reload()
        await expect(page.get_by_role("heading", name="Quick notes")).to_be_visible()
        ok("signing in again brings the notes back, and stays signed in")

        await page.locator("button[title='Sign out']").click()
        await expect(page.locator("form.card")).to_be_visible()
        await expect(page.get_by_role("status")).to_have_count(0)
        ok("signing out on purpose shows no notice")

        assert not errors, errors
        await browser.close()


asyncio.run(main())

"""Browser smoke test against a production frontend and a disposable local API."""

import json
import os
import secrets
import socket
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import uvicorn
from playwright.sync_api import expect, sync_playwright

from backend import database
from backend.main import app
from backend.services import review_analyzer

WEB = os.getenv("REVIEWPULSE_SMOKE_WEB", "http://127.0.0.1:3001")
API_PORT = int(os.getenv("REVIEWPULSE_SMOKE_API_PORT", "8001"))
API = f"http://127.0.0.1:{API_PORT}"


class Provider:
    """Exercise the real prompt, parser and batch workers without a network client."""

    def __init__(self):
        self.ready = threading.Event()
        self.fail_second = False
        self.calls = []

    def respond(self, *, contents, **kwargs):
        batch, _ = json.JSONDecoder().raw_decode(
            contents.split("Reviews:", 1)[1].lstrip()
        )
        ids = [review["review_id"] for review in batch]
        self.calls.append(ids)
        if not self.ready.wait(timeout=15) or (self.fail_second and 11 in ids):
            raise RuntimeError("Simulated outage")
        results = []
        for rid in ids:
            if rid <= 5:
                values = "Crash/Bug", "Negative", -0.9, "Settings screen crash"
            elif rid >= 19:
                values = "Crash/Bug", "Negative", -0.5, "Not enough information"
            else:
                values = "Other", "Neutral", 0, "No issue reported"
            category, sentiment, score, cause = values
            results.append(
                dict(
                    review_id=rid,
                    category=category,
                    sentiment=sentiment,
                    score=score,
                    root_cause=cause,
                )
            )
        return SimpleNamespace(text=json.dumps(results))


def exercise(page, provider):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    # Block any requests to unrelated servers, including another local demo.
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith((WEB + "/", API + "/"))
            else route.abort()
        ),
    )
    page.set_default_timeout(7000)
    page.goto(WEB)
    email = page.get_by_label("Email", exact=True)
    password = page.get_by_label("Password", exact=True)
    login = page.get_by_role("button", name="Sign in", exact=True)
    expect(email).to_be_visible()
    await_board = page.get_by_role("button", name="Analyze Reviews")
    expect(await_board).to_have_count(0)
    email.fill("pm@reviewpulse.local")
    password.fill("incorrect")
    login.click()
    expect(page.locator("form").get_by_role("alert")).to_contain_text(
        "Check your email"
    )
    password.fill(os.environ["REVIEWPULSE_DEMO_PASSWORD"])
    login.click()
    expect(await_board).to_be_visible()
    print("PASS protected start, rejected password and valid login")
    main = page.locator("main")
    analyze = main.get_by_role("button", name="Analyze Reviews")
    retry = main.get_by_role("button", name="Retry Pending Reviews")
    card = main.get_by_role("heading", name="Investigate: Settings screen crash")

    def column_count(status):
        column = main.locator(
            "section", has=page.get_by_role("heading", name=status, exact=True)
        )
        return column.locator('[data-slot="badge"]').first

    def drag_with_keyboard(title, steps_right):
        # @hello-pangea/dnd keyboard sensor: Space lifts, arrows move between columns, Space drops.
        handle = main.locator(
            "[data-rfd-drag-handle-draggable-id]",
            has=page.get_by_role("heading", name=title),
        )
        handle.focus()
        page.keyboard.press("Space")
        for _ in range(steps_right):
            page.wait_for_timeout(250)
            page.keyboard.press("ArrowRight")
        page.wait_for_timeout(250)
        with page.expect_response(
            lambda response: (
                response.request.method == "PATCH" and response.url.endswith("/status")
            )
        ) as saved:
            start = time.perf_counter()
            page.keyboard.press("Space")
        assert saved.value.ok
        print(
            f"Board drop to API response: {(time.perf_counter() - start) * 1000:.0f} ms"
        )

    def visit(path):
        page.locator(f'nav a[href="/{path}"]').first.click()
        expect(page).to_have_url(f"{WEB}/{path}")

    expect(main).to_contain_text("No tasks yet")
    expect(retry).to_be_disabled()
    visit("reviews")
    expect(main.get_by_text("Not analyzed", exact=True)).to_have_count(20)
    visit("analytics")
    expect(main).to_contain_text("No current analysis results")
    assert not provider.calls
    print("PASS empty Board, Reviews and Analytics without inference")

    visit("board")
    analyze.click()
    expect(main.get_by_role("button", name="Analyzing…")).to_be_disabled()
    provider.ready.set()
    expect(main).to_contain_text("Analysis complete")
    expect(main).to_contain_text("Analysis complete · 20 reviews processed")
    expect(card).to_be_visible()
    card.click()
    dialog = page.get_by_role("dialog")
    sources = dialog.get_by_label("Source reviews")
    expect(sources).to_contain_text("Source reviews (5)")
    samples = Path(__file__).resolve().parents[2] / "data" / "sample_reviews.json"
    for row in json.loads(samples.read_text(encoding="utf-8"))[:5]:
        expect(sources.get_by_text(row["text"], exact=True)).to_be_visible()
    dialog.get_by_label("Add a note").fill("Reproduced in the settings screen.")
    dialog.get_by_role("button", name="Post note").click()
    expect(dialog.get_by_text("Reproduced in the settings screen.")).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()
    drag_with_keyboard(
        "Investigate: Settings screen crash", 2
    )  # To Do -> In Progress -> Resolved
    expect(column_count("Resolved")).to_have_text("1")
    page.reload()
    expect(column_count("Resolved")).to_have_text("1")
    visit("reviews")
    expect(main).to_contain_text("Crash/Bug · Negative · Score -0.90")
    expect(main).to_contain_text("Possible root cause · Settings screen crash")
    expect(main).to_contain_text("Not enough information")
    category = main.get_by_role("combobox", name="Category")
    category.select_option("Crash/Bug")
    expect(main).to_contain_text("7 of 20 reviews")
    category.select_option("")
    expect(main).to_contain_text("20 of 20 reviews")
    upload = main.locator('input[type="file"]')
    upload.set_input_files(dict(name="bad.txt", mimeType="text/plain", buffer=b"x"))
    expect(main.get_by_role("alert")).to_contain_text("Choose a .csv or .json file")
    upload.set_input_files(
        dict(name="demo.csv", mimeType="text/csv", buffer=b"rating,text,date")
    )
    expect(main).to_contain_text("demo.csv")
    # The upload endpoint exists now: a valid file enables Upload for the project owner.
    expect(main.get_by_role("button", name="Upload", exact=True)).to_be_enabled()
    visit("analytics")
    expect(main).to_contain_text("Analyzed reviews · 20")
    expect(main.locator("dd").nth(2)).to_have_text("35%")
    expect(main.locator("dd").nth(3)).to_have_text("0")
    for title in ("Category", "Sentiment", "Rating distribution", "Daily trend"):
        expect(main.get_by_text(title, exact=True).first).to_be_visible()
    print(
        "PASS five verbatim sources, category filter, demo file guard and chart labels"
    )
    print("PASS loading, summary, persisted move, review fields and analytics")

    visit("board")
    provider.fail_second = True
    analyze.click()
    expect(main.get_by_role("alert")).to_contain_text("Some reviews await analysis")
    expect(main).to_contain_text("Pending analysis · 10")
    expect(column_count("Resolved")).to_have_text("1")
    visit("reviews")
    expect(main.get_by_text("Pending analysis", exact=True)).to_have_count(10)
    expect(main).not_to_contain_text("Not enough information")
    visit("analytics")
    expect(main).to_contain_text("Analyzed reviews · 10")
    expect(main.locator("dd").nth(2)).to_have_text("50%")
    print("PASS partial failure, old board retained, stale rows excluded")

    visit("board")
    provider.fail_second = False
    provider.calls.clear()
    provider.ready.clear()
    retry.click()
    expect(main.get_by_role("button", name="Retrying…")).to_be_disabled()
    visit("analytics")
    expect(main).to_contain_text("Analyzed reviews · 10")
    provider.ready.set()
    expect(main).to_contain_text("Analyzed reviews · 20")
    expect(main.locator("dd").nth(2)).to_have_text("35%")
    assert provider.calls == [list(range(11, 21))]
    visit("board")
    expect(main).to_contain_text("Pending analysis · 0")
    expect(retry).to_be_disabled()
    analyze.click()
    expect(main).to_contain_text("Analysis complete")
    expect(card).to_have_count(1)
    expect(column_count("Resolved")).to_have_text("1")
    visit("reviews")
    upload.set_input_files(
        dict(
            name="one.csv",
            mimeType="text/csv",
            buffer=b"rating,text,date\n5,Review imported in smoke,2026-12-21",
        )
    )
    main.get_by_role("button", name="Upload", exact=True).click()
    expect(main).to_contain_text("Done: 1 new · 0 updated · 0 skipped")
    expect(main).to_contain_text("Review imported in smoke")
    visit("board")
    page.set_viewport_size({"width": 390, "height": 844})
    assert main.evaluate("el => el.scrollWidth <= el.clientWidth")
    page.set_viewport_size({"width": 1280, "height": 800})
    page.get_by_role("button", name="Sign out").click()
    expect(login).to_be_visible()
    expect(await_board).to_have_count(0)
    print("PASS sign-out hides protected board")
    assert not errors, errors
    print("PASS pending-only retry during navigation, refresh, dedup and mobile width")


def main():
    os.environ.pop("DATABASE_URL", None)
    provider = Provider()
    with (
        tempfile.TemporaryDirectory() as tmp,
        socket.socket() as sock,
        patch.object(review_analyzer, "BATCH_SIZE", 10),
        patch.object(database, "DB", Path(tmp) / "browser.db"),
        patch.dict(
            os.environ,
            GEMINI_API_KEY="offline-only",
            REVIEWPULSE_DEMO_PASSWORD=secrets.token_hex(20) + "a2",
            REVIEWPULSE_CORS_ORIGINS=WEB,
        ),
        patch.object(review_analyzer.genai, "Client") as factory,
    ):
        factory.return_value.models.generate_content.side_effect = provider.respond
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", API_PORT))
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started, "Temporary server failed to start"
            with sync_playwright() as pw:
                executable = os.getenv("REVIEWPULSE_SMOKE_BROWSER")
                options = (
                    {"executable_path": executable}
                    if executable
                    else {"channel": "chrome"}
                )
                browser = pw.chromium.launch(headless=True, **options)
                try:
                    exercise(browser.new_page(), provider)
                finally:
                    browser.close()
        finally:
            provider.ready.set()
            server.should_exit = True
            worker.join(timeout=10)


if __name__ == "__main__":
    main()

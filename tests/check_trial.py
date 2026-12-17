"""Smoke-test the exact Pages artifact with a fresh Chrome profile."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


def check(origin):
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith(origin) else route.abort())
        response = page.goto(origin)
        assert response.ok
        csp = page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content")
        assert "connect-src 'none'" in [s.strip() for s in csp.split(";")]
        page.locator("#view").get_by_text("طفل جديد", exact=False).first.wait_for(timeout=15000)
        assert page.evaluate("ARST.APP.channel") == "trial"
        assert page.evaluate("ARST.DB.name") == "ar_session_tracker__trial"
        assert page.evaluate("ARST.Sync.on()") is False
        assert not errors, errors
        print("Trial home, storage isolation and disabled sheet sync verified")
        browser.close()


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory="site")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()

"""Exercise Highway Frame at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_popup(browser, base, screenshots):
    # Use the actual MapLibre renderer with a local blank style and a centred fixture.
    page = browser.new_page(viewport={"width": 320, "height": 760}, color_scheme="dark")
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
    page.route("**/config.json*", lambda route: route.fulfill(json={"mapStyle": base + "/test-style.json", "placeLimit": 1}))
    page.route("**/test-style.json", lambda route: route.fulfill(json={"version": 8, "sources": {}, "layers": []}))
    page.route("**/data/cameras.json", lambda route: route.fulfill(json={
        "retrieved": "2026-12-01T00:00:00Z", "cameras": [
            dict(id="1", name="Langley unplaced"),
            dict(id="2", group="site", name="Langley Test - N", lat=49.1, lon=-122.6, highway="1"),
            dict(id="3", group="site", name="Langley Test - S", lat=49.1, lon=-122.6, highway="1"),
        ]}))
    page.goto(base + "/highwayframe/")
    canvas = page.locator("#map canvas")
    canvas.scroll_into_view_if_needed()
    popup = page.locator(".maplibregl-popup-content")
    # Retry while the GeoJSON worker indexes the point.
    for _ in range(60):
        canvas.click()
        if popup.is_visible():
            break
        page.wait_for_timeout(100)
    assert popup.is_visible()
    for scheme in ("light", "dark"):
        page.emulate_media(color_scheme=scheme)
        assert popup.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(255, 255, 255)"
        for item in ("strong", "button.maplibregl-popup-close-button"):
            assert popup.locator(item).evaluate("e => getComputedStyle(e).color") == "rgb(0, 0, 0)"
    outer = page.locator("#map").bounding_box()
    box = popup.bounding_box()
    for axis, size in (("x", "width"), ("y", "height")):
        assert outer[axis] <= box[axis] and box[axis] + box[size] <= outer[axis] + outer[size]
    popup.locator(".maplibregl-popup-close-button").click(trial=True, timeout=3000)
    page.locator("#map").screenshot(path=str(screenshots / "mobile-popup.png"))
    assert popup.locator("strong").inner_text() == "Highway 1 · Langley Test"
    assert page.locator(".site").count() == 1
    popup.get_by_role("button", name="View 2 cameras").click()
    assert page.locator(".site:focus figure").count() == 2
    page.locator("#query").fill("No matching record")
    assert popup.count() == 0
    page.close()


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "highwayframe")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                import os
                browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                base = f"http://127.0.0.1:{server.server_port}"
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
                page.route("https://tiles.openfreemap.org/styles/positron", lambda route: route.fulfill(
                    json={"version": 8, "sources": {}, "layers": []}))
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/highwayframe/")
                page.wait_for_function("() => document.querySelector('#finding').textContent.includes('camera sites')")
                page.wait_for_function("() => document.querySelector('#map canvas')")
                assert "langley" in page.locator("#finding").inner_text().lower()
                page.locator("#query").fill("Revelstoke")
                page.wait_for_function("() => document.querySelector('#frames').textContent.includes('Revelstoke')")
                page.locator("#query").fill("10")
                page.wait_for_function("() => !document.querySelector('#frames').textContent.includes('Highway 1 ·')")
                assert "Highway 10" in page.locator("#frames").inner_text()
                page.locator("#query").fill('<img src=x onerror="alert(1)">')
                html = page.locator("#finding").inner_html()
                assert "<img" not in html
                assert page.locator('img[src="x"]').count() == 0
                page.locator("#query").fill("Langley")
                page.wait_for_function(
                    "() => { const frames = document.querySelector('#frames'); return frames && (frames.querySelector('img') || frames.querySelector('.miss')); }"
                )
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                page.get_by_role("button",name="Calgary, AB").click()
                page.get_by_role("button",name="Deerfoot").click()
                assert "trafficcam.calgary.ca" in page.locator(".site figcaption a").first.get_attribute("href")
                assert page.locator("#map").is_visible()
                page.get_by_role("button",name="Toronto, ON").click()
                page.get_by_role("button",name="Gardiner").click()
                assert "opendata.toronto.ca" in page.locator(".site figcaption a").first.get_attribute("href")
                page.goto(base+"/highwayframe/#area=ns&q=Seal+Island")
                page.wait_for_function("document.querySelector('#query').value==='Seal Island'")
                assert page.locator("#map").is_hidden()
                assert "without coordinates" in page.locator("#map-note").inner_text()
                assert "Crown copyright" in page.locator("#frames").inner_text()
                assert "novascotia.ca" in page.locator(".site figcaption a").first.get_attribute("href")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.reload()
                page.wait_for_function("document.querySelector('#query').value==='Seal Island'")
                page.set_viewport_size({"width": 320, "height": 800})
                for area, query, host in [("nl","Wabush","www.gov.nl.ca/ti/roads/cameras/wabush/"),
                                          ("van","Cambie","trafficcams.vancouver.ca"),
                                          ("surrey","152","blob.core.windows.net")]:
                    page.goto(base+"/highwayframe/#area="+area+"&q="+query)
                    page.wait_for_function("q => document.querySelector('#query').value === q", arg=query)
                    href = page.locator(".site a.source-view").first.get_attribute("href")
                    assert host in href
                    assert page.locator("#reload").is_hidden()
                    assert page.locator("#map").is_visible()
                    assert not page.locator(".site .miss").count()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.locator("#inline-only").check()
                assert "Clear the checkbox" in page.locator("#finding").inner_text()
                assert page.locator("#map").is_hidden() and page.locator(".site").count()==0
                assert "inline=1" in page.locator("#share").get_attribute("href")
                page.reload()
                page.wait_for_function("document.querySelector('#finding').textContent.includes('Clear the checkbox')")
                assert page.locator("#inline-only").is_checked()
                page.locator("#inline-only").uncheck()
                assert page.locator(".source-view").first.is_visible()
                page.get_by_role("button",name="All areas").click()
                assert "at the source" in page.locator("#display-count").inner_text()
                page.locator("#inline-only").check()
                assert page.locator(".site").count()>0 and not page.locator(".site .source-view").count()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.get_by_role("button",name="British Columbia").click()
                assert page.locator("#reload").is_visible()
                page.get_by_role("button",name="Langley").click()
                assert page.locator("#map").is_visible()
                page.goto(base+'/highwayframe/#area=bc&q=5+Coquihalla+Summit')
                page.wait_for_selector('.site a[href*="roadpulse/?view=history&road=5"]')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert not errors, errors
                check_popup(browser, base, screenshots)
                browser.close()
            print("Browser checks passed: project subpath, highway 10, safe text and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()

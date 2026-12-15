"""Before/after evaluation on a real Android phone: AppiumLibrary locators vs ManinaLibrary (backend=appium).

    MANINA_API_KEY=... python examples/eval_appium.py <appium-url> <serial> [case-name ...]

Uses the same objects a Robot suite uses: AppiumLibrary opens the application, its ``Click Element`` taps the
locator, and ManinaLibrary's ``Manina Click`` taps through AppiumLibrary's open driver. For each case: open the
screen, tap the best locator written from ``Get Source`` (if there is one), check the next screen; open the
screen again, ``Manina Click <description>``, check the next screen. Our test pages in examples/pages are served
to the phone's stock browser through ``adb reverse`` and report every tap to /hit, so web and canvas taps are
judged by what the page saw. Writes docs/eval-appium/<case>-before.jpg (Manina's point in red), -after.jpg and
results.json. Written for an Android 13 test phone (MIUI 14, Chinese UI) with the UiAutomator2 server already
installed. Harmless screens only.
"""
import http.server
import json
import os
import re
import statistics
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

from AppiumLibrary import AppiumLibrary
from PIL import Image, ImageDraw

from ManinaLibrary import ManinaLibrary
from ManinaLibrary.client import Client
from ManinaLibrary.devices import AppiumDevice

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "eval-appium")
PAGES = os.path.join(HERE, "pages")
PORT = 23518
os.makedirs(OUT, exist_ok=True)
URL, SERIAL, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]


def adb(*args):
    return subprocess.run(["adb", "-s", SERIAL, *args], capture_output=True, text=True).stdout


# -- the page server: serves examples/pages and records what each page reports to /hit ----------------
hits = []


class Pages(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/hit":
            hits.append(parse_qs(u.query).get("h", [""])[0])
            self.send_response(204)
            self.end_headers()
            return
        try:
            body = open(os.path.join(PAGES, os.path.basename(u.path)), "rb").read()
        except OSError:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Pages).serve_forever, daemon=True).start()
adb("reverse", "tcp:%d" % PORT, "tcp:%d" % PORT)

# -- AppiumLibrary + ManinaLibrary --------------------------------------------------------------------
appium = AppiumLibrary(timeout=2)
appium.open_application(URL, platformName="Android", automationName="UiAutomator2", udid=SERIAL, noReset=True,
                        newCommandTimeout=600, skipServerInstallation=True, skipDeviceInitialization=True)
driver = appium._current_application()
lib = ManinaLibrary(backend="appium")
lib._dev = lambda: AppiumDevice(appium)  # what BuiltIn().get_library_instance("AppiumLibrary") returns in a suite
calls = []
_post = Client._post


def timed_post(self, path, body):
    t = time.time()
    out = _post(self, path, body)
    calls.append({"ms": int((time.time() - t) * 1000), "out": out})
    return out


Client._post = timed_post


def private(xml):
    """Account numbers and the values at the right of Settings rows (network names), as boxes."""
    return [[int(v) for v in m.groups()] for m in re.finditer(
        r'<[^>]*?(?:text="\d{6,}"|resource-id="[^"]*text_right")[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)]


def shot():
    """The screen and the private boxes on it, read together."""
    import io
    return Image.open(io.BytesIO(driver.get_screenshot_as_png())).convert("RGB"), private(driver.page_source)


def save(img, boxes, name):
    """360 px wide JPEG, with the private boxes blacked out."""
    draw = ImageDraw.Draw(img)
    for b in boxes:
        draw.rectangle(b, fill=(0, 0, 0))
    img.resize((360, round(img.height * 360 / img.width))).save(os.path.join(OUT, name), quality=80)


def settle():
    """Wait until two screenshots in a row are equal (at most about 5 s)."""
    prev = None
    for _ in range(12):
        s = driver.get_screenshot_as_base64()
        if s == prev:
            return
        prev = s
        time.sleep(0.4)


# -- screens and checks -------------------------------------------------------------------------------

def web(name):
    def open_():
        driver.execute_script("mobile: deepLink", {"url": "http://127.0.0.1:%d/%s?r=%d" % (PORT, name, time.time() * 1000),
                                                   "package": "com.android.browser", "waitForLaunch": False})
        time.sleep(3)
    return open_


def settings():
    driver.terminate_app("com.android.settings")
    driver.activate_app("com.android.settings")
    time.sleep(1.5)


def hit(h):
    def verify():
        for _ in range(8):
            if h in hits:
                return True, "page saw %s" % h
            time.sleep(0.25)
        return False, "page saw %s" % (hits or "nothing")
    return verify


def opened(title):
    def verify():
        for _ in range(6):
            src = driver.page_source
            if 'text="%s"' % title in src and "搜索系统设置项" not in src:
                return True, "opened %s" % title
            time.sleep(0.4)
        return False, "did not open %s" % title
    return verify


CANVAS = None  # drawn on a canvas: no element exists for it
# (name, kind, open, description, AppiumLibrary locator or None, verify); positional XPath does not count
CASES = [
    ("terms-link", "web link in text", web("links.html"), "Terms of Service link",
     'android=new UiSelector().text("Terms of Service")', hit("terms")),
    ("privacy-link", "web link in text", web("links.html"), "Privacy Policy link",
     'android=new UiSelector().text("Privacy Policy")', hit("privacy")),
    ("continue-button", "web, labelled", web("links.html"), "blue Continue button",
     'android=new UiSelector().text("Continue")', hit("continued")),
    ("icon-heart", "web icon-only", web("icons.html"), "heart icon in the top bar", None, hit("pressed-heart")),
    ("icon-share", "web icon-only", web("icons.html"), "share icon in the top bar", None, hit("pressed-share")),
    ("icon-trash", "web icon-only", web("icons.html"), "trash can icon in the top bar", None, hit("pressed-trash")),
    ("canvas-purple", "canvas", web("canvas.html"), "purple fruit", CANVAS, hit("fruit-purple")),
    ("canvas-green", "canvas", web("canvas.html"), "green fruit", CANVAS, hit("fruit-green")),
    ("canvas-bar", "canvas chart", web("canvas.html"), "the tallest bar in the Visits per day chart", CANVAS, hit("bar-Wed-90")),
    ("game-pause", "canvas game icon", web("game.html"), "pause button at the top right of the game", CANVAS, hit("game-pause")),
    ("game-settings", "canvas game icon", web("game.html"), "gear icon at the top right of the game", CANVAS, hit("game-settings")),
    ("game-coin", "canvas game", web("game.html"), "gold coin", CANVAS, hit("game-coin")),
    ("game-play", "canvas game", web("game.html"), "PLAY button", CANVAS, hit("game-play")),
] + [("settings-" + i, "native, labelled", settings, t, 'android=new UiSelector().text("%s")' % t, opened(t))
     for i, t in [("wallpaper", "壁纸与个性化"), ("lock-screen", "锁屏"), ("notifications", "通知与状态栏"), ("home-screen", "桌面")]]


def run(name, kind, open_, description, locator, verify):
    row = {"name": name, "kind": kind, "description": description, "locator": locator}
    if locator is None:
        row["selector"] = "impossible"
    else:
        open_()
        settle()
        hits.clear()
        try:
            appium.click_element(locator)
            time.sleep(1.2)
            settle()
            ok, detail = verify()
            row["selector"] = "right" if ok else "wrong"
            row["selector_detail"] = detail
        except Exception as e:  # AppiumLibrary fails when the locator matches nothing
            row["selector"] = "impossible"
            row["selector_detail"] = "not found: %s" % str(e).splitlines()[0][:120]
    open_()
    settle()
    hits.clear()
    before, before_boxes = shot()
    n = len(calls)
    t = time.time()
    try:
        x, y = lib.manina_click(description)
        row["keyword_ms"] = int((time.time() - t) * 1000)
        time.sleep(1.2)
        settle()
        ok, detail = verify()
        row["manina"] = "right" if ok else "wrong"
        row["manina_detail"] = detail
    except AssertionError as e:
        x = y = None
        row["manina"] = "not found"
        row["manina_detail"] = str(e)
    row["calls"] = [c["ms"] for c in calls[n:]]
    row["server_ms"] = [c["out"].get("latency_ms") for c in calls[n:]]
    if x is not None:  # Manina Click returns tap coordinates; this phone taps in screenshot pixels
        ImageDraw.Draw(before).ellipse([x - 28, y - 28, x + 28, y + 28], outline=(230, 30, 30), width=8)
    after, after_boxes = shot()
    save(before, before_boxes, name + "-before.jpg")
    save(after, after_boxes, name + "-after.jpg")
    print(json.dumps(row, ensure_ascii=False), flush=True)
    return row


adb("shell", "settings put system accelerometer_rotation 0")  # keep portrait for the run (the browser follows the sensor)
adb("shell", "settings put system user_rotation 0")
ROWS = os.path.join(OUT, "rows.jsonl")  # one line per finished case, so a stopped run picks up where it was
rows = [json.loads(l) for l in open(ROWS)] if os.path.exists(ROWS) else []
try:
    for c in CASES:
        if (ONLY and c[0] not in ONLY) or any(r["name"] == c[0] for r in rows):
            continue
        rows.append(run(*c))
        with open(ROWS, "a") as f:
            f.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
finally:
    adb("shell", "settings put system accelerometer_rotation 1")
    appium.close_application()

if len(rows) < len([c for c in CASES if not ONLY or c[0] in ONLY]):
    sys.exit("%d cases done; run again to finish" % len(rows))
ms = sorted(m for r in rows for m in r["calls"])
server = sorted(m for r in rows for m in r["server_ms"] if m is not None)
q = lambda a, p: a[min(len(a) - 1, int(p * len(a)))] if a else None
summary = {
    "cases": len(rows),
    "selector": {k: sum(r["selector"] == k for r in rows) for k in ("right", "wrong", "impossible")},
    "manina": {k: sum(r["manina"] == k for r in rows) for k in ("right", "wrong", "not found")},
    "calls": len(ms),
    "round_trip_ms": {"median": q(ms, 0.5), "p90": q(ms, 0.9)},
    "server_ms": {"median": q(server, 0.5), "p90": q(server, 0.9)},
    "keyword_ms": {"median": statistics.median(r["keyword_ms"] for r in rows if "keyword_ms" in r)},
    "cost_usd": round(len(ms) * 0.0003, 4),
}
print(json.dumps(summary))
with open(os.path.join(OUT, "results.json" if not ONLY else "results-partial.json"), "w") as f:
    json.dump({"summary": summary, "rows": rows}, f, indent=1, ensure_ascii=False)

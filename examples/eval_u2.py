"""Before/after evaluation on a real Android phone: selector-only vs ManinaLibrary, uiautomator2 backend.

    MANINA_API_KEY=... python examples/eval_u2.py <serial> [case-name ...]

For each case: open the screen, tap the best selector written from d.dump_hierarchy() (if there is one),
check the next screen; open the screen again, tap with ``Manina Click`` and check the next screen.
Writes docs/eval/<case>-before.png (Manina's point in red) and -after.png, and docs/eval/results-u2.json.
Written for an Android 6 test phone (MIUI, English) with the stock browser, Calculator and the
open-source 2048 game (org.secuso.privacyfriendly2048). Harmless screens only.
"""
import json
import os
import statistics
import sys
import time

import uiautomator2 as u2
from PIL import ImageDraw

from ManinaLibrary import ManinaLibrary
from ManinaLibrary.client import Client

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "eval")
PAGE = "/sdcard/Download/mn_test_page.html"
os.makedirs(OUT, exist_ok=True)


def connect(serial):
    for _ in range(5):
        try:
            d = u2.connect(serial)
            d.info
            return d
        except Exception as e:  # the agent on old phones sometimes needs a second start
            print("connect retry:", e)
            time.sleep(3)
    raise SystemExit("could not connect")


d = connect(sys.argv[1])
ONLY = sys.argv[2:]
lib = ManinaLibrary(backend="uiautomator2", serial=sys.argv[1])
from ManinaLibrary.devices import U2Device
lib._device = U2Device(d)
calls = []  # (ms round trip, response)
_post = Client._post


def timed_post(self, path, body):
    t = time.time()
    out = _post(self, path, body)
    calls.append({"ms": int((time.time() - t) * 1000), "out": out})
    return out


Client._post = timed_post


# -- screens ---------------------------------------------------------------------------------------

def launch(pkg, wait=3.0):
    d.press("home")
    d.app_stop(pkg)
    d.shell(["monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"])
    time.sleep(wait)


def settings():
    launch("com.android.settings")


def display():
    settings()
    d(text="Display").click()
    time.sleep(2)


def calculator():
    launch("com.miui.calculator")
    d(description="clear").click()
    time.sleep(0.5)


def calculator_78():
    calculator()
    d(resourceId="com.miui.calculator:id/btn_7_s").click()
    d(resourceId="com.miui.calculator:id/btn_8_s").click()
    time.sleep(0.5)


def game_menu():
    launch("org.secuso.privacyfriendly2048")
    for _ in range(4):  # back to the first board size, so the "next" arrow is shown
        prev = d(resourceId="org.secuso.privacyfriendly2048:id/btn_prev")
        if not prev.exists:
            break
        prev.click()
        time.sleep(0.5)
    state["mode"] = mode()


def game():
    game_menu()
    d(text="Start New Game").click()
    time.sleep(2.5)
    state["board"] = board()


def page():
    d.press("home")
    d.app_stop("com.android.browser")
    d.shell(["am", "start", "-a", "android.intent.action.VIEW", "-t", "text/html",
             "-p", "com.android.browser", "-d", "file://" + PAGE])
    time.sleep(9)


# -- checks ----------------------------------------------------------------------------------------

state = {}


def mode():
    for v in d(className="android.widget.TextView"):
        t = v.get_text() or ""
        if "x" in t and t.replace("x", "").isdigit():
            return t
    return None


def board():
    return [b.get_text() for b in d(className="android.widget.Button")]


def board_reset():
    def verify():
        now = board()
        return now != state.get("board"), "board %s" % ("changed" if now != state.get("board") else "unchanged")
    return verify


def title(text):
    def verify():
        el = d(resourceIdMatches=".*:id/action_bar_title")
        got = el.get_text() if el.exists else None
        if got is None:
            got = (d(className="android.widget.TextView", instance=1).get_text()
                   if d(className="android.widget.TextView", instance=1).exists else None)
        return got == text, "title %r" % got
    return verify


def result(want):
    def verify():
        got = d(resourceId="com.miui.calculator:id/result").get_text() or ""
        ok = got.replace("=", "").strip() == want
        return ok, "result %r" % got
    return verify


def left_calculator():
    def verify():
        act = d.app_current()["activity"]
        return "CalculatorActivity" not in act, act.split(".")[-1]
    return verify


def mode_changed():
    def verify():
        now = mode()
        return now is not None and now != state.get("mode"), "mode %s -> %s" % (state.get("mode"), now)
    return verify


def activity(name):
    def verify():
        act = d.app_current()["activity"]
        return name in act, act.split(".")[-1]
    return verify


def shows(*words):
    def verify():
        xml = d.dump_hierarchy()
        got = [w for w in words if w in xml]
        return bool(got), "shows %s" % (got or "none of %s" % (words,))
    return verify


def strip(rgb):
    """The test page paints its status strip in one colour per control."""
    def verify():
        img = d.screenshot().convert("RGB").crop((0, 300, 1080, 560))
        n = sum(1 for p in img.getdata() if all(abs(a - b) < 6 for a, b in zip(p, rgb)))
        return n > 20000, "%d px of %s in the status strip" % (n, "#%02x%02x%02x" % rgb)
    return verify


# -- cases: (name, kind, setup, description, selector or None, verify) --------------------------------
# selector: what a tester would write from d.dump_hierarchy(); None when no text, description or id
# identifies the target (positional XPath is not counted, it breaks on the next layout change).

CASES = [
    ("settings-display-row", "native, labelled", settings, "Display row in the settings list",
     lambda: d(text="Display"), title("Display")),
    ("settings-sound-row", "native, labelled", settings, "Sound & vibration row",
     lambda: d(text="Sound & vibration"), title("Sound & vibration")),
    ("display-back-arrow", "native icon, labelled", display, "back arrow at the top left",
     lambda: d(description="Back"), title("Settings")),
    ("calculator-7", "native, labelled", calculator, "7 key",
     lambda: d(resourceId="com.miui.calculator:id/btn_7_s"), result("7")),
    ("calculator-delete", "native icon, labelled", calculator_78, "backspace delete key",
     lambda: d(description="delete"), result("7")),
    ("calculator-settings", "native icon, labelled", calculator, "gear icon at the top right",
     lambda: d(description="Settings"), left_calculator()),
    ("game-menu-icon", "native icon, labelled", game_menu, "menu icon at the top left",
     lambda: d(description="Open navigation drawer"), shows("Close navigation drawer", "Settings", "Statistics")),
    ("game-next-mode-arrow", "native icon, id only", game_menu, "right arrow next to the board preview",
     lambda: d(resourceId="org.secuso.privacyfriendly2048:id/btn_next"), mode_changed()),
    ("game-start-button", "native, labelled", game_menu, "Start New Game button",
     lambda: d(text="Start New Game"), activity("GameActivity")),
    ("game-restart-icon", "native icon, id only", game, "circular restart arrow next to the score",
     lambda: d(resourceId="org.secuso.privacyfriendly2048:id/restartButton"), board_reset()),
    ("page-user-agreement-link", "WebView link in a sentence", page, "User Agreement link",
     lambda: d(text="User Agreement"), strip((255, 0, 255))),
    ("page-privacy-policy-link", "WebView link in a sentence", page, "Privacy Policy link",
     lambda: d(text="Privacy Policy"), strip((0, 0, 255))),
    ("page-sign-in-button", "WebView, labelled", page, "Sign in button",
     lambda: d(text="Sign in"), strip((255, 255, 0))),
    ("page-back-icon", "WebView icon, no label", page, "back arrow icon at the top left of the page",
     None, strip((255, 140, 0))),
    ("page-gear-icon", "WebView icon, no label", page, "gear icon at the top right of the page",
     None, strip((0, 255, 255))),
    ("canvas-purple-dot", "canvas", page, "the purple circle", None, strip((128, 0, 0))),
    ("canvas-green-dot", "canvas", page, "the green circle", None, strip((0, 255, 0))),
]


def run(name, kind, setup, description, selector, verify):
    row = {"name": name, "kind": kind, "description": description}
    if selector is None:
        row["selector"] = "impossible"
    else:
        setup()
        obj = selector()
        if obj.exists:
            obj.click()
            time.sleep(2)
            ok, detail = verify()
            row["selector"] = "right" if ok else "wrong"
            row["selector_detail"] = detail
            if not ok:
                d.screenshot().convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + "-selector.png"))
        else:
            row["selector"] = "impossible"
            row["selector_detail"] = "not found"
    setup()
    shot = d.screenshot().convert("RGB")
    n = len(calls)
    t = time.time()
    try:
        x, y = lib.manina_click(description)
        row["keyword_ms"] = int((time.time() - t) * 1000)
        time.sleep(2)
        ok, detail = verify()
        row["manina"] = "right" if ok else "wrong"
        row["manina_detail"] = detail
    except AssertionError as e:
        x = y = None
        row["manina"] = "not found"
        row["manina_detail"] = str(e)
    row["calls"] = [c["ms"] for c in calls[n:]]
    out = calls[-1]["out"]
    row["present_prob"] = out.get("present_prob")
    if x is not None:
        draw = ImageDraw.Draw(shot)
        draw.ellipse([x - 28, y - 28, x + 28, y + 28], outline=(255, 0, 0), width=8)
    shot.resize((540, 960)).save(os.path.join(OUT, name + "-before.png"))
    d.screenshot().convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + "-after.png"))
    print(json.dumps(row, ensure_ascii=False))
    return row


rows = [run(*c) for c in CASES if not ONLY or c[0] in ONLY]
ms = sorted(m for r in rows for m in r["calls"])
summary = {
    "cases": len(rows),
    "selector": {k: sum(r["selector"] == k for r in rows) for k in ("right", "wrong", "impossible")},
    "manina": {k: sum(r["manina"] == k for r in rows) for k in ("right", "wrong", "not found")},
    "calls": len(ms),
    "median_ms": statistics.median(ms) if ms else None,
    "p90_ms": ms[min(len(ms) - 1, int(round(0.9 * (len(ms) - 1))))] if ms else None,
    "cost_usd": round(len(ms) * 0.0003, 4),
}
print(json.dumps(summary))
with open(os.path.join(OUT, "results-u2.json" if not ONLY else "results-partial.json"), "w") as f:
    json.dump({"summary": summary, "rows": rows}, f, indent=1, ensure_ascii=False)

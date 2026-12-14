"""The closed loop behind ``Manina Act``: screenshot, POST /v1/act, run the one returned step, repeat."""
import json
import logging
import time

from PIL import ImageChops

log = logging.getLogger("ManinaLibrary")

SWIPE = {"SWIPE_UP": (0, -1, "up"), "SWIPE_DOWN": (0, 1, "down"),
         "SWIPE_LEFT": (-1, 0, "left"), "SWIPE_RIGHT": (1, 0, "right")}


def changed(a, b):
    """True when two screenshots differ by more than a clock tick in the status bar."""
    small = (54, 96) if a.size[0] <= a.size[1] else (96, 54)
    diff = ImageChops.difference(a.convert("L").resize(small), b.convert("L").resize(small))
    return sum(diff.histogram()[25:]) > 8


class Runner(object):
    def __init__(self, client, device, settle=1.0):
        self.client = client
        self.dev = device
        self.settle = settle

    def run(self, goal, max_steps, plan=None):
        """Returns (answer, steps). Raises AssertionError when ``max_steps`` pass without DONE."""
        history, memo = [], None
        shot = self.dev.screenshot()
        for n in range(1, max_steps + 1):
            out = self.client.act(shot, goal, plan, "\n".join(history[-5:]) or None, memo)
            plan = out.get("planned") or out.get("plan") or plan
            memo = out.get("memo") or memo
            op = out.get("op")
            log.info("manina act %d: %s %s %s", n, op, out.get("step"), out.get("point"))
            if op == "DONE":
                return out.get("answer") or "", n
            action = self.do(out, shot)
            if action is None:  # NOTE: nothing happened on the phone
                continue
            time.sleep(self.settle)
            new = self.dev.screenshot()
            history.append("{} -> {}".format(
                json.dumps(action, ensure_ascii=False),
                "screen changed" if changed(shot, new) else "screen did NOT change"))
            shot = new
        raise AssertionError(
            'Manina Act did not finish "{}" in {} steps. Raise max_steps or split the goal. '
            "Last steps:\n{}".format(goal, max_steps, "\n".join(history[-5:])))

    def do(self, out, shot):
        """Run one step on the phone; returns its history action (None for NOTE)."""
        op = out.get("op")
        sw, sh = shot.size
        w, h = self.dev.size()
        to_tap = lambda p: (int(round(p["x"] * w / float(sw))), int(round(p["y"] * h / float(sh))))  # noqa: E731
        point = out.get("point")
        if op == "TAP" and point:
            self.dev.tap(*to_tap(point))
            return {"action": "tap", "x": point["x"] * 1000 // sw, "y": point["y"] * 1000 // sh}
        if op == "TYPE":
            if point:
                self.dev.tap(*to_tap(point))
            self.dev.type(out.get("text") or "")
            return {"action": "type", "text": out.get("text") or ""}
        if op == "KEY":
            self.dev.key(out.get("key") or "Return")
            return {"action": "key"}
        if op in SWIPE:
            dx, dy, name = SWIPE[op]
            x, y = to_tap(point) if point else (w // 2, h // 2)
            x2 = min(max(x + dx * int(w * 0.4), 1), w - 1)
            y2 = min(max(y + dy * int(h * 0.4), 1), h - 1)
            self.dev.swipe(x, y, x2, y2, 0.3)
            return {"action": "swipe", "direction": name}
        if op in ("DRAG", "FLICK") and point and out.get("to_point"):
            (x, y), (x2, y2) = to_tap(point), to_tap(out["to_point"])
            self.dev.swipe(x, y, x2, y2, 1.0 if op == "DRAG" else 0.1)
            if abs(x2 - x) > abs(y2 - y):
                return {"action": "swipe", "direction": "right" if x2 > x else "left"}
            return {"action": "swipe", "direction": "down" if y2 > y else "up"}
        if op == "BACK":
            self.dev.back()
            return {"action": "back"}
        if op == "HOME":
            self.dev.home()
            return {"action": "home"}
        if op == "OPEN" and out.get("app"):
            if self.dev.open_app(out["app"]):
                return {"action": "open", "app": out["app"]}
            # A display name we can't launch directly: go Home so the next step can tap its icon.
            self.dev.home()
            return {"action": "home"}
        if op == "NOTE":
            return None
        time.sleep(1)  # WAIT, or a step without a target
        return {"action": "wait"}

"""A fake phone and a fake HTTP session, shared by the pytest tests and the robot smoke suite."""
import io

from PIL import Image, ImageDraw


class FakeDriver(object):
    """Just enough of an Appium WebDriver. ``pixels`` is the screenshot size, ``points`` the tap size."""

    def __init__(self, pixels=(1080, 2400), points=None, platform="Android"):
        self.pixels = pixels
        self.points = points or pixels
        self.capabilities = {"platformName": platform}
        self.calls = []
        self.frame = 0

    def get_screenshot_as_png(self):
        img = Image.new("RGB", self.pixels, (255, 255, 255))
        # Each action draws a new frame so the act loop sees the screen change.
        ImageDraw.Draw(img).rectangle([0, 0, self.pixels[0] * (self.frame % 2), self.pixels[1] // 2], fill=(0, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def get_window_size(self):
        return {"width": self.points[0], "height": self.points[1]}

    def _record(self, *call):
        self.calls.append(call)
        self.frame += 1

    def tap(self, positions):
        self._record("tap", positions[0])

    def swipe(self, x1, y1, x2, y2, ms):
        self._record("swipe", (x1, y1, x2, y2))

    def back(self):
        self._record("back")

    def press_keycode(self, code):
        self._record("keycode", code)

    def execute_script(self, script, args):
        self._record("script", script, args)

    def activate_app(self, app):
        self._record("activate", app)

    @property
    def switch_to(self):
        driver = self

        class _Active(object):
            def send_keys(self, text):
                driver._record("type", text)

        class _SwitchTo(object):
            active_element = _Active()

        return _SwitchTo()


class FakeAppiumLibrary(object):
    def __init__(self, driver):
        self.driver = driver

    def _current_application(self):
        return self.driver


class FakeResponse(object):
    def __init__(self, status, body=None, text=""):
        self.status_code = status
        self.ok = 200 <= status < 300
        self._body = body
        self.text = text

    def json(self):
        return self._body


class FakeSession(object):
    """Answers posts in order; the last answer repeats."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers})
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]

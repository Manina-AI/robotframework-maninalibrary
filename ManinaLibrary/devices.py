"""The two ways to reach a phone: AppiumLibrary's open driver, or a uiautomator2 device.

Both take a screenshot (a PIL image) and act in the device's own tap coordinates. ``size()`` is the
screen in tap coordinates, so screenshot pixels can be mapped to it (iOS taps in points, not pixels).
"""
import io

from PIL import Image

KEYS = {"return": "enter", "enter": "enter", "backspace": "del", "delete": "del", "search": "search",
        "tab": "tab", "escape": "back", "back": "back", "home": "home"}
ANDROID_KEYCODES = {"enter": 66, "del": 67, "search": 84, "tab": 61, "back": 4, "home": 3}


class AppiumDevice(object):
    """Uses the application AppiumLibrary has open (``Open Application``)."""

    def __init__(self, appium_library):
        self.lib = appium_library

    @property
    def driver(self):
        return self.lib._current_application()

    def _android(self):
        caps = getattr(self.driver, "capabilities", None) or {}
        return str(caps.get("platformName", "android")).lower() == "android"

    def screenshot(self):
        return Image.open(io.BytesIO(self.driver.get_screenshot_as_png()))

    def size(self):
        s = self.driver.get_window_size()
        return s["width"], s["height"]

    def tap(self, x, y):
        self.driver.tap([(x, y)])

    def swipe(self, x1, y1, x2, y2, duration=0.3):
        self.driver.swipe(x1, y1, x2, y2, int(duration * 1000))

    def back(self):
        self.driver.back()

    def home(self):
        if self._android():
            self.driver.press_keycode(3)
        else:
            self.driver.execute_script("mobile: pressButton", {"name": "home"})

    def type(self, text):
        self.driver.switch_to.active_element.send_keys(text)

    def key(self, name):
        k = KEYS.get(name.lower(), name.lower())
        if self._android() and k in ANDROID_KEYCODES:
            self.driver.press_keycode(ANDROID_KEYCODES[k])
        else:
            self.type("\n" if k == "enter" else "\b" if k == "del" else "")

    def open_app(self, app):
        """Launch by bundle id / package name. Returns False when ``app`` is only a display name."""
        if "." not in app:
            return False
        self.driver.activate_app(app)
        return True


class U2Device(object):
    """A uiautomator2 device (``uiautomator2.connect(serial)``)."""

    def __init__(self, d):
        self.d = d

    def screenshot(self):
        return self.d.screenshot()

    def size(self):
        return tuple(self.d.window_size())

    def tap(self, x, y):
        self.d.click(x, y)

    def swipe(self, x1, y1, x2, y2, duration=0.3):
        self.d.swipe(x1, y1, x2, y2, duration)

    def back(self):
        self.d.press("back")

    def home(self):
        self.d.press("home")

    def type(self, text):
        self.d.send_keys(text)

    def key(self, name):
        self.d.press(KEYS.get(name.lower(), name.lower()))

    def open_app(self, app):
        if "." not in app:
            return False
        self.d.app_start(app)
        return True

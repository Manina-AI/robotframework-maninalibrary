import logging
import time
from typing import Optional

from robot.api import logger
from robot.api.deco import keyword, library

from .act import Runner
from .client import Client, ManinaError, SignedOutError
from .version import VERSION

__version__ = VERSION
__all__ = ["ManinaLibrary", "ManinaError", "SignedOutError"]


@library(scope="GLOBAL", version=VERSION, doc_format="ROBOT")
class ManinaLibrary(object):
    """Find, tap and check mobile elements by describing them in plain language.

    ManinaLibrary adds vision keywords on top of
    [https://github.com/serhatbolsu/robotframework-appiumlibrary|AppiumLibrary]. Each keyword takes a
    screenshot of the phone, asks the [https://manina.ai/llm|Manina] vision model where the described
    element is, and taps or checks it. Use it for targets a locator can't reach: icon-only buttons,
    links inside a sentence, WebViews, canvases and charts. Where a locator already works, keep using it.

    = Setup =

    Set an API key from [https://manina.ai/account/api-keys|manina.ai/account/api-keys] in the
    ``MANINA_API_KEY`` environment variable (or pass ``api_key`` on import), then:

    | ***** Settings *****
    | Library    AppiumLibrary
    | Library    ManinaLibrary
    |
    | ***** Test Cases *****
    | Log in
    |     Open Application    http://127.0.0.1:4723    platformName=Android    automationName=UiAutomator2
    |     Manina Click    blue Login button
    |     Manina Element Should Be Visible    Welcome banner    timeout=10

    = Backends =

    With the default ``backend=appium`` the keywords use the application AppiumLibrary has open
    (``Open Application``). With ``backend=uiautomator2`` they drive an Android device through
    [https://github.com/openatx/uiautomator2|uiautomator2] instead, and AppiumLibrary is not needed:

    | Library    ManinaLibrary    backend=uiautomator2    serial=emulator-5554

    = Descriptions =

    Name what you see: ``blue Continue button``, ``Settings gear icon top right``. When two controls
    share a label, add a landmark: ``Home icon in the bottom navigation bar``. Any language works.

    = Cost =

    Every answered call costs $0.0003 ($0.30 per 1,000); errors are free. A keyword with a ``timeout``
    looks again until the element shows up, and each look is one call. ``Manina Act`` makes one call
    per step.
    """

    def __init__(
        self,
        backend: str = "appium",
        serial: Optional[str] = None,
        api_key: Optional[str] = None,
        min_present: float = 0.5,
        llm: Optional[str] = None,
    ):
        """``backend`` is ``appium`` (default) or ``uiautomator2``. ``serial`` picks the uiautomator2
        device (default: the only one connected). ``api_key`` defaults to ``MANINA_API_KEY``.
        ``min_present`` (0 to 1, default 0.5) is the threshold for "on screen"; raise it to 0.6 or 0.7
        where a wrong tap is costly. ``llm`` is the API base, default ``MANINA_LLM`` or
        https://llm.manina.ai."""
        backend = backend.lower().replace("-", "").replace("_", "")
        if backend not in ("appium", "uiautomator2", "u2"):
            raise ValueError("backend must be appium or uiautomator2, not {!r}".format(backend))
        self.backend = "appium" if backend == "appium" else "uiautomator2"
        self.serial = serial
        self.api_key = api_key
        self.min_present = float(min_present)
        self.llm = llm
        self._client = None
        self._device = None

    # -- keywords ---------------------------------------------------------------------------------

    @keyword
    def manina_click(self, description: str, timeout: float = 0, min_present: Optional[float] = None):
        """Finds the element described by ``description`` and taps its center.

        Looks again until it shows up or ``timeout`` seconds pass (default 0: look once). Fails when it
        is not on screen. Returns the tapped ``x`` and ``y`` in device tap coordinates.

        | Manina Click    Allow button in the permission dialog
        | Manina Click    close icon top right    timeout=5
        """
        hit = self._wait(description, timeout, min_present)
        if not hit["on_screen"]:
            raise AssertionError(self._absent(description, hit))
        self._dev().tap(hit["x"], hit["y"])
        return hit["x"], hit["y"]

    @keyword
    def manina_locate(self, description: str, min_present: Optional[float] = None):
        """Looks once for the element and returns ``on_screen``, ``x`` and ``y``.

        ``x`` and ``y`` are in device tap coordinates (what AppiumLibrary's ``Tap With Positions``
        takes). When ``on_screen`` is false they are only the model's best guess: don't tap them.
        Never fails for an absent element.

        | ${on}    ${x}    ${y} =    Manina Locate    cart icon
        | IF    ${on}    Tap With Positions    100    ${{ (${x}, ${y}) }}
        """
        hit = self._look(description, min_present)
        return hit["on_screen"], hit["x"], hit["y"]

    @keyword
    def manina_element_should_be_visible(
        self, description: str, timeout: float = 0, min_present: Optional[float] = None, message: Optional[str] = None
    ):
        """Fails unless the described element is on screen.

        Looks again until it shows up or ``timeout`` seconds pass (default 0: look once). ``message``
        replaces the default failure message.

        | Manina Element Should Be Visible    green Order placed banner    timeout=10
        """
        hit = self._wait(description, timeout, min_present)
        if not hit["on_screen"]:
            raise AssertionError(message or self._absent(description, hit))

    @keyword
    def manina_act(self, goal: str, max_steps: int = 50, plan: Optional[str] = None):
        """Carries out ``goal`` step by step and returns the answer the model gives at the end.

        Each step takes a screenshot, asks ``POST /v1/act`` for the one next operation (tap, type,
        swipe, back, ...) and runs it. On the first step the server drafts a numbered plan unless you
        pass your own ``plan`` (one step per line). Fails when ``max_steps`` (default 50) pass without
        the goal done. Every step is one call.

        ``Manina Act`` does what the model decides, so give it goals you would let a tester do on
        that device; keep payments, sends and deletions to explicit keywords.

        | Manina Act    Open Wi-Fi settings
        | ${version} =    Manina Act    Find the Android version in About phone
        """
        runner = Runner(self._api(), self._dev())
        answer, steps = runner.run(goal, int(max_steps), plan)
        logger.info("Manina Act finished in {} step(s): {}".format(steps, answer))
        return answer

    # -- internals --------------------------------------------------------------------------------

    def _look(self, description, min_present=None):
        dev = self._dev()
        shot = dev.screenshot()
        mp = self.min_present if min_present is None else float(min_present)
        out = self._api().locate(shot, description, mp)
        p = out.get("point") or {}
        w, h = dev.size()
        sw, sh = shot.size
        hit = {
            "on_screen": bool(out.get("on_screen")),
            "x": int(round(p.get("x", 0) * w / float(sw))),
            "y": int(round(p.get("y", 0) * h / float(sh))),
            "present_prob": out.get("present_prob"),
            "confidence": out.get("confidence"),
            "id": out.get("id"),
        }
        logger.info("Manina {!r}: on_screen={} x={} y={} present={} id={}".format(
            description, hit["on_screen"], hit["x"], hit["y"], hit["present_prob"], hit["id"]))
        return hit

    def _wait(self, description, timeout, min_present):
        deadline = time.time() + float(timeout)
        while True:
            hit = self._look(description, min_present)
            if hit["on_screen"] or time.time() >= deadline:
                return hit
            time.sleep(0.3)

    @staticmethod
    def _absent(description, hit):
        return 'Manina did not find "{}" on screen (present {}, confidence {}).'.format(
            description, hit["present_prob"], hit["confidence"])

    def _api(self):
        if self._client is None:
            self._client = Client(self.api_key, self.llm)
        return self._client

    def _dev(self):
        if self.backend == "appium":
            from robot.libraries.BuiltIn import BuiltIn

            from .devices import AppiumDevice

            return AppiumDevice(BuiltIn().get_library_instance("AppiumLibrary"))
        if self._device is None:
            import uiautomator2

            from .devices import U2Device

            self._device = U2Device(uiautomator2.connect(self.serial))
        return self._device


logging.getLogger("ManinaLibrary").addHandler(logging.NullHandler())

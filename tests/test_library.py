import base64
import io
import sys
import types

import pytest
from PIL import Image

import ManinaLibrary.act as act_mod
import ManinaLibrary.client as client_mod
from ManinaLibrary import ManinaError, ManinaLibrary, SignedOutError
from ManinaLibrary.client import Client
from ManinaLibrary.devices import AppiumDevice

from fakes import FakeAppiumLibrary, FakeDriver, FakeResponse, FakeSession

FOUND = {"point": {"x": 270, "y": 600}, "box": [200, 550, 340, 650], "on_screen": True,
         "present_prob": 0.97, "confidence": 0.9, "id": "loc_1"}
ABSENT = {"point": {"x": 10, "y": 10}, "on_screen": False, "present_prob": 0.05, "confidence": 0.1}


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setattr(client_mod.time, "sleep", lambda s: None)
    monkeypatch.setattr(act_mod.time, "sleep", lambda s: None)
    monkeypatch.delenv("MANINA_LLM", raising=False)


def make(*responses, **kw):
    driver = FakeDriver(**kw)
    session = FakeSession(*responses)
    lib = ManinaLibrary(api_key="k_test")
    lib._client = Client("k_test", session=session)
    lib._dev = lambda: AppiumDevice(FakeAppiumLibrary(driver))
    return lib, driver, session


def sent_image(call):
    return Image.open(io.BytesIO(base64.b64decode(call["json"]["image"])))


def test_locate_request_shape():
    lib, d, s = make(FakeResponse(200, FOUND))
    assert lib.manina_locate("blue Login button") == (True, 540, 1200)
    call = s.calls[0]
    assert call["url"] == "https://llm.manina.ai/v1/locate"
    assert call["headers"]["Authorization"] == "Bearer k_test"
    assert call["headers"]["User-Agent"].startswith("robotframework-maninalibrary/")
    assert call["json"]["text"] == "blue Login button" and call["json"]["min_present"] == 0.5
    img = sent_image(call)
    assert img.format == "JPEG" and img.size == (540, 1200)


def test_click_maps_pixels_to_ios_points():
    # 1170x2532 screenshot, 390x844 point screen: sent 540 wide, so 270 -> 585 px -> 195 pt.
    lib, d, s = make(FakeResponse(200, FOUND), pixels=(1170, 2532), points=(390, 844), platform="iOS")
    assert lib.manina_click("Login") == (195, 433)
    assert d.calls == [("tap", (195, 433))]


def test_absent_locate_does_not_fail_but_click_and_visible_do():
    lib, d, s = make(FakeResponse(200, ABSENT))
    on, x, y = lib.manina_locate("ghost")
    assert on is False
    with pytest.raises(AssertionError, match='did not find "ghost"'):
        lib.manina_click("ghost")
    with pytest.raises(AssertionError, match="^custom$"):
        lib.manina_element_should_be_visible("ghost", message="custom")
    assert d.calls == []


def test_timeout_looks_again_until_found():
    lib, d, s = make(FakeResponse(200, ABSENT), FakeResponse(200, ABSENT), FakeResponse(200, FOUND))
    lib.manina_element_should_be_visible("late", timeout=60)
    assert len(s.calls) == 3


def test_min_present_per_keyword_and_on_import():
    lib, d, s = make(FakeResponse(200, FOUND))
    lib.min_present = 0.7
    lib.manina_locate("x")
    lib.manina_locate("x", min_present=0.3)
    assert [c["json"]["min_present"] for c in s.calls] == [0.7, 0.3]


def test_503_retried_then_succeeds():
    lib, d, s = make(FakeResponse(503, text="busy"), FakeResponse(200, FOUND))
    assert lib.manina_locate("x")[0] is True
    assert len(s.calls) == 2


def test_errors_explained():
    lib, d, s = make(FakeResponse(402, text="no credit"))
    with pytest.raises(ManinaError) as e:
        lib.manina_click("x")
    assert e.value.status == 402 and "top up" in str(e.value)


def test_missing_key(monkeypatch):
    monkeypatch.delenv("MANINA_API_KEY", raising=False)
    lib = ManinaLibrary()
    with pytest.raises(SignedOutError):
        lib._api()


def test_env_base_url(monkeypatch):
    monkeypatch.setenv("MANINA_LLM", "http://localhost:9000/")
    assert Client("k").llm == "http://localhost:9000"


def test_bad_backend():
    with pytest.raises(ValueError):
        ManinaLibrary(backend="selenium")


def test_act_runs_steps_until_done():
    steps = [
        {"op": "TAP", "step": "step 1", "point": {"x": 270, "y": 600}, "planned": "1. Open Wi-Fi\n2. Read it"},
        {"op": "TYPE", "step": "step 2", "point": None, "text": "hello"},
        {"op": "SWIPE_UP", "step": "step 2", "point": None},
        {"op": "NOTE", "step": "step 2", "memo": "Wi-Fi is on"},
        {"op": "DONE", "step": "done", "answer": "Wi-Fi is on"},
    ]
    lib, d, s = make(*[FakeResponse(200, b) for b in steps])
    assert lib.manina_act("Is Wi-Fi on?") == "Wi-Fi is on"
    assert d.calls[0] == ("tap", (540, 1200))
    assert d.calls[1] == ("type", "hello")
    assert d.calls[2] == ("swipe", (540, 1200, 540, 240))  # finger moves up 40% of the screen
    bodies = [c["json"] for c in s.calls]
    assert all(c["url"].endswith("/v1/act") for c in s.calls)
    assert bodies[0]["want_plan"] is True and "plan" not in bodies[0] and "history" not in bodies[0]
    assert bodies[1]["plan"] == "1. Open Wi-Fi\n2. Read it" and "want_plan" not in bodies[1]
    assert bodies[1]["history"] == '{"action": "tap", "x": 500, "y": 500} -> screen changed'
    assert bodies[3]["history"].splitlines()[-1] == '{"action": "swipe", "direction": "up"} -> screen changed'
    assert bodies[4]["memo"] == "Wi-Fi is on"
    assert sent_image(s.calls[0]).size == (540, 1200)


def test_act_own_plan_and_max_steps():
    lib, d, s = make(FakeResponse(200, {"op": "BACK", "step": "step 1"}))
    with pytest.raises(AssertionError, match="in 3 steps"):
        lib.manina_act("Go somewhere", max_steps=3, plan="1. Go")
    assert d.calls == [("back",)] * 3
    assert s.calls[0]["json"]["plan"] == "1. Go"


def test_act_open_by_package_or_name():
    steps = [{"op": "OPEN", "app": "com.android.settings"}, {"op": "OPEN", "app": "Settings"}, {"op": "DONE"}]
    lib, d, s = make(*[FakeResponse(200, b) for b in steps])
    assert lib.manina_act("Open Settings") == ""
    assert d.calls == [("activate", "com.android.settings"), ("keycode", 3)]


def test_act_drag_uses_both_points():
    steps = [{"op": "DRAG", "point": {"x": 100, "y": 100}, "to_point": {"x": 400, "y": 120}}, {"op": "DONE"}]
    lib, d, s = make(*[FakeResponse(200, b) for b in steps])
    lib.manina_act("Move the slider")
    assert d.calls == [("swipe", (200, 200, 800, 240))]
    assert '"direction": "right"' in s.calls[1]["json"]["history"]


def test_uiautomator2_backend(monkeypatch):
    clicks = []

    class FakeU2(object):
        def screenshot(self):
            return Image.new("RGB", (1080, 2400), (255, 255, 255))

        def window_size(self):
            return (1080, 2400)

        def click(self, x, y):
            clicks.append((x, y))

    connected = []
    fake = types.ModuleType("uiautomator2")
    fake.connect = lambda serial=None: connected.append(serial) or FakeU2()
    monkeypatch.setitem(sys.modules, "uiautomator2", fake)
    lib = ManinaLibrary(backend="uiautomator2", serial="emulator-5554", api_key="k")
    lib._client = Client("k", session=FakeSession(FakeResponse(200, FOUND)))
    lib.manina_click("Login")
    assert connected == ["emulator-5554"] and clicks == [(540, 1200)]


def test_appium_backend_uses_open_application(monkeypatch):
    driver = FakeDriver()
    from robot.libraries.BuiltIn import BuiltIn

    monkeypatch.setattr(BuiltIn, "get_library_instance",
                        lambda self, name: FakeAppiumLibrary(driver) if name == "AppiumLibrary" else None)
    lib = ManinaLibrary(api_key="k")
    lib._client = Client("k", session=FakeSession(FakeResponse(200, FOUND)))
    lib.manina_click("Login")
    assert driver.calls == [("tap", (540, 1200))]

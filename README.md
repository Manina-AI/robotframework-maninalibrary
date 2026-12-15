# robotframework-maninalibrary

English | [简体中文](https://github.com/Manina-AI/robotframework-maninalibrary/blob/main/README.zh-CN.md)

**[Try Manina-4B in browser → manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=robotframework-maninalibrary)**

Find, tap and check mobile elements in [Robot Framework](https://robotframework.org) by describing them in plain language:

```robotframework
*** Settings ***
Library    AppiumLibrary
Library    ManinaLibrary

*** Test Cases ***
Log In
    Open Application    http://127.0.0.1:4723    platformName=Android    automationName=UiAutomator2
    Manina Click    blue Login button
    Manina Element Should Be Visible    Welcome banner    timeout=10
```

ManinaLibrary adds vision keywords on top of [AppiumLibrary](https://github.com/serhatbolsu/robotframework-appiumlibrary): it takes a screenshot through the application AppiumLibrary has open, asks the [Manina](https://manina.ai/llm?ref=gh-robotframework) phone-use model where the element is, and taps it. A [uiautomator2](https://github.com/openatx/uiautomator2) device works as an alternative backend.

Keyword documentation: **[ManinaLibrary.html](https://manina-ai.github.io/robotframework-maninalibrary/ManinaLibrary.html)** (generated with libdoc, source in [docs/](docs/ManinaLibrary.html)).

## Quickstart: locate an element in 5 lines

Get an API key at [manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=robotframework-maninalibrary), then send a screenshot and a plain-language target to `POST /v1/locate`:

```python
import base64, requests
img = base64.b64encode(open("screenshot.png", "rb").read()).decode()
r = requests.post("https://llm.manina.ai/v1/locate", json={"image": img, "text": "blue Login button"},
                  headers={"Authorization": "Bearer hsk_live_..."}).json()
print(r["point"] if r["on_screen"] else "not on screen")  # {'x': 1203, 'y': 330}
```

`point` is the tap point in the pixels of the screenshot you sent; don't tap when `on_screen` is `false`. $0.0003 per answered call ($0.30 per 1,000), errors free, $0.10 signup credit. Full reference: [Locate API](https://manina.ai/docs/api-locate).

## Why

AppiumLibrary locators (`id=`, `accessibility_id=`, `xpath=`) only reach what the app exposes in its accessibility tree. Some targets are not there:

- **Icon-only buttons** with no text, content-desc, accessibility id or resource-id.
- **Links inside a sentence** ("I agree to the User Agreement and Privacy Policy"): one text view, so a locator taps its middle.
- **WebViews and mini programs** where the tree is merged or missing.
- **Canvases, charts and games**: the whole thing is one element.

Describe what you see instead. Where a locator already works, keep using it: it is faster and free.

## Quick start

1. Install

   ```sh
   pip install robotframework-maninalibrary robotframework-appiumlibrary
   ```

   (or `pip install "robotframework-maninalibrary[uiautomator2]"` for the uiautomator2 backend)

2. Get an API key at [manina.ai/account/api-keys](https://manina.ai/account/api-keys) (new accounts get $0.10 of credit) and set it

   ```sh
   export MANINA_API_KEY=...
   ```

3. Use it

   ```robotframework
   *** Settings ***
   Library    AppiumLibrary
   Library    ManinaLibrary

   *** Test Cases ***
   Allow Notifications
       Open Application    http://127.0.0.1:4723    platformName=Android    automationName=UiAutomator2
       Manina Click    Allow button in the permission dialog    timeout=5
       ${on}    ${x}    ${y} =    Manina Locate    cart icon
       IF    ${on}    Tap With Positions    100    ${{ (${x}, ${y}) }}
       ${version} =    Manina Act    Find the Android version in About phone
   ```

   Without Appium, drive an Android device through uiautomator2:

   ```robotframework
   Library    ManinaLibrary    backend=uiautomator2    serial=emulator-5554
   ```

## Keywords

| Keyword | Returns | Meaning |
| --- | --- | --- |
| `Manina Click    <description>    timeout=0    min_present=` | `x`, `y` | Find and tap the center. Fails if absent. |
| `Manina Locate    <description>    min_present=` | `on_screen`, `x`, `y` | Look once. Never fails for an absent element. |
| `Manina Element Should Be Visible    <description>    timeout=0    min_present=    message=` | | Fails unless it is on screen. |
| `Manina Act    <goal>    max_steps=50    plan=` | the model's answer | Carry out a goal step by step through `POST /v1/act`. |

`timeout` keeps looking until the element shows up (each look is one call). `x` and `y` are in device tap coordinates, the ones AppiumLibrary's `Tap With Positions` takes (points on iOS, pixels on Android). The screenshot is shrunk to a 540 px wide JPEG before upload and the answer is scaled back.

`Manina Act` asks the server for a numbered plan on the first step (or uses your `plan`, one step per line), then runs one operation per call (tap, type, key, swipe, drag, back, home, open, wait) until the model says the goal is done, and returns its answer. It fails after `max_steps` steps (default 50; raise it for long flows). It does what the model decides, so give it goals you would let a tester do on that device and keep payments, sends and deletions to explicit keywords.

API errors fail with the HTTP status and a plain reason (401 bad key, 402 out of credit, 503 busy; 503 and network errors are retried 3 times).

## Measured on a real phone

**AppiumLibrary backend**, Android 13 test phone, live API, 2026-12-15 ([report](https://github.com/Manina-AI/robotframework-maninalibrary/blob/main/docs/test-report.md#appiumlibrary-backend-real-phone-android-13)):

- **17 targets: Manina right on 16, wrong on 1.** An AppiumLibrary locator was right on 6, wrong on 1, impossible on 10 (3 unlabelled web icons, 7 canvas targets).
- The miss on both sides was the same link wrapped across two lines. On the labelled Settings rows locators were right every time: keep them there.
- Model time median 145 ms per locate; the round trip from our machine in Asia had a median of 565 ms; 17 calls cost $0.0051.

**uiautomator2 backend**, Android 6 test phone, live API, 2026-12-15. Full report with every screenshot: **[docs/test-report.md](https://github.com/Manina-AI/robotframework-maninalibrary/blob/main/docs/test-report.md)**.

- **17 targets: Manina right on 15, wrong on 2.** A selector written from the hierarchy was right on 11, **wrong on 1**, impossible on 4 (1 not judged).
- Manina helped on a link wrapped inside a sentence, an unlabelled WebView icon and canvas content. On labelled native screens selectors were right on every target and Manina added nothing (it missed one row that was only partly visible). Keep selectors there.

## Writing good descriptions

- Name what you see: `blue Continue button`, `Settings gear icon top right`.
- When two controls share a label, add a landmark: `Home icon in the bottom navigation bar`.
- Any language works: `登录按钮`.

## Settings

Library import arguments (`Library    ManinaLibrary    name=value`):

| Argument | Default | Meaning |
| --- | --- | --- |
| `backend` | `appium` | `appium` (uses AppiumLibrary's open application) or `uiautomator2`. |
| `serial` | only device | uiautomator2 device serial. |
| `api_key` | `MANINA_API_KEY` | API key. Prefer the environment variable over writing it in a suite. |
| `min_present` | `0.5` | Threshold for "on screen". Raise it (0.6 to 0.7) where a wrong tap is costly. |
| `llm` | `MANINA_LLM` or `https://llm.manina.ai` | API base URL. |

## FAQ

### How do I tap an element AppiumLibrary can't find?

Describe it: `Manina Click    close icon top right`. The keyword takes a screenshot through your open Appium session, the model returns the position and the keyword taps it there. No new session and no extra Appium plugin.

### Does it work on iOS?

Yes, with AppiumLibrary and XCUITest. Screenshots are in pixels and taps are in points; the library maps between them from the window size.

### How fast is it?

The model answers in 100~300 ms; add the screenshot and the network round trip.

### What does it cost, and what leaves the device?

$0.0003 per answered call ($0.30 per 1,000); errors are free; new accounts get $0.10 of credit. Each call uploads one screenshot, shrunk to 540 px wide. Try the model in your browser first: [Manina Playground](https://manina.ai/llm?ref=gh-robotframework).

## Development

```sh
pip install -e ".[test]"
pytest -q                                                    # unit tests, API mocked
robot --outputdir .robot-out tests/robot/smoke.robot         # smoke suite against a local mock API
python -m robot.libdoc ManinaLibrary docs/ManinaLibrary.html # keyword docs
```

## Links

- Model, Playground and pricing: [manina.ai/llm](https://manina.ai/llm?ref=gh-robotframework)
- API reference: [Locate](https://manina.ai/docs/api-locate), [Act](https://manina.ai/docs/api-act)
- Python without Robot Framework: [uiautomator2-manina](https://github.com/Manina-AI/uiautomator2-manina)
- Appium plugin (`-manina` locator strategy): [appium-manina-plugin](https://github.com/Manina-AI/appium-manina-plugin)

MIT License.

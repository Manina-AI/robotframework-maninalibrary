# Test report: selectors vs ManinaLibrary on a real phone

English | [简体中文](test-report.zh-CN.md)

## AppiumLibrary backend, real phone (Android 13)

Date 2026-12-15. Device: our Android test phone, Redmi Note 11 5G, Android 13 (MIUI 14, Chinese UI), 1080 x 2400, portrait, on USB to a second computer on our LAN. Appium 3.9 with the UiAutomator2 driver 8.7, AppiumLibrary 3.2, `ManinaLibrary    backend=appium`, live calls to the hosted Manina API. Script: [`examples/eval_appium.py`](../examples/eval_appium.py) (the same objects a Robot suite uses: AppiumLibrary opens the app and taps locators with `Click Element`, `Manina Click` taps through AppiumLibrary's open driver); raw results: [`eval-appium/results.json`](eval-appium/results.json). The targets are the same as in the [wdio-manina-service real-phone report](https://github.com/Manina-AI/wdio-manina-service/blob/main/docs/test-report.md#real-phone): our own test pages from [`examples/pages`](../examples/pages) in the stock browser, which report every tap to the script, so a web tap is judged by what the page received; Settings taps are judged by the page that opened. The account and the values at the right of Settings rows are blacked out in the screenshots.

**17 targets: Manina right on 16, wrong on 1, not found on 0.** An AppiumLibrary locator was right on 6, wrong on 1 and impossible on 10.

| # | Target | Kind | Locator | Manina | Round trip ms |
|---|---|---|---|---|---|
| 1 | Test page: "Terms of Service" link inside a sentence | web link in text | right (`android=new UiSelector().text("Terms of Service")`) | right: `Terms of Service link` | 1361 |
| 2 | Test page: "Privacy Policy" link wrapped across two lines | web link in text | **wrong** (`android=new UiSelector().text("Privacy Policy")`): the node spans two lines, its centre is plain text | **wrong** (the page received nothing): `Privacy Policy link` | 565 |
| 3 | Test page: Continue button | web, labelled | right (`android=new UiSelector().text("Continue")`) | right: `blue Continue button` | 385 |
| 4 | Test page: heart icon in the toolbar (no label) | web icon-only | impossible: no text, description or id (a positional XPath does not count) | right: `heart icon in the top bar` | 406 |
| 5 | Test page: share icon in the toolbar (no label) | web icon-only | impossible: no text, description or id (a positional XPath does not count) | right: `share icon in the top bar` | 385 |
| 6 | Test page: trash icon in the toolbar (no label) | web icon-only | impossible: no text, description or id (a positional XPath does not count) | right: `trash can icon in the top bar` | 387 |
| 7 | Canvas page: purple fruit | canvas | impossible: drawn on a canvas | right: `purple fruit` | 415 |
| 8 | Canvas page: green fruit | canvas | impossible: drawn on a canvas | right: `green fruit` | 1489 |
| 9 | Canvas chart: tallest bar (Wed) | canvas chart | impossible: drawn on a canvas | right: `the tallest bar in the Visits per day chart` | 757 |
| 10 | Canvas game: pause icon | canvas game icon | impossible: drawn on a canvas | right: `pause button at the top right of the game` | 611 |
| 11 | Canvas game: gear icon | canvas game icon | impossible: drawn on a canvas | right: `gear icon at the top right of the game` | 448 |
| 12 | Canvas game: gold coin | canvas game | impossible: drawn on a canvas | right: `gold coin` | 446 |
| 13 | Canvas game: PLAY button | canvas game | impossible: drawn on a canvas | right: `PLAY button` | 436 |
| 14 | Settings: 壁纸与个性化 (Wallpaper) row | native, labelled | right (`android=new UiSelector().text("壁纸与个性化")`) | right: `壁纸与个性化` | 1557 |
| 15 | Settings: 锁屏 (Lock screen) row | native, labelled | right (`android=new UiSelector().text("锁屏")`) | right: `锁屏` | 851 |
| 16 | Settings: 通知与状态栏 (Notifications) row | native, labelled | right (`android=new UiSelector().text("通知与状态栏")`) | right: `通知与状态栏` | 723 |
| 17 | Settings: 桌面 (Home screen) row | native, labelled | right (`android=new UiSelector().text("桌面")`) | right: `桌面` | 681 |

**Speed and cost** (client-measured, 17 calls): the locate round trip from our machine in Asia to the API had a median of **565 ms** and a p90 of **1489 ms**; the model itself (`latency_ms`) took a median of 145 ms, p90 148 ms. The first call of the run took 1.4 s while the connection was set up. The whole `Manina Click` keyword had a median of 5.3 s, most of it the screenshot and window size travelling from the phone through Appium on another computer. 17 calls at $0.0003 cost **$0.0051**.

### Where it does not help (AppiumLibrary backend)

- **Labelled native screens.** The 4 Settings rows had a text locator that was right every time; Manina was right too, but slower and not free. Keep locators there.
- **A link that wraps onto two lines: both were wrong.** "Privacy Policy" starts at the end of one line and ends at the start of the next. `Click Element` taps the centre of the node, which is plain text between the lines; Manina's tap also missed the link. Keep such links on one line, or tap a part of the link that does not wrap.
- **Unlabelled web icons are not out of reach in this browser, only fragile.** The stock MIUI browser exposes them as clickable `View`s, so a positional XPath (`(//android.webkit.WebView//android.view.View[@clickable="true"])[2]`) does tap the right one until the toolbar changes. We count that as impossible, as in the Android 6 report.
- **Canvas targets (7) had no locator at all**, and Manina was right on all 7.


### Every case (AppiumLibrary backend)

#### 1. Test page: "Terms of Service" link inside a sentence

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/terms-link-before.jpg" width="240"> | <img src="eval-appium/terms-link-after.jpg" width="240"> |

#### 2. Test page: "Privacy Policy" link wrapped across two lines

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/privacy-link-before.jpg" width="240"> | <img src="eval-appium/privacy-link-after.jpg" width="240"> |

#### 3. Test page: Continue button

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/continue-button-before.jpg" width="240"> | <img src="eval-appium/continue-button-after.jpg" width="240"> |

#### 4. Test page: heart icon in the toolbar (no label)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/icon-heart-before.jpg" width="240"> | <img src="eval-appium/icon-heart-after.jpg" width="240"> |

#### 5. Test page: share icon in the toolbar (no label)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/icon-share-before.jpg" width="240"> | <img src="eval-appium/icon-share-after.jpg" width="240"> |

#### 6. Test page: trash icon in the toolbar (no label)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/icon-trash-before.jpg" width="240"> | <img src="eval-appium/icon-trash-after.jpg" width="240"> |

#### 7. Canvas page: purple fruit

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/canvas-purple-before.jpg" width="240"> | <img src="eval-appium/canvas-purple-after.jpg" width="240"> |

#### 8. Canvas page: green fruit

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/canvas-green-before.jpg" width="240"> | <img src="eval-appium/canvas-green-after.jpg" width="240"> |

#### 9. Canvas chart: tallest bar (Wed)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/canvas-bar-before.jpg" width="240"> | <img src="eval-appium/canvas-bar-after.jpg" width="240"> |

#### 10. Canvas game: pause icon

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/game-pause-before.jpg" width="240"> | <img src="eval-appium/game-pause-after.jpg" width="240"> |

#### 11. Canvas game: gear icon

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/game-settings-before.jpg" width="240"> | <img src="eval-appium/game-settings-after.jpg" width="240"> |

#### 12. Canvas game: gold coin

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/game-coin-before.jpg" width="240"> | <img src="eval-appium/game-coin-after.jpg" width="240"> |

#### 13. Canvas game: PLAY button

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/game-play-before.jpg" width="240"> | <img src="eval-appium/game-play-after.jpg" width="240"> |

#### 14. Settings: 壁纸与个性化 (Wallpaper) row

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/settings-wallpaper-before.jpg" width="240"> | <img src="eval-appium/settings-wallpaper-after.jpg" width="240"> |

#### 15. Settings: 锁屏 (Lock screen) row

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/settings-lock-screen-before.jpg" width="240"> | <img src="eval-appium/settings-lock-screen-after.jpg" width="240"> |

#### 16. Settings: 通知与状态栏 (Notifications) row

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/settings-notifications-before.jpg" width="240"> | <img src="eval-appium/settings-notifications-after.jpg" width="240"> |

#### 17. Settings: 桌面 (Home screen) row

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval-appium/settings-home-screen-before.jpg" width="240"> | <img src="eval-appium/settings-home-screen-after.jpg" width="240"> |


## uiautomator2 backend, real phone (Android 6)


Date 2026-12-15. Device: our Android test phone, Xiaomi Mi Note, Android 6.0.1 (MIUI 9.2, English), 1080 x 1920, portrait, over USB. Backend: `ManinaLibrary    backend=uiautomator2` (uiautomator2 3.11), live calls to the hosted Manina API. Script: [`examples/eval_u2.py`](../examples/eval_u2.py); raw results: [`eval/results-u2.json`](eval/results-u2.json). The Wi-Fi name in the Settings screenshots is blacked out.

### Method

For every target: open the screen, write the best selector we can from `d.dump_hierarchy()` and tap it, then check the next screen. Open the screen again, run `Manina Click    <description>` and check the next screen the same way. A positional XPath (`//View[3]`) does not count as a selector: it breaks on the next layout change.

Checks are on the next screen, not on tap coordinates: the page title, the calculator result, the 2048 board size, or, on our test page ([`examples/assets/test_page.html`](../examples/assets/test_page.html), opened in the stock browser), the colour of a status strip that each control paints differently.

**Selector** is Right (tapped the target), **Wrong** (tapped, but the next screen shows the wrong thing) or **Impossible** (no text, description or id identifies the target). **Manina** is Right or Wrong the same way.

### Results

17 targets. **Manina: right on 15, wrong on 2.** Selector: right on 11, **wrong on 1**, impossible on 4, not judged on 1.

| # | Target | Kind | Selector (from `dump_hierarchy`) | Selector | Manina | Call ms |
|---|---|---|---|---|---|---|
| 1 | Settings: Display row | native, labelled | `d(text='Display')` | right | right | 1396 |
| 2 | Settings: Sound & vibration row, partly visible at the bottom edge | native, labelled | `d(text='Sound & vibration')` | right | **wrong**: tapped Themes, the row above | 524 |
| 3 | Settings > Display: back arrow | native icon, labelled | `d(description='Back')` | right | right | 423 |
| 4 | Calculator: 7 key | native, labelled | `d(resourceId='…/btn_7_s')` | right | right | 376 |
| 5 | Calculator: backspace key (icon) | native icon, labelled | `d(description='delete')` | right | right | 372 |
| 6 | Calculator: gear icon | native icon, labelled | `d(description='Settings')` | right | right | 417 |
| 7 | 2048: menu icon | native icon, labelled | `d(description='Open navigation drawer')` | right | right | 431 |
| 8 | 2048: next board-size arrow (icon, id only) | native icon, id only | `d(resourceId='…/btn_next')` | right | right | 1553 |
| 9 | 2048: Start New Game button | native, labelled | `d(text='Start New Game')` | right | right | 420 |
| 10 | 2048: restart icon (icon, id only) | native icon, id only | `d(resourceId='…/restartButton')` | not judged: check was invalid (see below) | right | 890 |
| 11 | Test page: "User Agreement" link wrapped across two lines of a sentence | WebView, link in a sentence | `d(text='User Agreement')` | **wrong**: node spans two lines, its centre is plain text | right | 523 |
| 12 | Test page: "Privacy Policy" link in the same sentence | WebView, link in a sentence | `d(text='Privacy Policy')` | right | right | 380 |
| 13 | Test page: Sign in button | WebView, labelled | `d(text='Sign in')` | right | right | 416 |
| 14 | Test page: back arrow icon (SVG, no label) | WebView icon, no label | none | impossible | right | 415 |
| 15 | Test page: gear icon (SVG, no label) | WebView icon, no label | none | impossible | **wrong**: tapped the browser's reload button | 401 |
| 16 | Test page canvas: purple circle | canvas | none | impossible | right | 418 |
| 17 | Test page canvas: green circle | canvas | none | impossible | right | 376 |

**Speed and cost** (client-measured, 17 calls): the locate round trip from the laptop to the API had a median of **418 ms** and a p90 of **890 ms**. The first call of each process took 1.4 to 1.6 s while the connection was set up (cases 1 and 8). The whole `Manina Click` keyword, screenshot included, had a median of 2.4 s, mostly the old phone's screenshot. 17 calls at $0.0003 cost **$0.0051**.

### By kind of target

| Kind | Targets | Selector right | Manina right |
|---|---|---|---|
| Native, labelled (text, description or id) | 10 | 9 + 1 not judged | 9 |
| WebView, labelled | 3 | 2 | 3 |
| WebView icon without a label | 2 | 0 (impossible) | 1 |
| Canvas | 2 | 0 (impossible) | 2 |

Manina was right where selectors were not on 4 targets (#11, #14, #16, #17). It was wrong on 2: on #2 where the selector was right, and on #15 where no selector exists.

### Where it does not help

- **Well-labelled native screens.** On Settings, Calculator and the 2048 game every target had a text, description or id, and the selector was right on all 9 we could judge. Manina was right on 9 of 10 and **lost one**: the Sound & vibration row was only partly visible at the bottom edge, and Manina tapped Themes, the row above. Use selectors there: they are faster and free.
- **Ambiguous descriptions.** "gear icon at the top right of the page" (#15) went to the browser's own reload button at the top right of the screen. Name a landmark ("gear icon in the grey header bar").
- **Not tested:** Flutter apps (none on this phone) and a live chart site (the phone had no working internet route in this session). The [uiautomator2-manina report](https://github.com/Manina-AI/uiautomator2-manina/blob/main/docs/test-report.md) covers both on another phone.
- **AppiumLibrary backend: not measured on this phone.** The Appium UiAutomator2 driver 3.x supports Android 6 but MIUI refused to install its server APK over USB (`INSTALL_FAILED_USER_RESTRICTED`), and the current driver needs Android 8. It was measured on the Android 13 phone instead (section above).
- **#10, the 2048 restart icon:** our check looked for "restart" in the hierarchy, which the button's own id already contains, so it proved nothing. We judged the Manina tap from the screenshots (a new board after the tap) and left the selector tap not judged; the script now compares the board before and after.

**In short:** keep selectors on labelled native screens. ManinaLibrary helped on a link wrapped inside a sentence, an unlabelled WebView icon and canvas content, and failed on one partly visible row and one ambiguous description.

### Every case

### 1. Settings: Display row

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/settings-display-row-before.png" width="240"> | <img src="eval/settings-display-row-after.png" width="240"> |

### 2. Settings: Sound & vibration row, partly visible at the bottom edge

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/settings-sound-row-before.png" width="240"> | <img src="eval/settings-sound-row-after.png" width="240"> |

### 3. Settings > Display: back arrow

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/display-back-arrow-before.png" width="240"> | <img src="eval/display-back-arrow-after.png" width="240"> |

### 4. Calculator: 7 key

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/calculator-7-before.png" width="240"> | <img src="eval/calculator-7-after.png" width="240"> |

### 5. Calculator: backspace key (icon)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/calculator-delete-before.png" width="240"> | <img src="eval/calculator-delete-after.png" width="240"> |

### 6. Calculator: gear icon

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/calculator-settings-before.png" width="240"> | <img src="eval/calculator-settings-after.png" width="240"> |

### 7. 2048: menu icon

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/game-menu-icon-before.png" width="240"> | <img src="eval/game-menu-icon-after.png" width="240"> |

### 8. 2048: next board-size arrow (icon, id only)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/game-next-mode-arrow-before.png" width="240"> | <img src="eval/game-next-mode-arrow-after.png" width="240"> |

### 9. 2048: Start New Game button

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/game-start-button-before.png" width="240"> | <img src="eval/game-start-button-after.png" width="240"> |

### 10. 2048: restart icon (icon, id only)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/game-restart-icon-before.png" width="240"> | <img src="eval/game-restart-icon-after.png" width="240"> |

### 11. Test page: "User Agreement" link wrapped across two lines of a sentence

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/page-user-agreement-link-before.png" width="240"> | <img src="eval/page-user-agreement-link-after.png" width="240"> |

### 12. Test page: "Privacy Policy" link in the same sentence

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/page-privacy-policy-link-before.png" width="240"> | <img src="eval/page-privacy-policy-link-after.png" width="240"> |

### 13. Test page: Sign in button

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/page-sign-in-button-before.png" width="240"> | <img src="eval/page-sign-in-button-after.png" width="240"> |

### 14. Test page: back arrow icon (SVG, no label)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/page-back-icon-before.png" width="240"> | <img src="eval/page-back-icon-after.png" width="240"> |

### 15. Test page: gear icon (SVG, no label)

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/page-gear-icon-before.png" width="240"> | <img src="eval/page-gear-icon-after.png" width="240"> |

### 16. Test page canvas: purple circle

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/canvas-purple-dot-before.png" width="240"> | <img src="eval/canvas-purple-dot-after.png" width="240"> |

### 17. Test page canvas: green circle

| Before (red ring = Manina's tap) | After |
|---|---|
| <img src="eval/canvas-green-dot-before.png" width="240"> | <img src="eval/canvas-green-dot-after.png" width="240"> |

## Reproduce

```sh
pip install "robotframework-maninalibrary[uiautomator2]"
export MANINA_API_KEY=...   # manina.ai/account/api-keys
adb push examples/assets/test_page.html /sdcard/Download/mn_test_page.html
python examples/eval_u2.py <serial>
```

The script is written for this phone's apps (MIUI Settings and Calculator, the open-source 2048 game `org.secuso.privacyfriendly2048`); adapt the cases for yours.

AppiumLibrary backend (Android 8 or later, Appium with the UiAutomator2 driver running):

```sh
pip install robotframework-maninalibrary robotframework-appiumlibrary
export MANINA_API_KEY=...
python examples/eval_appium.py http://127.0.0.1:4723 <serial>
```

It serves `examples/pages` to the phone through `adb reverse`, opens them in the MIUI stock browser and uses Chinese Settings rows; adapt the cases for your phone.

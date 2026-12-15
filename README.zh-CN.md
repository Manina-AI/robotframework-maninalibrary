# robotframework-maninalibrary

[English](README.md) | 简体中文

**[浏览器在线试玩 Manina-4B → manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=robotframework-maninalibrary)**

在 [Robot Framework](https://robotframework.org) 里用一句话描述来找、点击和检查手机元素：

```robotframework
*** Settings ***
Library    AppiumLibrary
Library    ManinaLibrary

*** Test Cases ***
Log In
    Open Application    http://127.0.0.1:4723    platformName=Android    automationName=UiAutomator2
    Manina Click    蓝色的登录按钮
    Manina Element Should Be Visible    欢迎横幅    timeout=10
```

ManinaLibrary 在 [AppiumLibrary](https://github.com/serhatbolsu/robotframework-appiumlibrary) 之上加了视觉关键字：通过 AppiumLibrary 已打开的应用截一张图，让 [Manina](https://manina.ai/llm?ref=gh-robotframework) 手机操作模型找出元素位置，再点击。也可以改用 [uiautomator2](https://github.com/openatx/uiautomator2) 设备作为后端。

关键字文档：**[ManinaLibrary.html](https://manina-ai.github.io/robotframework-maninalibrary/ManinaLibrary.html)**（libdoc 生成，源文件在 [docs/](docs/ManinaLibrary.html)）。

## 5 行代码定位元素

在 [manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=robotframework-maninalibrary) 拿一个 API key，把截图和一句描述发给 `POST /v1/locate`：

```python
import base64, requests
img = base64.b64encode(open("screenshot.png", "rb").read()).decode()
r = requests.post("https://llm.manina.ai/v1/locate", json={"image": img, "text": "蓝色的登录按钮"},
                  headers={"Authorization": "Bearer hsk_live_..."}).json()
print(r["point"] if r["on_screen"] else "不在屏幕上")  # {'x': 1203, 'y': 330}
```

`point` 是你发送的截图像素里的点击位置；`on_screen` 为 `false` 时不要点。每次有结果的调用 $0.0003（每 1,000 次 $0.30），出错不收费，注册送 $0.10。完整说明：[Locate API](https://manina.ai/docs/api-locate)。

## 为什么

AppiumLibrary 的定位器（`id=`、`accessibility_id=`、`xpath=`）只能找到应用在无障碍树里暴露出来的东西。有些目标不在里面：

- **只有图标的按钮**：没有文字、content-desc、accessibility id 或 resource-id。
- **句子里的链接**（"我已阅读并同意《用户协议》和《隐私政策》"）：整句是一个文本控件，定位器只会点它的中间。
- **WebView 和小程序**：树被合并或者干脆没有。
- **Canvas、图表和游戏**：整块只是一个元素。

直接描述你看到的东西。定位器已经能用的地方继续用定位器：更快，也不花钱。

## 快速上手

1. 安装

   ```sh
   pip install robotframework-maninalibrary robotframework-appiumlibrary
   ```

   （用 uiautomator2 后端则 `pip install "robotframework-maninalibrary[uiautomator2]"`）

2. 在 [manina.ai/account/api-keys](https://manina.ai/account/api-keys) 拿 API key（新账号送 $0.10 额度）并设置

   ```sh
   export MANINA_API_KEY=...
   ```

3. 使用

   ```robotframework
   *** Settings ***
   Library    AppiumLibrary
   Library    ManinaLibrary

   *** Test Cases ***
   Allow Notifications
       Open Application    http://127.0.0.1:4723    platformName=Android    automationName=UiAutomator2
       Manina Click    权限弹窗里的允许按钮    timeout=5
       ${on}    ${x}    ${y} =    Manina Locate    购物车图标
       IF    ${on}    Tap With Positions    100    ${{ (${x}, ${y}) }}
       ${version} =    Manina Act    在关于手机里找到安卓版本号
   ```

   不用 Appium 时，通过 uiautomator2 控制安卓设备：

   ```robotframework
   Library    ManinaLibrary    backend=uiautomator2    serial=emulator-5554
   ```

## 关键字

| 关键字 | 返回 | 作用 |
| --- | --- | --- |
| `Manina Click    <描述>    timeout=0    min_present=` | `x`, `y` | 找到并点击中心。找不到则失败。 |
| `Manina Locate    <描述>    min_present=` | `on_screen`, `x`, `y` | 看一次。元素不在也不会失败。 |
| `Manina Element Should Be Visible    <描述>    timeout=0    min_present=    message=` | | 不在屏幕上则失败。 |
| `Manina Act    <目标>    max_steps=50    plan=` | 模型给出的答案 | 通过 `POST /v1/act` 一步一步完成目标。 |

`timeout` 会一直看直到元素出现（每看一次是一次调用）。`x` 和 `y` 是设备点击坐标，就是 AppiumLibrary 的 `Tap With Positions` 接受的坐标（iOS 是 point，安卓是像素）。截图上传前缩成 540 px 宽的 JPEG，结果再换算回来。

`Manina Act` 第一步让服务端起草一份编号计划（或使用你传的 `plan`，每行一步），之后每次调用执行一个操作（点击、输入、按键、滑动、拖动、返回、主屏、打开应用、等待），直到模型判断目标完成，并返回它的答案。超过 `max_steps` 步（默认 50，长流程可以调大）则失败。它会照模型的决定去做，所以只给它你愿意让测试人员在这台设备上做的目标，付款、发送和删除用明确的关键字来做。

API 出错时会带 HTTP 状态码和原因失败（401 key 无效，402 额度用完，503 繁忙；503 和网络错误会重试 3 次）。

## 真机实测

**AppiumLibrary 后端**，安卓 13 测试机，实际调用 API，2026-12-15（[报告](https://github.com/Manina-AI/robotframework-maninalibrary/blob/main/docs/test-report.zh-CN.md#appiumlibrary-后端真机安卓-13)）：

- **17 个目标：Manina 对 16 个，错 1 个。** AppiumLibrary 定位器对 6 个，错 1 个，做不到 10 个（3 个无标签网页图标、7 个 canvas 目标）。
- 两边错的是同一个折成两行的链接。有标签的设置行定位器每次都对：那里继续用定位器。
- 每次定位模型用时中位数 145 ms；从我们亚洲的电脑往返中位数 565 ms；17 次调用共 $0.0051。

**uiautomator2 后端**，安卓 6 测试机，实际调用 API，2026-12-15。完整报告和每张截图：**[docs/test-report.zh-CN.md](https://github.com/Manina-AI/robotframework-maninalibrary/blob/main/docs/test-report.zh-CN.md)**。

- **17 个目标：Manina 对 15 个，错 2 个。** 根据层级写的选择器对 11 个，**错 1 个**，做不到 4 个（1 个未判定）。
- Manina 在句中折行的链接、无标签的 WebView 图标和 canvas 内容上有帮助。在有标签的原生界面上选择器每个都对，Manina 没有带来好处（还错过一个只露出一部分的行）。那些地方继续用选择器。

## 怎么写描述

- 写你看到的：`蓝色的继续按钮`、`右上角的设置齿轮图标`。
- 两个控件同名时加一个参照物：`底部导航栏里的首页图标`。
- 任何语言都可以：`blue Login button`。

## 设置

库导入参数（`Library    ManinaLibrary    name=value`）：

| 参数 | 默认值 | 作用 |
| --- | --- | --- |
| `backend` | `appium` | `appium`（使用 AppiumLibrary 已打开的应用）或 `uiautomator2`。 |
| `serial` | 唯一的设备 | uiautomator2 设备序列号。 |
| `api_key` | `MANINA_API_KEY` | API key。建议用环境变量，不要写进用例。 |
| `min_present` | `0.5` | "在屏幕上"的阈值。点错代价高时调到 0.6 到 0.7。 |
| `llm` | `MANINA_LLM` 或 `https://llm.manina.ai` | API 地址。 |

## 常见问题

### AppiumLibrary 找不到的元素怎么点？

描述它：`Manina Click    右上角的关闭图标`。关键字通过你已打开的 Appium 会话截图，模型给出位置，关键字在那里点击。不需要新会话，也不需要额外的 Appium 插件。

### 支持 iOS 吗？

支持，配合 AppiumLibrary 和 XCUITest。截图是像素，点击是 point，库会根据窗口大小换算。

### 有多快？

模型 100~300 ms 给出结果，再加上截图和网络往返的时间。

### 多少钱，什么会离开设备？

每次有结果的调用 $0.0003（每 1,000 次 $0.30）；出错不收费；新账号送 $0.10 额度。每次调用上传一张截图，缩到 540 px 宽。可以先在浏览器里试模型：[Manina Playground](https://manina.ai/llm?ref=gh-robotframework)。

## 开发

```sh
pip install -e ".[test]"
pytest -q                                                    # 单元测试，API 为 mock
robot --outputdir .robot-out tests/robot/smoke.robot         # 对本地 mock API 跑冒烟用例
python -m robot.libdoc ManinaLibrary docs/ManinaLibrary.html # 关键字文档
```

## 链接

- 模型、Playground 和价格：[manina.ai/llm](https://manina.ai/llm?ref=gh-robotframework)
- API 文档：[Locate](https://manina.ai/docs/api-locate)、[Act](https://manina.ai/docs/api-act)
- 不用 Robot Framework 的 Python 版本：[uiautomator2-manina](https://github.com/Manina-AI/uiautomator2-manina)
- Appium 插件（`-manina` 定位策略）：[appium-manina-plugin](https://github.com/Manina-AI/appium-manina-plugin)

MIT License.

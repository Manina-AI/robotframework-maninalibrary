# 测试报告：真机上选择器 vs ManinaLibrary

[English](test-report.md) | 简体中文

日期 2026-12-15。设备：我们的安卓测试机，小米 Mi Note，Android 6.0.1（MIUI 9.2，英文），1080 x 1920，竖屏，USB 连接。后端：`ManinaLibrary    backend=uiautomator2`（uiautomator2 3.11），实际调用线上 Manina API。脚本：[`examples/eval_u2.py`](../examples/eval_u2.py)；原始结果：[`eval/results-u2.json`](eval/results-u2.json)。设置截图里的 Wi-Fi 名称已涂黑。

## 方法

每个目标：打开界面，根据 `d.dump_hierarchy()` 写出能写的最好的选择器并点击，检查下一屏；重新打开界面，运行 `Manina Click    <描述>`，用同样的方式检查下一屏。按位置写的 XPath（`//View[3]`）不算选择器：布局一变就失效。

判断看下一屏，不看点击坐标：页面标题、计算器结果、2048 的棋盘尺寸，或者在我们的测试页（[`examples/assets/test_page.html`](../examples/assets/test_page.html)，用系统浏览器打开）上，每个控件会把状态条涂成不同的颜色。

**选择器**分为对（点到目标）、**错**（点了，但下一屏是别的东西）、做不到（没有文字、描述或 id 能定位目标）。**Manina** 同样分对和错。

## 结果

17 个目标。**Manina 对 15 个、错 2 个。** 选择器对 11 个、**错 1 个**、做不到 4 个、未判定 1 个。

| # | 目标 | 类型 | 选择器（从 `dump_hierarchy` 写） | 选择器 | Manina | 调用 ms |
|---|---|---|---|---|---|---|
| 1 | Settings：Display 行 | 原生，有标签 | `d(text='Display')` | 对 | 对 | 1396 |
| 2 | Settings：Sound & vibration 行，只露出在屏幕底边 | 原生，有标签 | `d(text='Sound & vibration')` | 对 | **错**：点到了上一行 Themes | 524 |
| 3 | Settings > Display：返回箭头 | 原生图标，有标签 | `d(description='Back')` | 对 | 对 | 423 |
| 4 | 计算器：7 键 | 原生，有标签 | `d(resourceId='…/btn_7_s')` | 对 | 对 | 376 |
| 5 | 计算器：退格键（图标） | 原生图标，有标签 | `d(description='delete')` | 对 | 对 | 372 |
| 6 | 计算器：齿轮图标 | 原生图标，有标签 | `d(description='Settings')` | 对 | 对 | 417 |
| 7 | 2048：菜单图标 | 原生图标，有标签 | `d(description='Open navigation drawer')` | 对 | 对 | 431 |
| 8 | 2048：下一个棋盘尺寸箭头（图标，只有 id） | 原生图标，只有 id | `d(resourceId='…/btn_next')` | 对 | 对 | 1553 |
| 9 | 2048：Start New Game 按钮 | 原生，有标签 | `d(text='Start New Game')` | 对 | 对 | 420 |
| 10 | 2048：重新开始图标（图标，只有 id） | 原生图标，只有 id | `d(resourceId='…/restartButton')` | 未判定：校验无效（见下文） | 对 | 890 |
| 11 | 测试页：句子里折成两行的 "User Agreement" 链接 | WebView，句中链接 | `d(text='User Agreement')` | **错**：节点跨两行，中心落在普通文字上 | 对 | 523 |
| 12 | 测试页：同一句里的 "Privacy Policy" 链接 | WebView，句中链接 | `d(text='Privacy Policy')` | 对 | 对 | 380 |
| 13 | 测试页：Sign in 按钮 | WebView，有标签 | `d(text='Sign in')` | 对 | 对 | 416 |
| 14 | 测试页：返回箭头图标（SVG，无标签） | WebView 图标，无标签 | 无 | 做不到 | 对 | 415 |
| 15 | 测试页：齿轮图标（SVG，无标签） | WebView 图标，无标签 | 无 | 做不到 | **错**：点到了浏览器的刷新按钮 | 401 |
| 16 | 测试页 canvas：紫色圆 | canvas | 无 | 做不到 | 对 | 418 |
| 17 | 测试页 canvas：绿色圆 | canvas | 无 | 做不到 | 对 | 376 |

**速度和费用**（客户端测量，17 次调用）：从电脑到 API 的 locate 往返中位数 **418 ms**，p90 **890 ms**。每个进程的第一次调用要建立连接，用了 1.4 到 1.6 s（用例 1 和 8）。整个 `Manina Click` 关键字（含截图）中位数 2.4 s，主要是这台老手机截图慢。17 次调用，每次 $0.0003，共 **$0.0051**。

### 按目标类型

| 类型 | 目标数 | 选择器对 | Manina 对 |
|---|---|---|---|
| 原生，有标签（文字、描述或 id） | 10 | 9 + 1 未判定 | 9 |
| WebView，有标签 | 3 | 2 | 3 |
| WebView 无标签图标 | 2 | 0（做不到） | 1 |
| Canvas | 2 | 0（做不到） | 2 |

Manina 在 4 个选择器不行的目标上是对的（#11、#14、#16、#17）。它错了 2 个：#2 选择器是对的，#15 没有选择器可写。

## 没有帮助的地方

- **标签完整的原生界面。** 设置、计算器和 2048 游戏里每个目标都有文字、描述或 id，能判定的 9 个选择器全对。Manina 在 10 个里对了 9 个，**输了一个**：Sound & vibration 行只在屏幕底边露出一部分，Manina 点到了上一行 Themes。这些地方用选择器：更快，也不花钱。
- **描述有歧义。** "gear icon at the top right of the page"（#15）点到了屏幕右上角浏览器自己的刷新按钮。加一个参照物（"灰色标题栏里的齿轮图标"）。
- **没测：** Flutter 应用（这台手机上没有）和线上图表网站（本次手机没有可用的外网线路）。[uiautomator2-manina 的报告](https://github.com/Manina-AI/uiautomator2-manina/blob/main/docs/test-report.zh-CN.md)在另一台手机上测了这两类。
- **AppiumLibrary 后端：这台手机上没测成。** Appium UiAutomator2 driver 3.x 支持 Android 6，但 MIUI 拒绝通过 USB 安装它的 server APK（`INSTALL_FAILED_USER_RESTRICTED`），而当前版本的 driver 需要 Android 8。AppiumLibrary 这条路径只有单元测试和冒烟用例覆盖。
- **#10，2048 重新开始图标：** 我们的检查是在层级里找 "restart"，而按钮自己的 id 就含这个词，所以什么也证明不了。Manina 那次按截图判定（点击后出现新棋盘），选择器那次标为未判定；脚本现在改为比较点击前后的棋盘。

**总之：** 有标签的原生界面继续用选择器。ManinaLibrary 在句中折行的链接、无标签的 WebView 图标和 canvas 内容上有帮助，在一个只露出一部分的行和一个有歧义的描述上失败了。

## 每个用例

### 1. Settings：Display 行

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/settings-display-row-before.png" width="240"> | <img src="eval/settings-display-row-after.png" width="240"> |

### 2. Settings：Sound & vibration 行，只露出在屏幕底边

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/settings-sound-row-before.png" width="240"> | <img src="eval/settings-sound-row-after.png" width="240"> |

### 3. Settings > Display：返回箭头

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/display-back-arrow-before.png" width="240"> | <img src="eval/display-back-arrow-after.png" width="240"> |

### 4. 计算器：7 键

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/calculator-7-before.png" width="240"> | <img src="eval/calculator-7-after.png" width="240"> |

### 5. 计算器：退格键（图标）

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/calculator-delete-before.png" width="240"> | <img src="eval/calculator-delete-after.png" width="240"> |

### 6. 计算器：齿轮图标

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/calculator-settings-before.png" width="240"> | <img src="eval/calculator-settings-after.png" width="240"> |

### 7. 2048：菜单图标

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/game-menu-icon-before.png" width="240"> | <img src="eval/game-menu-icon-after.png" width="240"> |

### 8. 2048：下一个棋盘尺寸箭头（图标，只有 id）

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/game-next-mode-arrow-before.png" width="240"> | <img src="eval/game-next-mode-arrow-after.png" width="240"> |

### 9. 2048：Start New Game 按钮

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/game-start-button-before.png" width="240"> | <img src="eval/game-start-button-after.png" width="240"> |

### 10. 2048：重新开始图标（图标，只有 id）

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/game-restart-icon-before.png" width="240"> | <img src="eval/game-restart-icon-after.png" width="240"> |

### 11. 测试页：句子里折成两行的 "User Agreement" 链接

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/page-user-agreement-link-before.png" width="240"> | <img src="eval/page-user-agreement-link-after.png" width="240"> |

### 12. 测试页：同一句里的 "Privacy Policy" 链接

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/page-privacy-policy-link-before.png" width="240"> | <img src="eval/page-privacy-policy-link-after.png" width="240"> |

### 13. 测试页：Sign in 按钮

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/page-sign-in-button-before.png" width="240"> | <img src="eval/page-sign-in-button-after.png" width="240"> |

### 14. 测试页：返回箭头图标（SVG，无标签）

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/page-back-icon-before.png" width="240"> | <img src="eval/page-back-icon-after.png" width="240"> |

### 15. 测试页：齿轮图标（SVG，无标签）

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/page-gear-icon-before.png" width="240"> | <img src="eval/page-gear-icon-after.png" width="240"> |

### 16. 测试页 canvas：紫色圆

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/canvas-purple-dot-before.png" width="240"> | <img src="eval/canvas-purple-dot-after.png" width="240"> |

### 17. 测试页 canvas：绿色圆

| 点击前（红圈 = Manina 的点击位置） | 点击后 |
|---|---|
| <img src="eval/canvas-green-dot-before.png" width="240"> | <img src="eval/canvas-green-dot-after.png" width="240"> |

## 复现

```sh
pip install "robotframework-maninalibrary[uiautomator2]"
export MANINA_API_KEY=...   # manina.ai/account/api-keys
adb push examples/assets/test_page.html /sdcard/Download/mn_test_page.html
python examples/eval_u2.py <serial>
```

脚本按这台手机上的应用写（MIUI 设置和计算器、开源 2048 游戏 `org.secuso.privacyfriendly2048`），换手机需要改用例。

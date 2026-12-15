# v1.0.3（简体中文版）

[English →](docs/release-v1.0.3-en.md) | [繁體中文版 →](docs/release-v1.0.3-zh-TW.md)

> 下载附件请到 [v1.0.3 Release 页](https://github.com/Pig4484/minimax-checkin/releases/tag/v1.0.3)（附件只挂在主 release）。

## 更新内容

- **簽到改付費專屬偵測**：MiniMax 已將每日簽到改為付費方案專屬，免費帳號不再出現簽到按鈕、也不再呼叫簽到狀態介面。v1.0.3 起會自動偵測帳號方案（會員資訊＋「升級方案」入口）：免費帳號直接標記「付費專屬」結束，不再反覆開瀏覽器重試；頁面載入失敗或連線逾時則標記為「載入失敗」，兩者原因分明。若帳號已升級付費方案，簽到照常進行。
- **付費專屬一次性提醒**：首次啟動顯示一則說明彈窗，按「知道了」後記錄，下次啟動不再彈出。
- 選擇器包升級至 v2（新增方案偵測相關選擇器）。

## 下载

| 版本 | 文件 | 说明 |
|---|---|---|
| 安装包（完整版） | `MiniMaxCheckin-Setup-1.0.3-full.exe`（约 209MB） | 标准 Windows 安装程序；内置 Chromium，开箱即用 |
| 安装包（精简版） | `MiniMaxCheckin-Setup-1.0.3-lite.exe`（约 61MB） | 不含 Chromium，需系统 Chrome／Edge（设置页可切换，缺失可一键下载） |
| 免安装版（完整版） | `MiniMaxCheckin-Portable-1.0.3-full.zip`（约 281MB） | 解压即用；默认隔离（内置 `portable.flag`）；删除文件夹即移除 |
| 免安装版（精简版） | `MiniMaxCheckin-Portable-1.0.3-lite.zip`（约 85MB） | 同上，不含 Chromium |

两个版本均为无控制台 GUI、内置 Chromium 核心、三语界面（繁中／简中／英文，首次启动跟随系统语言）。

## 系统需求

- Windows 10／11（x64），可连接 `agent.minimax.io`
- 浏览器核心三选一：内置 Chromium／系统 Chrome／Edge／程序内下载

## 已知限制

- 需在 Windows 上执行；每个账号首次登录需手动完成（不处理验证码）
- 免费方案已不再提供每日签到，付费方案规则以 MiniMax 为准
- 自动化行为受官方风控政策约束，请自行评估使用风险

## 致谢

- 界面风格与技术栈参考 [Ghost Downloader 3](https://github.com/XiaoYouChR/Ghost-Downloader-3)（GPL-3.0）
- Fluent 组件库 [PySide6-Fluent-Widgets](https://qfluentwidgets.com)（GPL-3.0）
- 开发记录：[docs/dev-notes.md](docs/dev-notes.md)

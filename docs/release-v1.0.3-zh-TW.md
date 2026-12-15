# v1.0.3（繁體中文版）

[English →](docs/release-v1.0.3-en.md) | [简体中文版 →](docs/release-v1.0.3.md)

> 下載附件請到 [v1.0.3 Release 頁](https://github.com/Pig4484/minimax-checkin/releases/tag/v1.0.3)（附件只掛在主 release）。

## 更新內容

- **簽到改付費專屬偵測**：MiniMax 已將每日簽到改為付費方案專屬，免費帳號不再出現簽到按鈕、也不再呼叫簽到狀態介面。v1.0.3 起會自動偵測帳號方案（會員資訊＋「升級方案」入口）：免費帳號直接標記「付費專屬」結束，不再反覆開瀏覽器重試；頁面載入失敗或連線逾時則標記為「載入失敗」，兩者原因分明。若帳號已升級付費方案，簽到照常進行。
- **付費專屬一次性提醒**：首次啟動顯示一則說明彈窗，按「知道了」後記錄，下次啟動不再彈出。
- 選擇器包升級至 v2（新增方案偵測相關選擇器）。

## 下載

| 版本 | 檔案 | 說明 |
|---|---|---|
| 安裝包（完整版） | `MiniMaxCheckin-Setup-1.0.3-full.exe`（約 209MB） | 標準安裝程式；內建 Chromium，開箱即用 |
| 安裝包（精簡版） | `MiniMaxCheckin-Setup-1.0.3-lite.exe`（約 61MB） | 不含 Chromium，需系統 Chrome／Edge（設定頁可切換，缺失可一鍵下載） |
| 免安裝版（完整版） | `MiniMaxCheckin-Portable-1.0.3-full.zip`（約 281MB） | 解壓即用；預設隔離（內附 `portable.flag`）；刪除資料夾即移除 |
| 免安裝版（精簡版） | `MiniMaxCheckin-Portable-1.0.3-lite.zip`（約 85MB） | 同上，不含 Chromium |

兩個版本均為無主控台 GUI、內建 Chromium 核心、三語介面（繁中／簡中／英文，首次啟動跟隨系統語言）。

## 系統需求

- Windows 10／11（x64），可連線 `agent.minimax.io`
- 瀏覽器核心三選一：內建 Chromium／系統 Chrome／Edge／程式內下載

## 已知限制

- 需在 Windows 上執行；每個帳號首次登入需手動完成（不處理驗證碼）
- 免費方案已不再提供每日簽到，付費方案規則以 MiniMax 為準
- 自動化行為受官方風控政策約束，請自行評估使用風險

## 致謝

- 介面風格與技術棧參考 [Ghost Downloader 3](https://github.com/XiaoYouChR/Ghost-Downloader-3)（GPL-3.0）
- Fluent 元件庫 [PySide6-Fluent-Widgets](https://qfluentwidgets.com)（GPL-3.0）
- 開發記錄：[docs/dev-notes.md](docs/dev-notes.md)

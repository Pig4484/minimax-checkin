# v1.0.3

## What's Changed

- Daily check-in is now a paid-plan feature: free accounts no longer show a check-in button. The app now detects your plan (membership info + the "Upgrade plan" entry) and marks free accounts as "Paid only" immediately — no more repeated browser retries. Page load failures are reported separately as load failures. Paid-plan accounts keep checking in as before.
- One-time notice: a dialog explains the change on first launch; after you confirm, it never shows again.
- Selector pack upgraded to v2 (plan-detection selectors).

[简体中文版 →](docs/release-v1.0.3.md) | [繁體中文版 →](docs/release-v1.0.3-zh-TW.md)

> Download attachments on the [v1.0.3 Release page](https://github.com/Pig4484/minimax-checkin/releases/tag/v1.0.3) (assets are only attached to the main release).

## Downloads

| Edition | File | Notes |
|---|---|---|
| Installer (full) | `MiniMaxCheckin-Setup-1.0.3-full.exe` (~209MB) | Bundled Chromium, works out of the box |
| Installer (lite) | `MiniMaxCheckin-Setup-1.0.3-lite.exe` (~61MB) | No Chromium; needs system Chrome/Edge (switch in Settings, one-click download if missing) |
| Portable (full) | `MiniMaxCheckin-Portable-1.0.3-full.zip` (~281MB) | Extract & run; isolated by default (`portable.flag` included) |
| Portable (lite) | `MiniMaxCheckin-Portable-1.0.3-lite.zip` (~85MB) | Same as above, no Chromium |

Both builds are console-free GUI, bundled Chromium, trilingual UI (zh-TW / zh-CN / en, follows system language on first run).

## System requirements

- Windows 10 / 11 (x64) with access to `agent.minimax.io`
- Browser engine (any one): bundled Chromium / system Chrome / Edge / in-app download

## Known limitations

- Windows only; first login per account must be completed manually (no captcha handling)
- Free plans no longer offer daily check-in; paid-plan rules are decided by MiniMax
- Automation is subject to official risk-control policies; use at your own discretion

## Credits

- UI style & stack inspired by [Ghost Downloader 3](https://github.com/XiaoYouChR/Ghost-Downloader-3) (GPL-3.0)
- Fluent widgets: [PySide6-Fluent-Widgets](https://qfluentwidgets.com) (GPL-3.0)
- Dev notes: [docs/dev-notes.md](docs/dev-notes.md)

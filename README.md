# 影片配圖擷取器（Video Screenshot Extractor）

![Latest Release](https://img.shields.io/github/v/release/nanachi1212/video-screenshot-extractor?label=version&color=blue)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-brightgreen)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

一款專為 Windows 設計的桌面 GUI 工具，可下載具有合法存取權限的公開影片（包含抖音、TikTok、Facebook Reels、Instagram Reels、Threads 與 X / Twitter 公開影片貼文），並依照畫面場景變化自動擷取代表性截圖。

除了場景截圖之外，也可選擇輸出：

- PNG 圖片
- 圖片 ZIP
- MP4 影片
- MP3 音訊

從 **v2.7.0** 開始，正式版已整合 FFmpeg、ffprobe、yt-dlp 與 Deno。

**一般使用者不需要安裝 Python、不需要自行安裝上述工具，也不需要設定 Windows PATH。**

---

## 🔏 Code signing policy

Windows release signing policy: **[CODE_SIGNING_POLICY.md](CODE_SIGNING_POLICY.md)**

> Free code signing provided by SignPath.io, certificate by SignPath Foundation

This project is individually maintained by [nanachi1212](https://github.com/nanachi1212), who currently serves as committer/reviewer and signing approver. The project is applying to the SignPath Foundation open-source program; releases published before approval may remain unsigned.

- **Official downloads:** [DOWNLOAD.md](DOWNLOAD.md)
- **Privacy policy:** [PRIVACY.md](PRIVACY.md)
- **License:** [MIT License](LICENSE)


---

## ✨ 核心特色

### 📦 開箱即用

正式 Windows 版本已整合主要執行元件：

- FFmpeg
- ffprobe
- yt-dlp
- Threads extractor plugin
- Deno
- Python Runtime

一般使用者只需下載安裝版或 Portable 版即可使用。

不需要：

- 自行安裝 Python
- 自行安裝 FFmpeg
- 自行安裝 yt-dlp
- 自行安裝 Deno
- 手動修改 Windows PATH
- 使用 PowerShell 或 CMD 啟動程式

---

### 分享文字與短影音平台

可直接貼上單一網址，或貼上包含單一網址的分享文字；程式會抽取 HTTP(S) 網址、辨識平台，再沿用既有的標題解析、MP4 下載與場景截圖流程。新增辨識範圍包括：

若要一次建立多個工作，按「＋ 新增工作欄位」，每列貼上一個網址或一段分享文字。工作會依列序逐一執行；任一列包含多個網址時會明確提示，避免把不同連結誤當成同一工作。多工作模式使用自動影片標題，取消時會停止目前工作並清空尚未執行的佇列。

```text
https://v.douyin.com/...
https://www.douyin.com/video/...
https://www.tiktok.com/@user/video/...
https://www.facebook.com/reel/...
https://www.instagram.com/reel/...
```

應用程式本身沒有廣告，也不設定下載次數配額。平台仍可能要求登入或 cookies、限制請求頻率、限制地區，或變更頁面結構；列入支援範圍不代表每支影片都能免登入下載。程式不會自動讀取瀏覽器 cookies，不會繞過私人、付費、DRM 或其他存取限制，也不會把連結交給不明解析網站或下載遠端腳本。一次貼上多個網址時會要求改為單一網址。

---

### Threads 公開影片下載

可直接貼上公開 Threads 影片貼文網址，例如：

```text
https://www.threads.com/@username/post/POST_ID
https://www.threads.net/@username/post/POST_ID
https://www.threads.com/share/SHARE_CODE/
```

正式版會自動載入隨附的 Threads extractor，不需要另外安裝 plugin。此功能僅處理公開可檢視的影片貼文，不提供登入繞過、私人內容或 DRM 存取。Threads 網站結構若變更，可能需要更新 extractor。

---

### Facebook 公開影片下載

可直接貼上常見公開 Facebook 影片網址，例如：

```text
https://www.facebook.com/reel/VIDEO_ID/
https://www.facebook.com/watch/?v=VIDEO_ID
https://www.facebook.com/PAGE/videos/VIDEO_ID/
```

使用 yt-dlp 內建 Facebook extractor，不需要額外 plugin。v2.8.0 已實機驗證公開 Reel 可完成標題解析、MP4 下載與 FFmpeg 場景截圖。需要登入、私人、已刪除或 Facebook 目前無法解析的影片不在本版保證範圍內。

---

### X / Twitter 公開影片下載

可直接貼上公開 X / Twitter 影片貼文網址，例如：

```text
https://x.com/username/status/STATUS_ID
https://twitter.com/username/status/STATUS_ID
```

使用 yt-dlp 內建 Twitter extractor，不需要額外 plugin。此功能以免登入可觀看的公開影片貼文為範圍；受保護帳號、需要登入或不可見的貼文不保證可下載。

---

### 🖼️ 自動場景截圖

利用 FFmpeg 的場景變化偵測，自動從影片中擷取具有代表性的畫面。

使用者可以自行調整場景偵測敏感度。

一般而言：

- 數值較低 → 擷取較多圖片
- 數值較高 → 只保留變化較明顯的畫面

---

### 🎬 多種輸出格式

支援：

- 高畫質 PNG 截圖
- 自動建立圖片 ZIP
- MP4 影片
- MP3 音訊

圖片會依序編號，例如：

```text
frame_0001.png
frame_0002.png
frame_0003.png
...
```

不再限制兩位數編號。

---

### 📁 每個任務獨立整理

每支影片都會建立自己的輸出資料夾。

例如：

```text
影片名稱 [video_id]
```

如果再次處理同一支影片，不會覆蓋舊資料，而是自動建立：

```text
影片名稱 [video_id]
影片名稱 [video_id] (2)
影片名稱 [video_id] (3)
```

因此：

- 不會覆蓋舊成果
- 不會刪除之前的圖片
- 不會把不同任務的圖片混在一起

---

### 🧹 自動清理暫存檔

每次任務都會使用獨立工作目錄。

正常完成後會自動清理暫存資料，例如：

```text
source.mp4
*.part
```

避免暫存檔殘留到正式輸出資料夾。

---

### 📊 進度與任務控制

提供：

- 多階段進度顯示
- 處理狀態提示
- 下載進度
- 截圖處理進度
- 完成摘要
- 取消任務
- 一鍵開啟輸出資料夾

取消任務時，程式會嘗試終止相關背景處理程序，避免殘留 ffmpeg、yt-dlp 等背景進程。

---

### 🪟 無黑色命令列視窗

正式 GUI 版本在背景執行：

- FFmpeg
- ffprobe
- yt-dlp
- Deno

時，不會持續彈出 CMD / Console 黑色視窗。

---

# 📥 下載

請前往：

**[GitHub Releases](https://github.com/nanachi1212/video-screenshot-extractor/releases/latest)**

---

## Windows 安裝版

一般使用者建議下載名稱包含：

```text
VideoScreenshotExtractor-Setup
```

的 `.exe` 安裝程式。

例如目前版本：

```text
VideoScreenshotExtractor-Setup-v2.8.3.exe
```

安裝後可從：

- Windows 開始功能表
- 桌面捷徑（安裝時可選）

直接啟動。

---

## Portable 免安裝版

如果不想安裝程式，可下載名稱包含：

```text
VideoScreenshotExtractor-Portable
```

的 ZIP。

例如：

```text
VideoScreenshotExtractor-Portable-v2.8.3.zip
```

解壓縮後即可使用。

適合：

- 不想安裝程式
- 放在外接硬碟
- 放在隨身碟
- 臨時使用

---

## 不要下載哪一個？

GitHub Release 頁面會自動出現：

```text
Source code (zip)
Source code (tar.gz)
```

這兩個是 GitHub 自動產生的**原始碼壓縮檔**。

一般 Windows 使用者不需要下載它們。

請選擇：

```text
VideoScreenshotExtractor-Setup-...
```

或：

```text
VideoScreenshotExtractor-Portable-...
```

---

# 🚀 使用方式

## 1. 啟動程式

安裝版：

從 Windows 開始功能表開啟：

```text
影片配圖擷取器
```

Portable 版：

直接執行：

```text
VideoScreenshotExtractor.exe
```

---

## 2. 貼上影片網址

將具有合法存取權限的公開影片網址貼入程式。

---

## 3. 選擇輸出內容

依照需要選擇：

- 場景截圖
- 圖片 ZIP
- MP4
- MP3

---

## 4. 設定輸出資料夾

可自行選擇成果儲存位置。

程式會記住最近使用的輸出資料夾。

---

## 5. 開始處理

按下：

```text
開始處理
```

程式會依序進行：

```text
解析影片
↓
下載來源
↓
擷取場景
↓
建立 PNG
↓
建立 ZIP
↓
輸出 MP4 / MP3
↓
清理暫存資料
```

---

# 📂 輸出範例

假設影片名稱為：

```text
Example Video
```

輸出資料夾可能為：

```text
Example Video [abc123]\
│
├─ frame_0001.png
├─ frame_0002.png
├─ frame_0003.png
├─ Example Video [abc123].zip
├─ Example Video [abc123].mp4
└─ Example Video [abc123].mp3
```

實際產生哪些檔案，取決於你在 GUI 中勾選的輸出項目。

---

# 🆕 v2.8.3 修正

- 修正影片資訊含中文時，MP3 轉檔失敗只顯示「None」，現在會顯示完整原因
- 影片標題保留簡體字、日文漢字與表情符號等 Big5 沒有的字元

**[v2.8.2 → v2.8.3](https://github.com/nanachi1212/video-screenshot-extractor/compare/v2.8.2...v2.8.3)**

---

# 🆕 v2.8.2 修正

- YouTube 偶發拒絕下載連結（HTTP 403）時，自動重新取得連結再試，最多共 5 次
- 下載失敗時顯示 yt-dlp 的實際錯誤原因，不再只顯示「返回碼：1」

**[v2.8.1 → v2.8.2](https://github.com/nanachi1212/video-screenshot-extractor/compare/v2.8.1...v2.8.2)**

---

# 🆕 v2.8.1 修正

- 修正 Threads 文字貼文內嵌 Instagram Reel 時顯示「沒有可下載的影片」，現在可正常下載該影片並擷取截圖

**[v2.8.0 → v2.8.1](https://github.com/nanachi1212/video-screenshot-extractor/compare/v2.8.0...v2.8.1)**

---

# 🆕 v2.8.0 主要更新

v2.8.0 將影片下載能力從原有來源擴充到 **Threads、Facebook 與 X / Twitter 公開影片**，並完成 Windows 實機下載與場景截圖驗證。

主要改善包括：

- 新增 Threads 公開影片貼文下載，正式版內建 Threads yt-dlp extractor plugin
- 新增 Facebook 公開 Reel、Watch 與影片頁面支援
- 新增 X / Twitter 公開影片貼文支援
- Threads、Facebook、X / Twitter 可從網址擷取穩定的貼文／影片 ID，輸出目錄更容易辨識
- 同一影片重跑仍使用 `(2)`、`(3)` 等新資料夾，不覆蓋舊成果
- 改善 Threads、Facebook、X / Twitter 的登入限制、不可見、無影片、403、429 等錯誤訊息
- yt-dlp 失敗時保留更完整的 extractor 錯誤資訊供 GUI 顯示與除錯
- 修正 Threads plugin 搜尋與正式打包目錄
- Pull Request 現在會自動執行 Windows 測試與完整建置驗證
- 核心單元測試提升至 **45 項**

實機驗證包含：

- Threads：公開影片 MP4 下載與 FFmpeg 場景截圖成功
- Facebook：公開 Reel MP4 下載與 FFmpeg 場景截圖成功
- X / Twitter：公開影片 MP4 下載與 FFmpeg 場景截圖成功

本版仍以**免登入可觀看的公開影片**為主要範圍，不提供 DRM、私人內容或帳號權限繞過。

完整版本差異：

**[v2.7.0 → v2.8.0](https://github.com/nanachi1212/video-screenshot-extractor/compare/v2.7.0...v2.8.0)**

---

# 🆕 v2.7.0 主要更新

v2.7.0 是一次以「一般使用者可以直接安裝使用」為主要目標的產品化更新。

主要改善包括：

- 內建 FFmpeg / ffprobe
- 內建 yt-dlp
- 內建 Deno
- 不再要求一般使用者設定 PATH
- 新增正式 Windows Installer
- 新增 Portable 免安裝版
- 改善背景程序執行方式
- 不再彈出黑色 Console 視窗
- 新增取消任務
- 新增一鍵開啟輸出資料夾
- 每個任務使用獨立工作目錄
- 同一影片重新處理時不覆蓋舊成果
- 修正 `source.mp4` 與 `.part` 暫存檔殘留
- 改善錯誤訊息
- 改善進度顯示
- 加入 SHA-256 完整性驗證
- 建立 GitHub Actions 自動建置與 Release 流程
- Windows PowerShell 建置腳本加入 ASCII-only 相容性檢查
- 單元測試提升至 **35 項**

完整更新內容：

**[v2.7.0 Release](https://github.com/nanachi1212/video-screenshot-extractor/releases/tag/v2.7.0)**

版本差異：

**[v2.6.0 → v2.7.0](https://github.com/nanachi1212/video-screenshot-extractor/compare/v2.6.0...v2.7.0)**

---

# 🧩 內建執行元件

目前 v2.8.3 使用：

| 元件 | 版本 | 用途 |
|---|---:|---|
| FFmpeg / ffprobe | 9.0.1 Essentials | 影片解析、轉檔、場景擷取 |
| yt-dlp | 2026.08.19 | 公開影片下載 |
| Deno | 2.9.7 | yt-dlp JavaScript Runtime |
| Python | PyInstaller 打包 Runtime | GUI 與程式邏輯 |

這些元件會隨正式版一起提供。

一般使用者不需要另外安裝。

---

# 🔐 SHA-256 檔案驗證

每個正式 Release 都會提供：

```text
SHA256SUMS.txt
```

可用來確認下載檔案是否完整。

在 Windows PowerShell 中執行：

```powershell
Get-FileHash ".\VideoScreenshotExtractor-Setup-v2.8.3.exe" -Algorithm SHA256
```

將結果與：

```text
SHA256SUMS.txt
```

中的對應值比較。

如果兩者完全相同，代表該檔案與 Release 建置時產生的檔案一致。

---

# ⚠️ Windows / Chrome 安全性提示

目前程式尚未加入商業程式碼簽章。

因此第一次下載或執行時，可能遇到：

- Chrome 顯示下載警告
- Microsoft Defender SmartScreen 顯示未知發行者
- Windows 顯示應用程式安全提示

這不代表程式一定含有惡意內容，而是因為新的、尚未簽章的 EXE 尚未累積 Windows SmartScreen 信譽。

如需確認完整性，可使用同一個 Release 中的：

```text
SHA256SUMS.txt
```

進行驗證。

請務必只從本專案官方 GitHub Release 下載：

**https://github.com/nanachi1212/video-screenshot-extractor/releases**

---

# 🧪 測試

目前核心測試：

```text
45 / 45 PASS
```

可執行：

```powershell
python -m unittest test_gui_core.py
```

測試內容包含：

- 任務名稱清理
- 自動影片標題
- 影片 ID 解析
- 工具搜尋
- bundled tools 優先順序
- yt-dlp 命令建立
- Deno 整合
- 工作目錄建立與清理
- frame 計數
- ZIP 建立
- 舊任務圖片隔離
- 安全輸出資料夾
- ffmpeg 進度解析
- 背景子程序隱藏
- 工具 manifest 驗證
- PowerShell 建置腳本相容性

---

# 🛠️ 從原始碼執行

這一節只提供給開發者。

一般使用者請直接下載 Release。

## 需求

建議：

```text
Windows 10 / Windows 11
Python 3.12
```

建立虛擬環境：

```powershell
python -m venv .venv
```

啟用：

```powershell
.\.venv\Scripts\Activate.ps1
```

更新 pip：

```powershell
python -m pip install --upgrade pip
```

安裝 PyInstaller：

```powershell
pip install pyinstaller
```

---

## 下載固定版本執行工具

執行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\fetch-tools.ps1
```

腳本會下載：

- FFmpeg
- ffprobe
- yt-dlp
- Deno

並依照：

```text
scripts/tools_manifest.json
```

中的 SHA-256 進行驗證。

驗證失敗時，檔案不會被採用。

---

# 🏗️ 建置 Windows 版本

建立 PyInstaller onedir 版本：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
```

若要同時建立正式 Installer：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 -BuildInstaller
```

建立 Installer 需要：

```text
Inno Setup 6
```

---

# 🤖 GitHub Actions

專案已包含自動 Release Workflow。

每次正式版本 tag，例如：

```text
v2.8.3
```

推送到 GitHub 後，GitHub Actions 會自動執行：

```text
Checkout
↓
Python 環境
↓
單元測試
↓
PowerShell ASCII / Syntax 驗證
↓
下載固定版本工具
↓
SHA-256 驗證
↓
PyInstaller Build
↓
Inno Setup Installer
↓
Portable ZIP
↓
SHA256SUMS
↓
GitHub Release
```

正式 Release 僅會在：

```text
v*
```

tag 上建立。

手動執行 workflow 只會產生測試 Artifact，不會自動建立正式 Release。

---

# 📄 第三方元件與授權

本工具隨附或整合以下第三方開源元件：

### FFmpeg / ffprobe

- Version：9.0.1 Essentials Build
- Binary Build：Gyan.dev
- License：GPL-3.0

目前隨附的 Gyan.dev Essentials Build 使用 GPL 功能，因此實際隨附 binary 依 GPL-3.0 條款提供。

---

### yt-dlp

- Version：2026.08.19
- License：The Unlicense

---

### Deno

- Version：2.9.7
- License：MIT License

---

### Python / Tcl / Tk

- Python：PSF License
- Tcl / Tk：各自對應的開源授權條款

---

完整授權資訊、來源與相關說明請參閱：

**[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)**

---

# ⚖️ 使用聲明

本工具僅供使用者處理其：

- 有合法存取權限
- 可合法下載或處理
- 符合來源網站使用條款

的內容。

本程式本身不提供、也不以繞過下列機制為目的：

- DRM 數位版權管理
- 付費牆
- 會員權限限制
- 帳號登入驗證
- 私有內容存取控制

使用者應自行確認下載、保存或轉換內容是否符合所在地法律、著作權規定及來源網站的服務條款。

---

# 🐛 問題回報

如果遇到問題，請至：

**[GitHub Issues](https://github.com/nanachi1212/video-screenshot-extractor/issues)**

建議附上：

- Windows 版本
- 程式版本
- 錯誤訊息
- 問題發生步驟

請勿在 Issue 中公開：

- 密碼
- Cookie
- Token
- API Key
- 私人帳號資訊

---

# 📜 License

本專案本身採用：

**[MIT License](LICENSE)**

第三方執行元件仍分別遵循各自的授權條款。

詳細資訊請參閱：

**[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)**

---

## Video Screenshot Extractor

Windows GUI tool for downloading accessible public videos, extracting scene-change screenshots, and optionally exporting PNG, ZIP, MP4 and MP3 outputs.

**Latest Release：**

https://github.com/nanachi1212/video-screenshot-extractor/releases/latest

# IndexTTS-2.5 本地與手機使用說明書

本說明書對應你的 GitHub 倉庫：`https://github.com/happyfarmer-dot/index-tts`

---

## 1. 事前準備

- **作業系統**：Windows 10/11、macOS 或 Linux
- **必要工具**：[Git](https://git-scm.com/downloads)（`uv` 與 Python 3.11 會由一鍵腳本自動安裝）
- **硬碟空間**：建議預留 **15 GB 以上**（依賴套件 + IndexTTS-2.5 模型權重約 4–6 GB）
- **硬體建議**：
  - **NVIDIA 顯卡（推薦）**：8 GB+ VRAM（CUDA 12.8+），生成速度最快
  - **純 CPU / macOS**：可正常運行，但合成時間會比顯卡慢許多

---

## 2. 下載專案與一鍵啟動

### 下載程式碼（首次）
打開終端機（Windows 可用 PowerShell 或 CMD），執行：

```bash
git clone https://github.com/happyfarmer-dot/index-tts.git
cd index-tts
```

> 日後若要更新到最新版，在專案資料夾內執行 `git pull` 即可。

### 一鍵啟動

- **Windows**：直接雙擊資料夾內的 `start.bat`
- **macOS / Linux**：在終端機執行
  ```bash
  ./start.sh
  ```

腳本會自動完成：
1. 檢查並安裝 `uv`
2. 建立 `.venv` 虛擬環境並安裝依賴（`uv sync --extra webui`）
3. 啟動 `webui.py`（首次啟動會自動下載 IndexTTS-2.5 模型與範例音檔，請耐心等待）

---

## 3. 在電腦與手機瀏覽器開啟

啟動完成後，終端機會顯示以下幾種網址：

| 使用情境 | 網址來源 | 說明 |
| :--- | :--- | :--- |
| **本機電腦** | `http://127.0.0.1:7860` | 直接在啟動程式的電腦開啟 |
| **手機（任何網路，推薦）** | `https://xxxxxxxx.gradio.live` | 預設自動產生，4G/5G 與 Wi-Fi 皆可開啟，且支援 HTTPS 錄音與上傳 |
| **手機（同一個 Wi-Fi）** | `http://<電腦內網IP>:7860` | 腳本啟動時會印出 `Same Wi-Fi Mobile` 網址 |

> **小提示**：
> - Windows 首次啟動若跳出「Windows 防火牆」提示，請點選 **允許存取**，同 Wi-Fi 手機才能連入。
> - 若不想開啟公網 `gradio.live` 連結，啟動時加上 `--no-share`：
>   - Windows：`start.bat --no-share`
>   - macOS / Linux：`./start.sh --no-share`

---

## 4. WebUI 主要功能說明

1. **語音克隆（Voice Cloning）**
   - 上傳一段 **3～15 秒** 清晰的人聲參考音檔（或直接點選範例音檔）。
   - 選擇目標語言：**中文 (ZH)**、**英文 (EN)**、**日文 (JA)**、**西班牙文 (ES)**、**阿拉伯文 (AR)**（支援跨語言克隆）。
   - 輸入文字並點擊生成即可。

2. **情緒控制（Emotion Control）**
   - **同參考音檔**：跟隨說話者原音檔的情緒。
   - **情緒參考音檔**：另外上傳一段帶情緒的音檔，並用 `emo_alpha`（0.0～1.0）控制強度。
   - **情緒向量**：手動調整 8 種情緒強度（開心、生氣、悲傷、恐懼、厭惡、憂鬱、驚訝、平靜）。
   - **文字描述情緒**：啟動時加上 `--qwen_emo`（需要較多記憶體/顯存）即可由文字自動判斷情緒。

3. **語速控制（`duration_factor`）**
   - 範圍 `0.5` ～ `2.0`（預設 `1.0`）：數值 **大於 1.0 變慢**，**小於 1.0 變快**。

4. **發音與多音字控制**
   - 中文拼音：`他在银<行|XING2>里<行|HANG2>走了半天。`
   - 英文 CMU 音標：`He had a <minute|M IH1 . N AH0 T> to examine the <minute|M AY0 . N UW1 T> details.`
   - 日文假名：`彼は料理が<上手|じょうず>だが、囲碁では<上手|うわて>に負けた。`

---

## 5. 常用進階啟動參數

可直接加在 `start.bat` 或 `./start.sh` 後面：

```bash
# 使用半精度降低顯存佔用並加速（限支援的 GPU）
./start.sh --fp16

# 指定其他連接埠（預設 7860）
./start.sh --port 8080

# 關閉公網分享連結，僅限本機與同 Wi-Fi 使用
./start.sh --no-share

# 啟用文字自動判斷情緒模型（QwenEmotion）
./start.sh --qwen_emo

# 切換成舊版 IndexTTS-2
./start.sh --version 2 --model_dir ./checkpoints_2
```

---

## 6. 常見問題排解

- **模型下載很慢或中斷**
  啟動前先設定 HuggingFace 鏡像站：
  - Windows PowerShell：
    ```powershell
    $env:HF_ENDPOINT="https://hf-mirror.com"
    .\start.bat
    ```
  - macOS / Linux：
    ```bash
    export HF_ENDPOINT="https://hf-mirror.com"
    ./start.sh
    ```
- **想手動重新安裝或更新依賴**
  刪除資料夾內的 `.venv` 後重新執行 `start.bat` / `./start.sh`，或手動執行 `uv sync --extra webui`。
- **不想開電腦，只想手機直接試用**
  可直接使用官方託管的線上示範頁面：https://huggingface.co/spaces/IndexTeam/IndexTTS-2.5-Demo

import argparse
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
sys.path.append(os.path.join(current_dir, "indextts"))

parser = argparse.ArgumentParser(
    description="IndexTTS-2.5 簡易易懂版網頁介面",
    formatter_class=argparse.ArgumentDefaultsHelpFormatter,
)
parser.add_argument("--port", type=int, default=7860, help="網頁連接埠")
parser.add_argument("--host", type=str, default="0.0.0.0", help="監聽位址")
parser.add_argument("--model_dir", type=str, default="./checkpoints", help="模型權重資料夾")
parser.add_argument("--fp16", action="store_true", default=False, help="啟用半精度加速（支援的 GPU 適用）")
parser.add_argument("--share", action="store_true", default=False, help="產生公網 HTTPS 分享連結（方便手機連線）")
parser.add_argument("--verbose", action="store_true", default=False, help="顯示詳細推理日誌")
cmd_args = parser.parse_args()

# 自動檢查並下載 IndexTTS-2.5 必要模型檔案
REQUIRED_FILES = [
    "gpt.pth",
    "s2mel.pth",
    "codec.pth",
    "multilingual_zh_ja_yue_char_del.tiktoken",
    "wav2vec2bert_stats.pt",
]
missing = [f for f in REQUIRED_FILES if not os.path.exists(os.path.join(cmd_args.model_dir, f))]
if missing:
    print(f">> 偵測到缺少模型檔案（{', '.join(missing)}），正在自動下載 IndexTeam/IndexTTS-2.5...")
    from indextts.utils.model_download import snapshot_download
    snapshot_download("IndexTeam/IndexTTS-2.5", local_dir=cmd_args.model_dir)

from indextts.utils.model_download import ensure_config_available
ensure_config_available(cmd_args.model_dir, version="2.5")

from indextts.utils.examples_downloader import ensure_examples_available
ensure_examples_available()

import gradio as gr
import torch
from indextts.infer_v2_5 import IndexTTS2

# 偵測硬體與初始化模型
use_bf16 = False
if torch.cuda.is_available():
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
    want_half = cmd_args.fp16 or vram_gb < 10.0
    if want_half and torch.cuda.is_bf16_supported():
        use_bf16 = True
    device_info = f"GPU 模式（{torch.cuda.get_device_name(0)}，{vram_gb:.1f} GB）"
else:
    device_info = "CPU 模式（合成時間會較長，請耐心等候）"

print(f">> 正在載入 IndexTTS-2.5 模型... {device_info}")
tts = IndexTTS2(
    model_dir=cmd_args.model_dir,
    cfg_path=os.path.join(cmd_args.model_dir, "config.yaml"),
    use_bf16=use_bf16,
    use_qwen_emo=False,
)
print(">> 模型載入完成！")

os.makedirs("outputs/easy", exist_ok=True)

# 內建範例聲音清單
BUILTIN_VOICES = {
    "範例女聲 1（自然清晰）": "examples/voice_01.wav",
    "範例男聲 1（沉穩旁白）": "examples/voice_02.wav",
    "範例女聲 2（溫柔親切）": "examples/voice_03.wav",
    "範例男聲 2（活力年輕）": "examples/voice_07.wav",
    "範例女聲 3（甜美活潑）": "examples/voice_09.wav",
}
AVAILABLE_VOICES = {k: v for k, v in BUILTIN_VOICES.items() if os.path.exists(v)}

# 語言對照表
LANGUAGE_MAP = {
    "中文（繁體 / 簡體）": "ZH",
    "英文 (English)": "EN",
    "日文 (日本語)": "JA",
    "西班牙文 (Español)": "ES",
    "阿拉伯文 (العربية)": "AR",
}

# 簡易情緒預設（對應 8 維情緒向量：[開心, 生氣, 悲傷, 恐懼, 厭惡, 憂鬱, 驚訝, 平靜]）
MOOD_VECTORS = {
    "自然（跟隨參考聲音）": None,
    "開心愉悅": [0.7, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "溫和平靜": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.7],
    "悲傷難過": [0.0, 0.0, 0.7, 0.0, 0.0, 0.0, 0.0, 0.0],
    "生氣嚴肅": [0.0, 0.7, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "驚訝興奮": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.7, 0.0],
}

SAMPLE_TEXTS = {
    "中文（繁體 / 簡體）": "大家好！這是用 AI 聲音克隆生成的語音，只要幾秒鐘的參考音檔，就能說出流暢自然的話。",
    "英文 (English)": "Hello everyone! This voice was cloned from just a few seconds of reference audio.",
    "日文 (日本語)": "こんにちは！短い音声サンプルから、自然な日本語の音声を生成しています。",
    "西班牙文 (Español)": "¡Hola a todos! Esta voz fue clonada a partir de solo unos segundos de audio.",
    "阿拉伯文 (العربية)": "مرحباً بالجميع! تم استنساخ هذا الصوت من بضع ثوانٍ فقط من التسجيل الصوتي.",
}


def load_builtin_voice(voice_label):
    if voice_label in AVAILABLE_VOICES:
        return AVAILABLE_VOICES[voice_label]
    return None


def fill_sample_text(lang_label):
    return SAMPLE_TEXTS.get(lang_label, SAMPLE_TEXTS["中文（繁體 / 簡體）"])


def generate_speech(
    prompt_audio,
    text,
    lang_label,
    mood_label,
    mood_strength,
    speed_slider,
    emo_audio_override,
    progress=gr.Progress(),
):
    if not prompt_audio:
        raise gr.Error("請先在「步驟 1」選擇範例聲音，或上傳／錄製一段 3～15 秒的人聲！")
    if not text or not text.strip():
        raise gr.Error("請在「步驟 2」輸入想要唸出的文字！")

    tts.gr_progress = progress
    lang_code = LANGUAGE_MAP.get(lang_label, "ZH")

    # 語速滑桿：介面顯示 1.0 = 正常、1.2 = 較快、0.8 = 較慢
    # IndexTTS 的 duration_factor 剛好相反（大於 1 變慢、小於 1 變快），在此自動換算讓使用者更直覺
    duration_factor = round(max(0.5, min(2.0, 1.0 / float(speed_slider))), 2)

    output_path = os.path.join("outputs", "easy", f"tts_{int(time.time())}.wav")

    kwargs = dict(
        spk_audio_prompt=prompt_audio,
        text=text.strip(),
        output_path=output_path,
        lang=lang_code,
        duration_factor=duration_factor,
        verbose=cmd_args.verbose,
    )

    if emo_audio_override:
        kwargs["emo_audio_prompt"] = emo_audio_override
        kwargs["emo_alpha"] = float(mood_strength)
    else:
        base_vec = MOOD_VECTORS.get(mood_label)
        if base_vec is not None:
            kwargs["emo_vector"] = base_vec
            kwargs["emo_alpha"] = float(mood_strength)

    start_t = time.perf_counter()
    result_path = tts.infer(**kwargs)
    elapsed = time.perf_counter() - start_t

    status_msg = f"生成完成！耗時 {elapsed:.1f} 秒（語言：{lang_code}，語速：{speed_slider:.1f}x）"
    return result_path, status_msg


CUSTOM_CSS = """
.app-container { max-width: 820px !important; margin: 0 auto !important; }
.hero-box {
    text-align: center;
    padding: 18px 16px;
    border-radius: 14px;
    background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
    color: white;
    margin-bottom: 14px;
}
.hero-box h1 { color: white !important; margin: 0 0 6px 0 !important; font-size: 1.7rem !important; }
.hero-box p { color: rgba(255,255,255,0.92) !important; margin: 0 !important; font-size: 0.95rem !important; }
.step-card {
    border: 1px solid var(--border-color-primary);
    border-radius: 12px;
    padding: 14px !important;
    margin-bottom: 12px !important;
}
.generate-btn {
    font-size: 1.1rem !important;
    padding: 12px !important;
    border-radius: 10px !important;
}
"""

with gr.Blocks(
    title="IndexTTS-2.5 簡易語音克隆",
    theme=gr.themes.Soft(primary_blue="blue" if hasattr(gr.themes, "Soft") else None)
    if False
    else gr.themes.Soft(),
    css=CUSTOM_CSS,
) as demo:
    with gr.Column(elem_classes=["app-container"]):
        gr.HTML(
            f"""
            <div class="hero-box">
                <h1>AI 語音克隆與配音工具（IndexTTS-2.5）</h1>
                <p>只要 3 步驟：選聲音 → 打字 → 一鍵生成自然語音 ｜ 執行環境：{device_info}</p>
            </div>
            """
        )

        # 步驟 1：選擇聲音
        with gr.Group(elem_classes=["step-card"]):
            gr.Markdown("### 步驟 1：選擇或錄製「想要模仿的聲音」")
            if AVAILABLE_VOICES:
                builtin_dropdown = gr.Dropdown(
                    choices=list(AVAILABLE_VOICES.keys()),
                    value=list(AVAILABLE_VOICES.keys())[0],
                    label="快速套用內建範例聲音（也可直接在下方上傳或錄音）",
                )
            else:
                builtin_dropdown = None

            prompt_audio = gr.Audio(
                label="參考人聲音檔（建議 3～15 秒清晰人聲，支援上傳檔案或直接按麥克風錄音）",
                type="filepath",
                sources=["upload", "microphone"],
                value=next(iter(AVAILABLE_VOICES.values()), None),
            )

        # 步驟 2：輸入文字
        with gr.Group(elem_classes=["step-card"]):
            gr.Markdown("### 步驟 2：輸入要讓 AI 唸出的文字")
            with gr.Row():
                lang_dropdown = gr.Dropdown(
                    choices=list(LANGUAGE_MAP.keys()),
                    value="中文（繁體 / 簡體）",
                    label="選擇語言",
                    scale=3,
                )
                sample_btn = gr.Button("填入範例文字", scale=1)

            text_input = gr.Textbox(
                label="文字內容",
                placeholder="在這裡輸入任何想讓 AI 唸出的句子...",
                lines=4,
                value=SAMPLE_TEXTS["中文（繁體 / 簡體）"],
            )

        # 步驟 3：語氣與語速
        with gr.Group(elem_classes=["step-card"]):
            gr.Markdown("### 步驟 3：調整語氣與語速（可略過，直接用預設值）")
            with gr.Row():
                mood_dropdown = gr.Dropdown(
                    choices=list(MOOD_VECTORS.keys()),
                    value="自然（跟隨參考聲音）",
                    label="說話語氣",
                )
                speed_slider = gr.Slider(
                    minimum=0.6,
                    maximum=1.6,
                    value=1.0,
                    step=0.1,
                    label="說話速度（1.0 為正常，越大越快、越小越慢）",
                )

            with gr.Accordion("更多情緒選項（選用）", open=False):
                mood_strength = gr.Slider(
                    minimum=0.1,
                    maximum=1.0,
                    value=0.8,
                    step=0.1,
                    label="情緒強度（數值越高，情緒越明顯）",
                )
                emo_audio_override = gr.Audio(
                    label="進階：上傳另一段「情緒參考音檔」（若上傳此欄，將優先採用此音檔的語氣）",
                    type="filepath",
                    sources=["upload", "microphone"],
                    value=None,
                )

        # 生成按鈕與結果
        generate_btn = gr.Button(
            "開始生成語音",
            variant="primary",
            size="lg",
            elem_classes=["generate-btn"],
        )

        status_output = gr.Textbox(
            label="狀態",
            value="準備就緒，點擊上方按鈕即可開始生成。",
            interactive=False,
        )
        audio_output = gr.Audio(
            label="生成結果（可直接播放或點擊右上角下載）",
            type="filepath",
        )

        with gr.Accordion("發音修正小技巧（遇多音字時可用）", open=False):
            gr.Markdown(
                """
                如果 AI 唸錯多音字，可以直接在文字中用 `<文字|讀音>` 強制指定發音：
                - **中文拼音**：`他在銀<行|XING2>裡<行|HANG2>走了半天。`
                - **英文音標**：`He had a <minute|M IH1 . N AH0 T> to check the <minute|M AY0 . N UW1 T> details.`
                - **日文假名**：`彼は料理が<上手|じょうず>だ。`
                """
            )

        # 事件綁定
        if builtin_dropdown is not None:
            builtin_dropdown.change(
                fn=load_builtin_voice,
                inputs=[builtin_dropdown],
                outputs=[prompt_audio],
            )

        sample_btn.click(
            fn=fill_sample_text,
            inputs=[lang_dropdown],
            outputs=[text_input],
        )

        generate_btn.click(
            fn=generate_speech,
            inputs=[
                prompt_audio,
                text_input,
                lang_dropdown,
                mood_dropdown,
                mood_strength,
                speed_slider,
                emo_audio_override,
            ],
            outputs=[audio_output, status_output],
        )


if __name__ == "__main__":
    demo.queue(10)
    demo.launch(
        server_name=cmd_args.host,
        server_port=cmd_args.port,
        share=cmd_args.share,
    )

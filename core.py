# -*- coding: utf-8 -*-
"""
核心邏輯：YouTube 音訊下載與 Whisper 轉錄
"""

import os

import openai
import yt_dlp
from dotenv import load_dotenv
from pydub import AudioSegment

# 載入環境變數
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# 預設值
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
DEFAULT_OUTDIR = os.path.expanduser("~/Downloads")


def download_audio(url: str, outtmpl_base: str) -> str:
    """
    下載 YouTube audio，回傳最終的 .mp3 檔案路徑。
    outtmpl_base: 不帶副檔名的檔名 base，例如 '/Users/.../Downloads/audio'
    """
    ydl_opts = {
        "format": "bestaudio/best",
        # 先下載成 outtmpl_base + .原始ext，之後 postprocessor 轉成 .mp3
        "outtmpl": outtmpl_base + ".%(ext)s",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    # Postprocessor 會產生 outtmpl_base + '.mp3'
    return outtmpl_base + ".mp3"


def ensure_size_limit(path: str, max_bytes: int) -> str:
    """
    確保音訊檔案不超過指定大小，必要時截短。
    回傳最終檔案路徑（可能是原檔或截短後的檔案）。
    """
    size = os.path.getsize(path)
    if size <= max_bytes:
        return path

    audio = AudioSegment.from_file(path)
    trim_duration_ms = int(len(audio) * max_bytes / size)
    trimmed = path.replace(".mp3", "_trimmed.mp3")
    audio[:trim_duration_ms].export(trimmed, format="mp3", bitrate="192k")
    return trimmed


def transcribe_audio(path: str) -> str:
    """
    使用 OpenAI Whisper API 轉錄音訊檔案。
    回傳轉錄文字。
    """
    with open(path, "rb") as f:
        transcription = openai.audio.transcriptions.create(
            model="whisper-1", file=f, response_format="text"
        )
    return transcription


def process_youtube_to_text(
    url: str, outdir: str = DEFAULT_OUTDIR, max_size: int = MAX_FILE_SIZE
) -> tuple[str, str]:
    """
    完整流程：下載 YouTube 音訊 → 檢查大小 → 轉錄
    回傳 (transcription_text, audio_file_path)
    """
    os.makedirs(outdir, exist_ok=True)

    # 1. 下載音訊
    raw_base = os.path.join(outdir, "audio")
    mp3_path = download_audio(url, raw_base)

    # 2. 確保大小限制
    audio_path = ensure_size_limit(mp3_path, max_size)

    # 3. 轉錄
    transcription = transcribe_audio(audio_path)

    return transcription, audio_path

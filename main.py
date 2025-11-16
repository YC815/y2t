#!/Users/yushunchen/.z/pr/y2t/.venv/bin/python
# -*- coding: utf-8 -*-

import argparse
import os
import sys

import openai
import pyperclip
import yt_dlp
from dotenv import load_dotenv
from pydub import AudioSegment

# 載入環境變數
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# 預設最大檔案大小與下載資料夾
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
    size = os.path.getsize(path)
    if size <= max_bytes:
        return path

    audio = AudioSegment.from_file(path)
    trim_duration_ms = int(len(audio) * max_bytes / size)
    trimmed = path.replace(".mp3", "_trimmed.mp3")
    audio[:trim_duration_ms].export(trimmed, format="mp3", bitrate="192k")
    return trimmed


def transcribe_audio(path: str) -> str:
    with open(path, "rb") as f:
        transcription = openai.audio.transcriptions.create(
            model="whisper-1", file=f, response_format="text"
        )
    return transcription


def main():
    parser = argparse.ArgumentParser(
        description="下載 YouTube 音訊並呼叫 Whisper 轉錄為文字"
    )
    parser.add_argument("url", nargs="?", help="YouTube 影片連結")
    parser.add_argument(
        "-o",
        "--outdir",
        default=DEFAULT_OUTDIR,
        help=f"輸出資料夾，預設為 {DEFAULT_OUTDIR}",
    )
    parser.add_argument(
        "-m",
        "--max-size",
        type=int,
        default=MAX_FILE_SIZE,
        help="最大音訊檔案大小（位元組），超過會自動截短",
    )

    args = parser.parse_args()

    # 如果沒給 url，就印錯誤並退出
    if not args.url:
        print("錯誤：請提供 YouTube 影片連結，例如：")
        print("    yt-transcribe https://youtu.be/VFYqtU7nzFo")
        sys.exit(1)

    # 建立輸出資料夾
    os.makedirs(args.outdir, exist_ok=True)

    # 1. 下載並回傳 .mp3 路徑
    raw_base = os.path.join(args.outdir, "audio")  # 不帶副檔名
    mp3_path = download_audio(args.url, raw_base)

    # 2. 如有必要截短
    audio_path = ensure_size_limit(mp3_path, args.max_size)

    # 3. 轉錄
    transcription = transcribe_audio(audio_path)

    # 4. 輸出結果
    print("=== 逐字稿 ===")
    print(transcription)
    txt_path = os.path.join(args.outdir, "transcription.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(transcription)
    print(f"轉錄檔已儲存至：{txt_path}")
    cp = str(input("\nDo you need copy? [y/N]"))

    if cp.lower() == "y":
        pyperclip.copy(transcription)
        print("Done!")


if __name__ == "__main__":
    main()

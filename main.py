#!/Users/yushunchen/.z/pr/y2t/.venv/bin/python
# -*- coding: utf-8 -*-

import argparse
import os
import sys

import pyperclip

from core import DEFAULT_OUTDIR, MAX_FILE_SIZE, process_youtube_to_text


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

    # 執行完整流程
    print("開始處理...")
    transcription, audio_path = process_youtube_to_text(
        args.url, args.outdir, args.max_size
    )

    # 輸出結果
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

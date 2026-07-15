# -*- coding: utf-8 -*-
"""
FastAPI Web Server for YouTube to Transcription
"""

import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from core import DEFAULT_OUTDIR, MAX_FILE_SIZE, process_youtube_to_text

app = FastAPI(title="YouTube to Transcription")

# CORS middleware（允許前端呼叫 API）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TranscribeRequest(BaseModel):
    url: str
    outdir: Optional[str] = None
    max_size: Optional[int] = None


class TranscribeResponse(BaseModel):
    status: str
    transcription: str
    audio_path: str
    txt_path: str


@app.get("/")
async def root():
    """提供 Web UI 首頁"""
    return FileResponse("static/index.html")


@app.post("/api/transcribe", response_model=TranscribeResponse)
async def transcribe(req: TranscribeRequest):
    """
    YouTube 轉錄 API

    - **url**: YouTube 影片連結
    - **outdir**: 輸出目錄（可選，預設為 ~/Downloads）
    - **max_size**: 最大檔案大小（位元組，可選，預設為 25MB）
    """
    try:
        # 使用預設值
        outdir = req.outdir or DEFAULT_OUTDIR
        max_size = req.max_size or MAX_FILE_SIZE

        # 展開使用者目錄路徑
        outdir = os.path.expanduser(outdir)

        # 執行轉錄
        transcription, audio_path = process_youtube_to_text(
            req.url, outdir, max_size
        )

        # 儲存文字檔
        txt_path = os.path.join(outdir, "transcription.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(transcription)

        return TranscribeResponse(
            status="success",
            transcription=transcription,
            audio_path=audio_path,
            txt_path=txt_path,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"處理失敗: {str(e)}")


@app.get("/health")
async def health():
    """健康檢查"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)

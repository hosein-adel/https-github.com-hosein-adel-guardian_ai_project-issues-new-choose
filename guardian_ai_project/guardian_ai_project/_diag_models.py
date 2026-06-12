import os
import sys
import io
import wave
import struct
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI

KEY = os.getenv("OPENAI_API_KEY")
BASE = os.getenv("OPENAI_BASE_URL")
client = OpenAI(api_key=KEY, base_url=BASE, timeout=25.0, max_retries=0)
print(f"base_url={BASE}\n", flush=True)

def short(e):
    s = str(e).replace("\n", " ")
    return (s[:280] + " ...") if len(s) > 280 else s

def try_chat(model, attempts=3):
    for i in range(1, attempts + 1):
        t0 = time.time()
        try:
            r = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "بگو سلام"}],
                max_tokens=20,
            )
            dt = time.time() - t0
            print(f"[CHAT  OK ] {model} (try {i}, {dt:.1f}s) -> {r.choices[0].message.content!r}")
            return True
        except Exception as e:  # noqa: PERF203
            dt = time.time() - t0
            print(f"[CHAT FAIL] {model} (try {i}, {dt:.1f}s) {type(e).__name__}: {short(e)}")
    return False

def try_tts(model, voice="shimmer", attempts=2):
    for i in range(1, attempts + 1):
        t0 = time.time()
        try:
            r = client.audio.speech.create(model=model, voice=voice, input="سلام دنیا")
            n = len(r.content)
            dt = time.time() - t0
            print(f"[TTS   OK ] {model}/{voice} (try {i}, {dt:.1f}s) -> {n} bytes")
            return True
        except Exception as e:  # noqa: PERF203
            dt = time.time() - t0
            print(f"[TTS  FAIL] {model}/{voice} (try {i}, {dt:.1f}s) {type(e).__name__}: {short(e)}")
    return False

def try_stt(model, attempts=2):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(16000)
        wf.writeframes(struct.pack("<" + "h"*8000, *([1000, -1000]*4000)))
    for i in range(1, attempts + 1):
        buf.seek(0); buf.name = "a.wav"
        t0 = time.time()
        try:
            r = client.audio.transcriptions.create(model=model, file=buf, language="fa")
            dt = time.time() - t0
            print(f"[STT   OK ] {model} (try {i}, {dt:.1f}s) -> {r.text!r}")
            return True
        except Exception as e:  # noqa: PERF203
            dt = time.time() - t0
            print(f"[STT  FAIL] {model} (try {i}, {dt:.1f}s) {type(e).__name__}: {short(e)}")
    return False

print("== CHAT ==", flush=True)
try_chat("deepseek-v4-flash", attempts=2)
try_chat("gpt-4o-mini", attempts=1)           # control
print("\n== TTS ==", flush=True)
try_tts("gemini-2.5-flash-preview-tts", "shimmer", attempts=1)
try_tts("gpt-4o-mini-tts", "shimmer", attempts=1)   # control
try_tts("tts-1", "shimmer", attempts=1)             # control
print("\n== STT ==", flush=True)
try_stt("whisper-1", attempts=1)
print("\n== DONE ==", flush=True)

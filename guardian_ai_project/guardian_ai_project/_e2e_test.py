import io
import json
import wave
import struct
import requests

BASE = "http://127.0.0.1:5000"
s = requests.Session()
results = []

def rec(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} :: {detail}")

# 1) Auth required before login
r = s.get(f"{BASE}/api/data", allow_redirects=False)
rec("auth_guard_blocks_anon", r.status_code in (302, 401), f"status={r.status_code}")

# 2) Login
r = s.post(f"{BASE}/login", data={"username": "admin", "password": "admin1234"},
           allow_redirects=False)
logged = r.status_code in (302, 303) and "/login" not in r.headers.get("Location", "")
rec("login_admin", logged, f"status={r.status_code} loc={r.headers.get('Location')}")

# 3) /api/data — simulator online + sensor fields
r = s.get(f"{BASE}/api/data")
d = r.json()
rec("api_data_online", d.get("ok") and d.get("online") and d.get("esp32_connected"),
    f"online={d.get('online')} temp={d.get('temperature')} mq9={d.get('mq9')} alarm={d.get('alarm_status')}")

# 4) /api/config — thresholds read live from simulator
r = s.get(f"{BASE}/api/config")
c = r.json()
cfg = c.get("config", {})
rec("api_config_from_hw", c.get("ok") and cfg.get("gas_threshold") is not None and c.get("esp32_online"),
    f"gas_thr={cfg.get('gas_threshold')} temp_thr={cfg.get('temp_threshold')} online={c.get('esp32_online')}")

# 5) /api/config POST — write threshold to simulator, then read back
r = s.post(f"{BASE}/api/config", json={"gas_threshold": 1500})
pj = r.json()
r2 = s.get(f"{BASE}/api/config")
gt = r2.json().get("config", {}).get("gas_threshold")
rec("api_config_post_to_hw", pj.get("ok") and gt == 1500, f"post_ok={pj.get('ok')} readback_gas_thr={gt}")
# restore
s.post(f"{BASE}/api/config", json={"gas_threshold": 2000})

# 6) /api/chat — DeepSeek chat + Gemini TTS audio
r = s.post(f"{BASE}/api/chat", json={"text": "سلام، وضعیت سیستم چطور است؟"})
cj = r.json()
chat_ok = cj.get("ok") and bool(cj.get("reply"))
rec("api_chat_deepseek", chat_ok, f"ok={cj.get('ok')} reply={str(cj.get('reply'))[:80]!r}")
audio = cj.get("audio")
rec("api_chat_tts_gemini", bool(audio), f"audio_len={len(audio) if audio else 0} (None => TTS failed/403)")

# 7) /api/voice/transcribe — Whisper STT (tiny silent wav)
buf = io.BytesIO()
with wave.open(buf, "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(16000)
    wf.writeframes(struct.pack("<" + "h"*16000, *([0]*16000)))  # 1s silence
buf.seek(0)
r = s.post(f"{BASE}/api/voice/transcribe", files={"audio": ("audio.wav", buf, "audio/wav")})
try:
    vj = r.json()
except Exception:
    vj = {"raw": r.text[:200]}
rec("api_voice_transcribe", r.status_code == 200 and vj.get("ok"),
    f"status={r.status_code} heard={vj.get('heard')!r} err={vj.get('error')}")

# 8) /api/stream — one SSE frame
r = s.get(f"{BASE}/api/stream", stream=True, timeout=5)
frame = None
for line in r.iter_lines():
    if line and line.startswith(b"data: "):
        frame = json.loads(line[6:].decode("utf-8"))
        break
r.close()
rec("api_stream_sse", bool(frame and frame.get("ok")),
    f"online={frame.get('online') if frame else None} temp={frame.get('temperature') if frame else None}")

# 9) mute / unmute
m = s.post(f"{BASE}/api/alarm/mute").json()
u = s.post(f"{BASE}/api/alarm/unmute").json()
rec("api_alarm_mute_toggle", m.get("muted") is True and u.get("muted") is False,
    f"mute={m.get('muted')} unmute={u.get('muted')}")

print("\n==== SUMMARY ====")
passed = sum(1 for _, ok, _ in results if ok)
print(f"{passed}/{len(results)} passed")
for name, ok, _ in results:
    if not ok:
        print(f"  FAILED: {name}")

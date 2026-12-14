"""Piper TTS for your bot: POST a text, get a WAV back.

One voice (PIPER_VOICE), downloaded on the first start into voices/ and loaded once.
Every request but /health needs the header `Authorization: Bearer <PIPER_API_KEY>`.
"""

import hmac
import io
import json
import logging
import os
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from piper_tts import PiperVoice, SynthesisConfig
from piper_tts.download_voices import download_voice

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("piper-web")

API_KEY = os.environ.get("PIPER_API_KEY", "")
VOICE = os.environ.get("PIPER_VOICE", "pt_BR-faber-medium").strip()
MAX_CHARS = int(os.environ.get("PIPER_MAX_CHARS", "1000"))
PORT = int(os.environ.get("PORT", "80"))
VOICES = Path(__file__).resolve().parent / "voices"
MAX_BODY = 64 * 1024

if len(API_KEY) < 32:
    log.error("PIPER_API_KEY must be your own random key with at least 32 characters (e.g. openssl rand -hex 32).")
    sys.exit(1)

VOICES.mkdir(exist_ok=True)
if not (VOICES / f"{VOICE}.onnx").exists():
    log.info("Downloading the voice %s (first start only)...", VOICE)
    VOICE = download_voice(VOICE, VOICES)
voice = PiperVoice.load(VOICES / f"{VOICE}.onnx")
# ponytail: one synthesis at a time (CPU-bound); a queue per voice if one core ever stops being the ceiling.
lock = threading.Lock()
log.info("Voice %s loaded (%d Hz, %d speakers).", VOICE, voice.config.sample_rate, voice.config.num_speakers)


def synthesize(body: dict) -> bytes:
    text = body.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text is required")
    if len(text) > MAX_CHARS:
        raise ValueError(f"text is longer than {MAX_CHARS} characters")

    config = SynthesisConfig()
    speed = body.get("length_scale")
    if speed is not None:
        if not isinstance(speed, (int, float)) or not 0.5 <= speed <= 2:
            raise ValueError("length_scale must be a number from 0.5 to 2")
        config.length_scale = float(speed)
    speaker = body.get("speaker_id")
    if speaker is not None:
        if not isinstance(speaker, int) or not 0 <= speaker < voice.config.num_speakers:
            raise ValueError(f"speaker_id must be from 0 to {voice.config.num_speakers - 1}")
        config.speaker_id = speaker

    out = io.BytesIO()
    with lock, wave.open(out, "wb") as wav:
        voice.synthesize_wav(text, wav, syn_config=config)
    return out.getvalue()


class Handler(BaseHTTPRequestHandler):
    server_version = "piper-web"
    sys_version = ""

    def send(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def error(self, status: int, message: str) -> None:
        self.send(status, json.dumps({"error": message}).encode())

    def authorized(self) -> bool:
        given = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        return hmac.compare_digest(given.encode(), API_KEY.encode())

    def do_GET(self) -> None:
        if self.path == "/health":
            return self.send(200, json.dumps({"status": "healthy", "voice": VOICE}).encode())
        if not self.authorized():
            return self.error(401, "missing or wrong API key")
        if self.path == "/info":
            info = {"voice": VOICE, "sample_rate": voice.config.sample_rate, "speakers": voice.config.num_speakers}
            return self.send(200, json.dumps(info).encode())
        self.error(404, "not found")

    def do_POST(self) -> None:
        if self.path != "/synthesize":
            return self.error(404, "not found")
        if not self.authorized():
            return self.error(401, "missing or wrong API key")
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or not 0 < int(length) <= MAX_BODY:
            return self.error(400, "send a JSON body up to 64 KB")
        try:
            body = json.loads(self.rfile.read(int(length)))
            if not isinstance(body, dict):
                raise ValueError("the body must be a JSON object")
            audio = synthesize(body)
        except (ValueError, json.JSONDecodeError) as err:
            return self.error(400, str(err))
        self.send(200, audio, "audio/wav")

    def log_message(self, format: str, *args) -> None:
        pass  # no access log: texts and keys stay out of the logs


log.info("Listening on port %d.", PORT)
ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

import base64, datetime as dt, io, json, os, subprocess, tempfile, threading, unittest, wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
import numpy as np
from shorts import content, render, schedule, voice
import produce, publish

EP = {"subject": "x mark on last train coach", "title": "Why does the last coach have an X?", "header": "The big X",
      "hook": "Why does the last coach of a train have a big X?",
      "guess": "Guess. Is it decoration, a safety signal, or a coach number?",
      "options": ["Decoration", "Safety signal", "Coach number"], "answer_index": 1,
      "reveal": "It tells railway staff that the whole train has passed. If the X is missing, a coach may have come loose.",
      "loop": "So next time, look for the big X.", "description": "d", "prop": "train", "prop_label": "Last coach",
      "lang": "en"}

def fake_speak(text):
    n = int(len(text) * 0.06 * voice.SR)
    step = n / voice.SR / len(text)
    pcm = (0.2 * np.sin(np.arange(n) * 0.03)).astype(np.float32)
    return pcm, {"characters": list(text), "character_start_times_seconds": [i * step for i in range(len(text))],
                 "character_end_times_seconds": [(i + 1) * step for i in range(len(text))]}

class MemoryStore:
    def __init__(self, items): self.items = items
    def list(self): return [dict(m) for m in self.items]
    def update(self, m): self.items[[i["tag"] for i in self.items].index(m["tag"])] = dict(m)
    def download(self, tag, dest):
        d = Path(tempfile.mkdtemp())
        for f in ("video.mp4", "thumbnail.jpg", "captions.srt"): (d / f).write_bytes(b"x")
        return d

class FakeYT:
    def __init__(self): self.bodies = []
    def videos(self): return self
    def thumbnails(self): return self
    def captions(self): return self
    def insert(self, **k):
        if "status" in k["body"]: self.bodies.append(k["body"])
        return self
    def set(self, **k): return self
    def execute(self): return {"id": "vid"}

class Tests(unittest.TestCase):
    def test_episode_valid(self):
        content.validate(dict(EP))

    def test_publishes_6am_ist_every_2_days_without_duplicates(self):
        now = dt.datetime(2026, 12, 30, 12, tzinfo=dt.timezone.utc)
        store = MemoryStore([{**EP, "tag": f"ep-{i}", "status": "queued"} for i in range(5)])
        yt = FakeYT()
        publish.run(store, yt, now)
        publish.run(store, yt, now)
        publish.run(store, yt, now + dt.timedelta(days=2))
        self.assertEqual([b["status"]["publishAt"] for b in yt.bodies],
                         ["2026-12-31T00:30:00Z", "2027-01-02T00:30:00Z", "2027-01-04T00:30:00Z"])

    def test_azure_word_timings(self):
        got = voice.azure_words([("Hi", 0, 0.3, False), ("?", 0.3, 0.3, True)], "Hi?", 0.5)
        self.assertEqual(got, [("Hi?", 0, 0.3)])
        self.assertEqual(len(voice.azure_words([], "one two", 1.0)), 2)

    def test_instant_publish_is_public(self):
        store, yt = MemoryStore([{**EP, "tag": "ep-0", "status": "queued"}]), FakeYT()
        publish.upload(store, yt, store.list()[0])
        self.assertEqual(yt.bodies[0]["status"], {"privacyStatus": "public", "selfDeclaredMadeForKids": False})
        self.assertEqual(store.items[0]["status"], "published")

    def test_music_is_mixed_at_4_percent(self):
        quiet = np.zeros(voice.SR * 4, np.float32)
        segs = {"guess": (0, 0.5, 1.0), "reveal": (1.0, 2.0, 2.5)}
        out = voice.mix(quiet, segs, np.ones(100, np.float32))
        self.assertAlmostEqual(float(out[-1]), 0.04, places=3)

    def test_every_module_compiles(self):
        root = Path(__file__).resolve().parents[1]
        for f in [*root.glob("*.py"), *root.glob("shorts/*.py")]:
            compile(f.read_text(encoding="utf-8"), str(f), "exec")

    def test_default_voice_is_gemini(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x"}), mock.patch.object(voice, "gemini") as g:
            produce.make_speaker()
        g.assert_called_once_with("x", "Kore")

    def test_gemini_voice(self):
        wav = io.BytesIO()
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(48000))
        part = {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(wav.getvalue()).decode()}}
        calls = []

        class Server(BaseHTTPRequestHandler):
            def do_POST(s):
                s.rfile.read(int(s.headers["Content-Length"]))
                calls.append(s.path)
                code = 429 if len(calls) == 1 else 200
                out = {"candidates": [{"content": {"parts": [part]}}]} if code == 200 else {"error": {"code": code}}
                data = json.dumps(out).encode()
                s.send_response(code); s.send_header("Content-Type", "application/json")
                s.send_header("Content-Length", str(len(data))); s.end_headers(); s.wfile.write(data)
            def log_message(s, *a): pass

        server = HTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            speak = voice.gemini("x", "Kore", pause=0,
                                 http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
            pcm, words = speak("one two")
        finally:
            server.shutdown(); server.server_close()
        self.assertAlmostEqual(len(pcm) / voice.SR, 1.0, places=1)
        self.assertEqual([w for w, _, _ in words], ["one", "two"])
        self.assertEqual(len(calls), 2)

    def test_captions_stop_at_pauses(self):
        words = [("a", 0.0, 0.4), ("b", 0.4, 0.8), ("c", 3.2, 3.6)]
        self.assertEqual([len(g) for g in render.group(words, 4)], [2, 1])

    def test_render(self):
        with tempfile.TemporaryDirectory() as d:
            files, duration = render.render(EP, fake_speak, d)
            probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height",
                                             "-of", "csv=p=0", str(files[0])], text=True)
            self.assertIn("h264,1080,1920", probe)
            self.assertIn("aac", probe)

if __name__ == "__main__":
    unittest.main()

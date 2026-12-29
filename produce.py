#!/usr/bin/env python3
"""Create one episode and put it in the queue."""
import datetime as dt, os, re
from shorts import config, content, render, voice
from shorts.store import ReleaseStore

def make_speaker():
    if provider = config.env("TTS_PROVIDER", "gemini")
    if provider == "elevenlabs":
        model = config.env("ELEVENLABS_MODEL_ID", "eleven_v3" if config.LANG == "te" else "eleven_multilingual_v2")
        return voice.elevenlabs(os.environ["ELEVENLABS_API_KEY"],
                                os.environ[f"ELEVENLABS_VOICE_ID_{config.LANG.upper()}"], model)
    if provider == "gemini":
        return voice.gemini(os.environ["GEMINI_API_KEY"], config.env("GEMINI_VOICE", "Kore"))
    default = {"en": "en-IN-PrabhatNeural", "te": "te-IN-MohanNeural"}[config.LANG]
    return voice.azure(os.environ["AZURE_SPEECH_KEY"], config.env("AZURE_SPEECH_REGION", "centralindia"),
                       config.env("AZURE_VOICE", default))

def main():
    store = ReleaseStore()
    items = store.list()
    queued = sum(m["status"] == "queued" for m in items)
    print(f"[produce] queue size: {queued}")
    if config.MAX_QUEUE and queued >= config.MAX_QUEUE:
        print("[produce] queue is full; nothing to do")
        return
    ep = content.new_episode(os.environ["GEMINI_API_KEY"], [m["subject"] for m in items])
    speak = make_speaker()
    files, duration = render.render(ep, speak, "out")
    slug = re.sub(r"[^a-z0-9]+", "-", ep["subject"].lower()).strip("-")[:40]
    tag = f"ep-{dt.datetime.now(dt.timezone.utc):%Y%m%d%H%M%S}-{slug}"
    store.add(tag, {**ep, "status": "queued", "duration": round(duration, 1)}, files)
    print(f"[produce] queued {tag}")

if __name__ == "__main__":
    main()

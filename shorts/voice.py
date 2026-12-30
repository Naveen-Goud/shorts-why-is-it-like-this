import base64, subprocess, time
import numpy as np, requests
from google import genai
from google.genai import errors, types

SR = 44100
SEGMENTS = ["hook", "guess", "reveal", "loop"]
GAP_AFTER = {"hook": 0.25, "guess": 2.4, "reveal": 0.3, "loop": 0.6}  # pause after guess = countdown

def words_from_alignment(al, offset):
    words, cur, start, end = [], "", None, 0.0
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                words.append((cur, start + offset, end + offset))
            cur, start = "", None
        else:
            start = s if start is None else start
            cur, end = cur + ch, e
    if cur:
        words.append((cur, start + offset, end + offset))
    return words

def decode(audio_bytes, input_format=()):
    p = subprocess.run(["ffmpeg", "-v", "error", *input_format, "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                       input=audio_bytes, capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32)

def elevenlabs(api_key, voice_id, model_id):
    def speak(text):
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
                          headers={"xi-api-key": api_key}, json={"text": text, "model_id": model_id}, timeout=120)
        r.raise_for_status()
        d = r.json()
        return decode(base64.b64decode(d["audio_base64"])), d["alignment"]
    return speak

def azure_words(events, text, duration):
    """events: (text, start, end, is_punctuation). Spreads words evenly if Azure sends no timings."""
    words = []
    for w, s, e, punct in events:
        if punct and words:
            words[-1] = (words[-1][0] + w, words[-1][1], words[-1][2])
        elif not punct:
            words.append((w, s, e))
    if words:
        return words
    parts, total, t = text.split(), sum(len(p) for p in text.split()), 0.0
    for p in parts:
        d = duration * len(p) / total
        words.append((p, t, t + d))
        t += d
    return words

def azure(key, region, voice_name):
    import azure.cognitiveservices.speech as sdk

    def speak(text):
        cfg = sdk.SpeechConfig(subscription=key, region=region)
        cfg.speech_synthesis_voice_name = voice_name
        cfg.set_speech_synthesis_output_format(sdk.SpeechSynthesisOutputFormat.Raw44100Hz16BitMonoPcm)
        synth = sdk.SpeechSynthesizer(speech_config=cfg, audio_config=None)
        events = []

        def on_word(ev):
            start = ev.audio_offset / 1e7
            events.append((ev.text, start, start + ev.duration.total_seconds(),
                           ev.boundary_type == sdk.SpeechSynthesisBoundaryType.Punctuation))

        synth.synthesis_word_boundary.connect(on_word)
        r = synth.speak_text_async(text).get()
        if r.reason != sdk.ResultReason.SynthesizingAudioCompleted:
            raise RuntimeError(f"Azure speech failed: {r.cancellation_details.error_details}")
        pcm = np.frombuffer(r.audio_data, dtype=np.int16).astype(np.float32) / 32768
        return pcm, azure_words(events, text, len(pcm) / SR)
    return speak

def gemini(api_key, voice_name, models=("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"),
           http_options=None, pause=30):
    """Free-tier friendly: waits out per-minute limits, then tries the lighter model."""
    client = genai.Client(
        api_key=api_key.strip(),
        http_options=http_options or types.HttpOptions(api_version="v1beta"),
    )
    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name))))

    def speak(text):
        last = None
        for model in models:
            for attempt in range(3):
                try:
                    r = client.models.generate_content(model=model, contents=text, config=config)
                    data = r.candidates[0].content.parts[0].inline_data.data
                    if data[:4] == b"RIFF":
                        pcm = decode(data)
                    else:  # bare 24 kHz 16-bit PCM
                        pcm = decode(data, ["-f", "s16le", "-ar", "24000", "-ac", "1"])
                    # No timings from Gemini: captions are spread across the clip by word length.
                    return pcm, azure_words([], text, len(pcm) / SR)
                except errors.APIError as e:
                    if e.code not in (404, 429, 500, 502, 503, 504):
                        raise
                    last = e
                    print(f"[tts] {model} failed with {e.code}")
                    if e.code == 404:
                        break
                    if attempt < 2:
                        time.sleep(pause * (attempt + 1))
        raise RuntimeError(f"Gemini speech failed: {last}")
    return speak

def narrate(episode, speak):
    """Returns (audio, segments{name:(start,end,pause_end)}, words)."""
    audio, segs, words, t = [], {}, [], 0.0
    for name in SEGMENTS:
        pcm, al = speak(episode[name])
        dur, gap = len(pcm) / SR, GAP_AFTER[name]
        if isinstance(al, list):  # Azure and Gemini: word timings
            words += [(w, s + t, e + t) for w, s, e in al]
        else:                     # ElevenLabs: per-character timings
            words += words_from_alignment(al, t)
        segs[name] = (t, t + dur, t + dur + gap)
        audio += [pcm, np.zeros(int(gap * SR), np.float32)]
        t += dur + gap
    return np.concatenate(audio), segs, words

MUSIC_LEVEL = 0.04    # music loudness as a share of the voice
EFFECT_LEVEL = 0.5    # countdown ticks and reveal chime, also relative to the voice

def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0

def mix(voice, segs):
    """Voice as recorded, a music bed at 4% of its level, quiet ticks and chime."""
    level = rms(voice[np.abs(voice) > 0.01])  # speech only, pauses ignored
    if level < 0.01:
        raise ValueError("voiceover is silent; not making a video without a voice")
    n, t = len(voice), np.arange(len(voice)) / SR
    bed = np.zeros(n)
    chords = [(220, 277, 330), (196, 247, 294), (175, 220, 262), (196, 247, 294)]
    for i in range(0, n, SR * 2):
        for f in chords[(i // (SR * 2)) % 4]:
            seg = t[i:i + SR * 2]
            bed[i:i + len(seg)] += np.sin(2 * np.pi * f * seg) * np.sin(np.pi * np.linspace(0, 1, len(seg)))
    out = voice + bed * (MUSIC_LEVEL * level / rms(bed))

    def tone(at, freq, length):
        i = int(at * SR)
        x = np.arange(min(int(length * SR), n - i)) / SR
        out[i:i + len(x)] += EFFECT_LEVEL * level * np.sin(2 * np.pi * freq * x) * np.exp(-6 * x / length)
    _, gend, gpause = segs["guess"]
    for k in range(int(gpause - gend) + 1):
        tone(gend + k, 880, 0.12)
    for j, f in enumerate((660, 880, 1320)):
        tone(segs["reveal"][0] + j * 0.09, f, 0.3)
    # One fixed gain for the whole track, so the voice-to-music balance never changes.
    return (out * (0.95 / np.max(np.abs(out)))).astype(np.float32)

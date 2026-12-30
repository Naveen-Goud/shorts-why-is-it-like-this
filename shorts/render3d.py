"""3D frames: three.js in headless Chromium, one JPEG per frame."""
import base64, io, os, zlib
from contextlib import contextmanager
from pathlib import Path
from PIL import Image

WEB = Path(__file__).parent / "web"
SKIES = [("#4aa8ff", "#d2eeff"), ("#ff8a66", "#ffe2b4"), ("#6f62d0", "#dcd0ff"), ("#2fa89c", "#c8f5e1")]
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]

@contextmanager
def open_scene(ep, segs, chunks, words):
    """Yields frame(t) -> JPEG bytes."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None, args=ARGS)
        try:
            page, errors = browser.new_page(), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_content("<!doctype html><meta charset='utf-8'><body></body>")
            for js in ("three.min.js", "scene.js"):
                page.add_script_tag(content=(WEB / js).read_text(encoding="utf-8"))
            page.evaluate("data => init(data)", {
                "sky": SKIES[zlib.crc32(ep["subject"].encode()) % len(SKIES)], "prop": ep["prop"],
                "label": ep["prop_label"], "header": ep["header"], "options": ep["options"],
                "answer": ep["answer_index"], "segs": segs, "chunks": chunks, "words": words})
            if errors:
                raise RuntimeError(f"3D scene error: {errors[0]}")

            def frame(t):
                return base64.b64decode(page.evaluate("t => frame(t)", t).split(",", 1)[1])
            yield frame
        finally:
            browser.close()

def as_image(jpeg):
    return Image.open(io.BytesIO(jpeg))

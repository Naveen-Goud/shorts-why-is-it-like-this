"""Video queue: one GitHub release per episode (files = assets, state = JSON release notes)."""
import json, subprocess, tempfile
from pathlib import Path

def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout

def notes_file(meta):
    f = tempfile.NamedTemporaryFile("w", delete=False, suffix=".json", encoding="utf-8")
    json.dump(meta, f, ensure_ascii=False, indent=2); f.close()
    return f.name

class ReleaseStore:
    def list(self):
        items = []
        out = gh("api", "--paginate", "repos/{owner}/{repo}/releases", "--jq", ".[] | {tag: .tag_name, body: .body}")
        for line in out.splitlines():
            r = json.loads(line)
            if r["tag"].startswith("ep-"):
                items.append({**json.loads(r["body"]), "tag": r["tag"]})
        return sorted(items, key=lambda m: m["tag"])

    def add(self, tag, meta, files):
        gh("release", "create", tag, *map(str, files), "--title", meta["title"], "--notes-file", notes_file(meta))

    def update(self, meta):
        gh("release", "edit", meta["tag"], "--notes-file", notes_file({k: v for k, v in meta.items() if k != "tag"}))

    def download(self, tag, dest):
        gh("release", "download", tag, "-D", str(dest), "--clobber")
        return Path(dest)

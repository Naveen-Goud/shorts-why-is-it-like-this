#!/usr/bin/env python3
"""Upload queued episodes as private with publishAt, so YouTube releases them at the exact time."""
import base64, datetime as dt, json, os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from shorts import config, schedule
from shorts.store import ReleaseStore

def youtube():
    info = json.loads(base64.b64decode(os.environ["YOUTUBE_TOKEN_B64"]))
    creds = Credentials.from_authorized_user_info(info)
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)

def metadata(m):
    """Episode tags first, then series tags, within YouTube's limit; at most 5 hashtags."""
    tags, size = [], 0
    for t in [*m.get("tags", []), *config.BASE_TAGS]:
        t = str(t).lstrip("#").replace("<", "").replace(">", "").strip()
        if t and t.lower() not in (x.lower() for x in tags) and size + len(t) + 3 <= 450:
            tags.append(t); size += len(t) + 3
    hashtags = []
    for h in ["#shorts", *m.get("hashtags", []), *config.BASE_HASHTAGS]:
        h = "#" + str(h).lstrip("#").replace(" ", "")
        if len(h) > 1 and h.lower() not in (x.lower() for x in hashtags):
            hashtags.append(h)
    return tags, hashtags[:5]

def body(m, publish_at):
    tags, hashtags = metadata(m)
    sources = ", ".join(m.get("sources", [])[:5])
    text = f"{m['description']}\n\nSources: {sources}\n\n{config.MENTIONS}\n{' '.join(hashtags)}"
    return {"snippet": {"title": m["title"][:100].replace("<", "").replace(">", ""),
                        "description": text[:4900].replace("<", "").replace(">", ""),
                        "tags": tags, "categoryId": "27", "defaultLanguage": m["lang"]},
            "status": {"privacyStatus": "private", "publishAt": publish_at, "selfDeclaredMadeForKids": False}}

def optional(label, request):
    try:
        request.execute()
    except Exception as e:
        print(f"[publish] {label} not set: {e}")

def run(store, yt, now):
    for m, slot in schedule.plan(store.list(), now):
        d = store.download(m["tag"], f"queue/{m['tag']}")
        # Mark first: if a run dies mid-upload, the episode is not uploaded twice.
        m.update(status="uploading", publish_at=slot); store.update(m)
        try:
            res = yt.videos().insert(part="snippet,status", body=body(m, slot),
                                     media_body=MediaFileUpload(str(d / "video.mp4"), mimetype="video/mp4", resumable=True)).execute()
        except HttpError as e:
            if e.resp.status < 500:  # refused (quota, auth, bad data): nothing was created, so retry later
                m.update(status="queued", publish_at=None); store.update(m)
            raise
        m.update(status="scheduled", youtube_id=res["id"]); store.update(m)
        optional("thumbnail", yt.thumbnails().set(videoId=res["id"], media_body=MediaFileUpload(str(d / "thumbnail.jpg"))))
        optional("caption track", yt.captions().insert(
            part="snippet", body={"snippet": {"videoId": res["id"], "language": m["lang"], "name": ""}},
            media_body=MediaFileUpload(str(d / "captions.srt"), mimetype="application/octet-stream")))
        print(f"[publish] {m['tag']} -> {res['id']} at {slot}")

if __name__ == "__main__":
    run(ReleaseStore(), youtube(), dt.datetime.now(dt.timezone.utc))

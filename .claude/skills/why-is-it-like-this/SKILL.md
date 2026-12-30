---
name: why-is-it-like-this
description: Create, check, queue and schedule "Why Is It Like This?" YouTube Shorts in this repo. Use this whenever the task involves a new episode or topic, the script or facts, animation, captions, props, the video queue, the publishing schedule, or a failed Produce or Schedule workflow run.
---

# Why Is It Like This?

A cartoon detective explains the reason behind everyday design in India.
Format: hook question, three options, countdown, reveal, loop line. 25-45 seconds, 1080x1920.

## Pipeline
| Step | Code | Notes |
|---|---|---|
| Idea, script, fact-check | `shorts/content.py` | Grounded Gemini; needs 2+ source sites and a second strict check |
| Voice and word timing | `shorts/voice.py` | Gemini TTS (default, estimated timing), Azure or ElevenLabs via `TTS_PROVIDER` |
| Animation and captions | `shorts/render.py` | Fixed engine; the model supplies data, never code |
| Queue | `shorts/store.py` | One GitHub release per episode |
| Schedule and upload | `shorts/schedule.py`, `publish.py` | Private upload with `publishAt` |

`produce.py` runs 4 times a day and, in the default `instant` mode, uploads each video as public (status `published`). The schedule below applies only when `PUBLISH_MODE=scheduled`. `publish.py` runs twice a day and fills slots: every 2 days, 06:00 IST.

## Editorial rules
- Music: only tracks licensed to the owner, in `assets/music/`. Never take audio from other videos.
- Only facts an official or reputable source states clearly. A wrong reveal costs more than a skipped day.
- No myths, disputed history, religion, politics, health or finance advice, or real people.
- Vary the object type between episodes (rail, road, building, household, money).
- Plain spoken language; 65-95 words.

## Episode data
`subject, title, header, hook, guess, options[3], answer_index, reveal, loop, description, prop, prop_label, tags, hashtags, sources, lang, status`
Status moves `queued` -> `uploading` -> `scheduled`.

## Common tasks
- **Test without API keys:** `python -m unittest discover -s tests -v`
- **Add a prop:** add its name to `PROPS` in `shorts/config.py` and a branch in `Scene.prop`; render sample frames and look at them.
- **Drop a bad queued episode:** `gh release delete <tag> --yes --cleanup-tag`
- **Episode stuck in `uploading`:** check YouTube Studio first. If the video is there, set status `scheduled`; if not, set `queued`. It is not retried automatically, to avoid duplicates.
- **Remove a scheduled video:** delete or reschedule it in YouTube Studio.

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
| Animation and captions | `shorts/web/scene.js`, `shorts/render3d.py` | 3D (three.js in Chromium); 2D fallback in `render.py`. The model supplies data, never code |
| Queue | `shorts/store.py` | One GitHub release per episode |
| Schedule and upload | `shorts/schedule.py`, `publish.py` | Private upload with `publishAt` |

`produce.py` runs up to 4 times a day (pausing while 4 videos wait), then `publish.py` schedules them: daily at 06:00 and 16:00 IST, at least 24 hours ahead. `publish.yml` is the backup run.

## 3D visual standard
Apply this to every visual change.
- **Depth:** foreground detective, midground prop, background trees and clouds. No flat shapes standing in for objects.
- **Light:** one shadow-casting sun plus hemisphere fill; toon shading; rounded (bevelled) edges.
- **Motion:** the camera always moves a little and pushes in at the reveal; nothing on screen is frozen for over a second.
- **Shots:** close open, wide quiz, close-up during the countdown, punch-in on the reveal, return to the opening view.
- **Hook:** the prop is moving in the first second and the headline is readable at once.
- **Safe area:** headline near y 210, cards and captions between y 1280 and 1750. Keep the prop clear of both.
- **Deterministic:** `frame(t)` depends only on `t` and the episode data. No `Math.random`, timers or network.
- **Check:** render frames at the hook, countdown and reveal for every prop, and look at them before shipping.
- **Budget:** 24 fps; a 40 s video must render on a 2-core runner well within the job timeout.

## Sound
Voice only: no music or sound effects. A silent voiceover fails the run.

## Script standard
- A tiny drama: tense hook in 12 words or fewer, an "imagine" scene with stakes, tempting options, a beat of
  suspense, the twist, who it protects, and an emotional last line that loops.
- Short spoken sentences, 60-85 words in all. No "Did you know" or greetings.
- Imagined scenes are labelled "imagine". Never invent accidents, people, numbers or history.

## Motion and effects
| Moment | What happens |
|---|---|
| Opening | Each prop type has its own entrance, dust puffs, detective walks in, birds fly |
| Countdown | Spotlight with a heartbeat, close-up, hand to chin, worried brows |
| Reveal | Flash, shake, shockwave ring, light rays, stars, confetti, detective flips and waves |

Subtitles are approved by the owner: do not change the caption code unless asked.

## Publishing and reach
- Two posting days, then one day off (`REST_DATE`, `REST_EVERY`); creation still runs daily.
- Upload ahead as private with `publishAt`; YouTube makes it public at 06:00 or 16:00 IST (`PUBLISH_TIMES`).
- Episode tags plus `BASE_TAGS`; `#shorts` and up to 4 more hashtags; all must match the video.
- `MENTIONS` holds only the owner's or a collaborator's handles. Never tag unrelated channels.

## Editorial rules
- Only facts an official or reputable source states clearly. A wrong reveal costs more than a skipped day.
- No myths, disputed history, religion, politics, health or finance advice, or real people.
- Vary the object type between episodes (rail, road, building, household, money).
- Plain spoken language.

## Episode data
`subject, title, header, hook, guess, options[3], answer_index, reveal, loop, description, prop, prop_label, tags, hashtags, sources, lang, status`
Status moves `queued` -> `uploading` -> `scheduled`.

## Common tasks
- **Test without API keys:** `python -m unittest discover -s tests -v`
- **Add a prop:** add its name to `PROPS` in `shorts/config.py` and a branch in `Scene.prop`; add a matching builder to `PROPS` in `scene.js`; render sample frames and look at them.
- **Drop a bad queued episode:** `gh release delete <tag> --yes --cleanup-tag`
- **Episode stuck in `uploading`:** check YouTube Studio first. If the video is there, set status `scheduled`; if not, set `queued`. It is not retried automatically, to avoid duplicates.
- **Remove a scheduled video:** delete or reschedule it in YouTube Studio.

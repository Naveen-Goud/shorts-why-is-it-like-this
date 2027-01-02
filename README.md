# Why Is It Like This?

Automated Shorts: published every day at 06:00 and 16:00 IST, uploaded at least 24 hours ahead as private.

## Secrets (Settings -> Secrets and variables -> Actions)
`GEMINI_API_KEY` (script and voice),
`YOUTUBE_TOKEN_B64` (base64 of the token JSON; use a token for the NEW channel).

## Variables (optional)
`PUBLISH_TIMES` (06:00,16:00), `REST_DATE` (2027-01-04) and `REST_EVERY` (3; 0 = no days off), `MIN_LEAD_HOURS` (24), `MAX_QUEUE` (4; 0 = no limit), `CHANNEL_LANG` (en/te),
`MENTIONS` (your own or collaborators' @handles), `GEMINI_MODEL`, `GEMINI_VOICE`, `TTS_PROVIDER` (gemini/azure/elevenlabs, with that provider's secrets).

## How timing works
Creation runs up to 4 times a day and pauses while 4 videos are waiting. Each run then uploads waiting videos as
private with `publishAt`, filling slots up to 4 days ahead. YouTube publishes at that time, so a late GitHub run
does not move it. Review videos in YouTube Studio during the lead time. Scheduled workflows run only from `main`.

## Limits to know
- YouTube keeps API uploads private for unaudited API projects, even with `publishAt`. Test one video first.
- GitHub may disable schedules in a public repo after 60 days without repository activity.
- Videos wait as GitHub release files (private only if the repo is private).
- Gemini TTS has daily limits and gives no word timings, so captions are estimated.

# Why Is It Like This?

Automated Shorts: 4 videos produced a day, 1 published every 2 days at 06:00 IST.

## Secrets (Settings -> Secrets and variables -> Actions)
`GEMINI_API_KEY`, `AZURE_SPEECH_KEY` (free F0 Speech resource),
`YOUTUBE_TOKEN_B64` (base64 of the token JSON; use a token for the NEW channel).

## Variables (optional)
`AZURE_SPEECH_REGION` (default centralindia), `AZURE_VOICE`, `TTS_PROVIDER` (azure/elevenlabs; ElevenLabs also needs
its `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID_EN`/`_TE` secrets),
`CHANNEL_LANG` (en/te), `ANCHOR_DATE` (first publish date, default 2026-12-31), `GAP_DAYS` (2),
`VIDEOS_PER_SLOT` (1), `MAX_QUEUE` (0 = no limit), `GEMINI_MODEL`.

## How timing works
Uploads are private with `publishAt`, so YouTube releases them at 06:00. GitHub's own cron can run late,
which is why the upload happens up to 3 days ahead. Scheduled workflows run only from `main`.

## Limits to know
- 4 a day in, 1 every 2 days out: the queue grows by about 105 videos a month. Set `MAX_QUEUE` to cap cost.
- Videos wait as GitHub release files (private if the repo is private).
- YouTube locks API uploads as private for unaudited API projects.
- Watch queued videos before they publish; automated fact-checks can miss errors.

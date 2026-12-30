import json, re, time
from google import genai
from google.genai import errors, types
from . import config

LANG_NAME = {"en": "simple Indian English", "te": "natural spoken Telugu (Telugu script)"}

def parse_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise ValueError("no JSON in model reply")
    return json.loads(m.group(0))

def ask(client, prompt):
    """Grounded call with model fallback. Returns (json, set of source sites)."""
    last = None
    for model in dict.fromkeys(config.MODELS):
        for attempt in range(2):
            try:
                r = client.models.generate_content(
                    model=model, contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json"))
                meta = r.candidates[0].grounding_metadata
                chunks = (meta.grounding_chunks if meta else None) or []
                sites = {c.web.title or c.web.uri for c in chunks if c.web}
                return parse_json(r.text), sites
            except ValueError as e:
                last = e
            except errors.APIError as e:
                if e.code not in (404, 429, 500, 502, 503, 504):
                    raise
                last = e
                if e.code == 404:
                    break
                time.sleep(15)
            print(f"[gemini] {model}: {last}")
    raise last

def validate(ep):
    for k in ("subject", "title", "header", "hook", "guess", "reveal", "loop", "description", "prop", "prop_label"):
        if not str(ep.get(k, "")).strip():
            raise ValueError(f"missing {k}")
    if len(ep.get("options", [])) != 3 or ep.get("answer_index") not in (0, 1, 2):
        raise ValueError("need 3 options and answer_index 0-2")
    words = sum(len(ep[k].split()) for k in ("hook", "guess", "reveal", "loop"))
    if not 45 <= words <= 120:
        raise ValueError(f"script has {words} words")
    if len(ep["hook"].split()) > 14:
        raise ValueError("hook is too long")
    if ep["hook"].strip().lower().startswith("did you know"):
        raise ValueError("weak hook")
    if ep["prop"] not in config.PROPS:
        ep["prop"] = "object"
    return ep

def new_episode(api_key, past_subjects, lang=config.LANG, tries=4):
    client = genai.Client(api_key=api_key.strip())
    for _ in range(tries):
        prompt = f"""Write one YouTube Short for the series "Why Is It Like This?": a cartoon detective
explains a design choice people in India see every day (railways, roads, buildings, money, household things).
Use Google Search. Only pick a fact that an official or reputable source states clearly. Skip myths and disputes.
Do not reuse any of these subjects: {json.dumps(past_subjects[-300:])}
Write spoken text in {LANG_NAME[lang]}. Total spoken words 60-85. No stage directions.
Tell it as a tiny drama with feeling, not a lecture:
- hook: at most 12 words. Drop "you" into a tense moment about something they have seen. No "Did you know" or greeting.
  Draft three hooks and keep the strongest.
- guess: "imagine" the viewer in the scene where it matters (a night platform, a rainy road), raise the stakes,
  then dare them to choose between three tempting options.
- reveal: build one beat of suspense, give the twist, then who it protects or what it saves, so the viewer feels relief,
  worry, pride or surprise. Short sentences with pauses marked by full stops.
- loop: an emotional last line that sends them back to the opening, and may ask them to comment who they would tell.
The drama comes from true stakes. Imagined scenes must be clearly framed with "imagine". Never invent accidents,
people, numbers or history, and no fear or outrage bait.
- title: under 70 characters, curious and emotional, truthful to the video.
- tags: 12 search phrases people would really type about this subject.
- hashtags: "#shorts" plus 3 about this subject.
Reply with JSON only:
{{"subject":"short english id of the object and question","title":"under 70 characters","header":"2-5 word on-screen headline",
"hook":"the question","guess":"invites a guess and reads the three options","options":["max 4 words","...","..."],
"answer_index":0,"reveal":"the real reason, 2-3 sentences","loop":"one line leading back to the question",
"prop":"one of {config.PROPS}","prop_label":"max 3 words shown on the drawing",
"description":"2 sentences","tags":["..."],"hashtags":["#shorts"]}}"""
        try:
            ep, sites = ask(client, prompt)
            validate(ep)
            if ep["subject"].lower() in {s.lower() for s in past_subjects}:
                raise ValueError("repeated subject")
            # if len(sites) < 2:
            #     raise ValueError(f"only {len(sites)} source site(s)")
            check, _ = ask(client, "Fact-check with Google Search. Be strict. Reply with JSON only: "
                           '{"accurate": true or false, "reason": "..."}\nCLAIMS: ' +
                           json.dumps({k: ep[k] for k in ("hook", "reveal", "options", "answer_index")}, ensure_ascii=False))
            if check.get("accurate") is not True:
                raise ValueError(f"fact-check failed: {check.get('reason')}")
            ep.update(lang=lang, sources=sorted(sites))
            return ep
        except ValueError as e:
            print(f"[content] rejected: {e}")
    raise RuntimeError("no episode passed the checks")

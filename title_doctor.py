"""
Title Doctor
============
public होने के बाद views कम हों तो title बदलता है (ज़्यादा से ज़्यादा 4 बार):
  1 घंटे बाद 50 से कम, 24 घंटे बाद 100 से कम, 48 घंटे बाद 200 से कम, 7 से 14 दिन के बीच वाले रविवार को 200 से कम।
आख़िरी बदलाव के 48 घंटे बाद views की रिपोर्ट (200+ = सफल)। Thumbnail नहीं बदलता।

TITLE_DOCTOR_MODE:
  dry  (default) -> सिर्फ़ Telegram पर सुझाव, YouTube पर कुछ नहीं बदलता
  auto           -> title सच में बदलता है

रिकॉर्ड title_state.json में रहता है।
"""

import json
import os
import re
from datetime import datetime, timedelta, timezone
from functools import partial
from pathlib import Path

import requests

STATE_FILE = Path("title_state.json")
TOKEN_FILE = "token.json"
MANAGE_SCOPES = {
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
}

# (public होने के कितने समय बाद, इससे कम views पर title बदलो)
STAGES = ((timedelta(hours=1), 50), (timedelta(hours=24), 100), (timedelta(hours=48), 200),
          (timedelta(days=7), 200))
GOOD_VIEWS = 200
EARLY_END = timedelta(hours=72)  # इसके बाद 7वें दिन तक नहीं छेड़ते
MAX_AGE = timedelta(days=14)  # इससे पुराने वीडियो को कभी नहीं छेड़ते
FOLLOW_UP = timedelta(hours=48)
MAX_PER_RUN = 5


def send_telegram(text):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    print(text)
    if not token or not chat:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat, "text": text}, timeout=20)
    except Exception as e:  # noqa: BLE001
        print("Telegram नहीं गया:", type(e).__name__)


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def youtube_client():
    """YouTube client, या None अगर token में title बदलने की अनुमति न हो।"""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(TOKEN_FILE)
    creds.refresh(Request())
    info = requests.get("https://oauth2.googleapis.com/tokeninfo",
                        params={"access_token": creds.token}, timeout=15).json()
    if not MANAGE_SCOPES & set(info.get("scope", "").split()):
        return None
    return build("youtube", "v3", credentials=creds)


def recent_videos(youtube):
    """चैनल के आख़िरी 200 uploads तक (7 दिन वाली जाँच के लिए पुराने भी चाहिए)।"""
    channel = youtube.channels().list(part="contentDetails", mine=True).execute()
    playlist = channel["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token = [], None
    for _ in range(4):
        extra = {"pageToken": token} if token else {}
        page = youtube.playlistItems().list(part="contentDetails", playlistId=playlist,
                                            maxResults=50, **extra).execute()
        ids += [i["contentDetails"]["videoId"] for i in page.get("items", [])]
        token = page.get("nextPageToken")
        if not token:
            break
    return fetch(youtube, ids)


def fetch(youtube, ids):
    videos = []
    for start in range(0, len(ids), 50):
        res = youtube.videos().list(part="snippet,status,statistics",
                                    id=",".join(ids[start:start + 50])).execute()
        videos += res.get("items", [])
    return videos


def views_of(video):
    """views छिपे या न मिले हों तो None (तब कोई फ़ैसला नहीं)।"""
    count = video.get("statistics", {}).get("viewCount")
    return None if count is None else int(count)


def stage_of(age):
    """उम्र के हिसाब से कौन-सी जाँच (0-3); 1 घंटे से पहले, 3 से 7 दिन के बीच या 14 दिन बाद None।"""
    if age >= MAX_AGE or EARLY_END <= age < STAGES[-1][0]:
        return None
    passed = [n for n, (after, _) in enumerate(STAGES) if age >= after]
    return passed[-1] if passed else None


def done_stages(record, video):
    """इस वीडियो पर किन जाँचों में title बदला जा चुका है।"""
    if not record or record["status"] == "suggested":
        return []
    if "stages" in record:
        return record["stages"]
    # पुराने record में stages नहीं: बदलने के समय की उम्र से निकालो
    old = stage_of(parse_time(record["changed_at"]) - parse_time(video["snippet"]["publishedAt"]))
    return [] if old is None else [old]


def is_sunday(now):
    """7 दिन वाला बदलाव सिर्फ़ रविवार (IST) को।"""
    return (now + timedelta(hours=5, minutes=30)).weekday() == 6


def needs_new_title(video, state, now, mode):
    record = state.get(video["id"])
    # dry में एक बार सुझाया हुआ दोबारा न भेजें; auto में उस पर अमल हो सकता है
    if record and record["status"] == "suggested" and mode != "auto":
        return False
    if video["status"].get("privacyStatus") != "public":
        return False
    if video["snippet"].get("liveBroadcastContent", "none") != "none":
        return False
    views = views_of(video)
    stage = stage_of(now - parse_time(video["snippet"]["publishedAt"]))
    if views is None or stage is None or views >= STAGES[stage][1]:
        return False
    if stage == len(STAGES) - 1 and not is_sunday(now):
        return False
    done = done_stages(record, video)
    return not done or stage > max(done)


def clean_title(raw, old):
    lines = (raw or "").strip().splitlines()
    title = re.sub(r"[<>]", "", lines[0] if lines else "").strip().strip("\"'*` ").strip()
    if not title:
        return None
    if "#shorts" in old.lower() and "#shorts" not in title.lower():
        title = f"{title[:92].rstrip()} #Shorts"
    title = tidy(title)
    if len(title) > 100 or title.casefold() == old.casefold():
        return None
    return title


def tidy(title):
    """colon के दोनों तरफ़ space; 10:30 जैसा समय वैसा ही।"""
    return " ".join(re.sub(r"\s*(?<!\d):\s*|\s*:(?!\d)\s*", " : ", title).split())


def hide_keys(text):
    for name, value in os.environ.items():
        if "API_KEY" in name and value.strip():
            text = text.replace(value.strip(), "***")
    return text


def gemini_models():
    return [m.strip() for m in (os.getenv("GEMINI_MODELS") or "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.6-flash").split(",") if m.strip()]


def ask_gemini(model, key, prompt):
    from google import genai

    # client को variable में रखना ज़रूरी: वरना request से पहले ही बंद हो जाता है
    client = genai.Client(api_key=key)
    return client.models.generate_content(model=model, contents=prompt).text


def ask_groq(key, model, prompt):
    res = requests.post("https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={"model": model, "messages": [{"role": "user", "content": prompt}]},
                        timeout=60)
    res.raise_for_status()
    return res.json()["choices"][0]["message"]["content"]


def ai_sources():
    """पहले Gemini की तीनों keys, फिर Groq backup।"""
    for model in gemini_models():
        for n in (1, 2, 3):
            key = os.getenv(f"GEMINI_API_KEY_{n}", "").strip()
            if key:
                yield f"Gemini key {n} {model}", partial(ask_gemini, model, key)
    key = os.getenv("GROQ_API_KEY", "").strip()
    if key:
        for model in ("openai/gpt-oss-120b", "qwen/qwen3.8-27b"):
            yield f"Groq {model}", partial(ask_groq, key, model)


def new_title(snippet, tried=()):
    """AI से नया title; न बने तो None (तब कुछ नहीं बदलता)।"""
    old = snippet["title"]
    prompt = (
        "तुम हिंदी न्यूज़ चैनल के YouTube title लेखक हो। नीचे वाले वीडियो पर views कम हैं। "
        "एक बेहतर, साफ़ और खोजने लायक title लिखो।\n"
        "नियम: सिर्फ़ वही तथ्य जो पुराने title या description में हैं; भ्रामक या बढ़ा-चढ़ाकर कुछ नहीं; description में न हो तो कोई list, cutoff, link या PDF देने का वादा मत करो; "
        "भाषा और लिपि पुराने title जैसी; 90 अक्षर से छोटा; जवाब में सिर्फ़ title।\n\n"
        f"पहले आज़माए title (इनसे साफ़ अलग लिखो): {' | '.join(tried)}\n"
        f"पुराना title: {old}\n\nDescription:\n{snippet.get('description', '')[:1500]}"
    )
    for name, ask in ai_sources():
        try:
            title = clean_title(ask(prompt), old)
            if title and title not in tried:
                return title
        except Exception as e:  # noqa: BLE001
            print(f"{name} नाकाम:", type(e).__name__, hide_keys(str(e))[:200])
    return None


def change_title(youtube, video, title):
    # update में जो field न भेजें वह मिट सकती है, इसलिए पुरानी सब साथ भेजते हैं
    old = video["snippet"]
    snippet = {k: old[k] for k in ("description", "tags", "categoryId", "defaultLanguage",
                                   "defaultAudioLanguage") if k in old}
    snippet["title"] = title
    youtube.videos().update(part="snippet", body={"id": video["id"], "snippet": snippet}).execute()


def follow_up(youtube, state, now):
    due = [vid for vid, r in state.items()
           if r["status"] == "changed" and now - parse_time(r["changed_at"]) >= FOLLOW_UP]
    if not due:
        return
    found = {v["id"]: v for v in fetch(youtube, due)}
    for vid in due:
        record = state[vid]
        views = views_of(found[vid]) if vid in found else None
        record.update(status="checked", checked_at=now.isoformat(), views_after=views)
        save_state(state)
        if views is None:
            continue
        verdict = "✅ सफल" if views >= GOOD_VIEWS else "➖ 200 से कम"
        send_telegram(f"📊 48 घंटे बाद: {verdict}\n{record['new_title']}\n"
                      f"views: {record['views_before']} → {views}\nhttps://youtu.be/{vid}")


def run(youtube, now, mode, make_title=new_title):
    state = load_state()
    follow_up(youtube, state, now)
    videos = recent_videos(youtube)
    low = [v for v in videos if needs_new_title(v, state, now, mode)]
    count = 0
    for video in low:
        if count >= MAX_PER_RUN:
            break
        count += 1
        vid, old = video["id"], video["snippet"]["title"]
        record = state.get(vid) or {}
        history = record.get("history") or [t for t in (record.get("old_title"),) if t]
        if record.get("status") == "suggested":
            title, history = record["new_title"], []
        else:
            title = make_title(video["snippet"], tried=history + [old])
        if not title:
            continue
        views = views_of(video)
        stage = stage_of(now - parse_time(video["snippet"]["publishedAt"]))
        fresh = record.get("status") in (None, "suggested")
        # old_title और views_before पहली बार वाले ही रहें (dashboard इन्हें दिखाता है)
        entry = {"old_title": old if fresh else record["old_title"], "new_title": title,
                 "views_before": views if fresh else record["views_before"]}
        if mode == "auto":
            done = done_stages(record, video)
            try:
                change_title(youtube, video, title)
            except Exception as e:  # noqa: BLE001
                if "TEST_AND_COMPARE" not in str(e):
                    raise
                print("⏭️ Test & Compare चल रहा है, title नहीं बदला:", video["id"])
                count -= 1   # इसकी जगह अगला वीडियो
                continue
            entry.update(status="changed", changed_at=now.isoformat(), stages=done + [stage],
                         history=(history or [old]) + [title])
            head = f"✏️ Title बदल दिया ({len(entry['stages'])}/4)"
        else:
            entry.update(status="suggested", suggested_at=now.isoformat())
            head = "💡 सुझाव (dry run, कुछ बदला नहीं)"
        state[vid] = entry
        save_state(state)
        send_telegram(f"{head}\nviews: {views}\nपुराना: {old}\nनया: {title}\nhttps://youtu.be/{vid}")
    print(f"कम views वाले वीडियो: {len(low)}")


def main():
    mode = "auto" if os.getenv("TITLE_DOCTOR_MODE", "").strip().lower() == "auto" else "dry"
    youtube = youtube_client()
    if youtube is None:
        send_telegram("❌ Title Doctor: YT_TOKEN_JSON में title बदलने की अनुमति (youtube scope) नहीं है।\n"
                      "PC पर get_token.py चलाकर नया token बनाएँ और GitHub secret YT_TOKEN_JSON में डालें।")
        raise SystemExit(1)
    run(youtube, datetime.now(timezone.utc), mode)


if __name__ == "__main__":
    main()

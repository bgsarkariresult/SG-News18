"""Awaaz ke liye English shabd Devanagari me badalta hai (captions/title par asar nahi).
Koi shabd galat bole to WORDS me ek line jodein: "english": "हिंदी उच्चारण"."""
import json
import re
from itertools import islice

WORDS = {
    "5g": "फ़ाइव जी", "4g": "फ़ोर जी", "ai": "ए आई", "smartphone": "स्मार्टफ़ोन", "phone": "फ़ोन",
    "mobile": "मोबाइल", "camera": "कैमरा", "battery": "बैटरी", "charging": "चार्जिंग", "fast": "फ़ास्ट",
    "online": "ऑनलाइन", "offline": "ऑफ़लाइन", "booking": "बुकिंग", "update": "अपडेट", "news": "न्यूज़",
    "breaking": "ब्रेकिंग", "video": "वीडियो", "channel": "चैनल", "subscribe": "सब्सक्राइब",
    "like": "लाइक", "share": "शेयर", "comment": "कमेंट", "follow": "फ़ॉलो", "viral": "वायरल",
    "shorts": "शॉर्ट्स", "reel": "रील", "live": "लाइव", "link": "लिंक", "website": "वेबसाइट",
    "app": "ऐप", "internet": "इंटरनेट", "digital": "डिजिटल", "technology": "टेक्नोलॉजी", "tech": "टेक",
    "police": "पुलिस", "court": "कोर्ट", "government": "गवर्नमेंट", "minister": "मिनिस्टर",
    "report": "रिपोर्ट", "result": "रिज़ल्ट", "admit": "एडमिट", "card": "कार्ड", "exam": "एग्ज़ाम",
    "bank": "बैंक", "market": "मार्केट", "price": "प्राइस", "offer": "ऑफ़र", "sale": "सेल",
    "launch": "लॉन्च", "model": "मॉडल", "company": "कंपनी", "team": "टीम", "match": "मैच",
    "cricket": "क्रिकेट", "film": "फ़िल्म", "movie": "मूवी", "trailer": "ट्रेलर", "school": "स्कूल",
    "college": "कॉलेज", "student": "स्टूडेंट", "train": "ट्रेन", "flight": "फ़्लाइट",
    "google": "गूगल", "youtube": "यूट्यूब", "facebook": "फ़ेसबुक", "instagram": "इंस्टाग्राम",
    "whatsapp": "व्हाट्सऐप", "telegram": "टेलीग्राम", "apple": "ऐपल", "samsung": "सैमसंग",
    "iphone": "आईफ़ोन", "isro": "इसरो", "nasa": "नासा", "india": "इंडिया", "news18": "न्यूज़ एटीन",
    "flipkart": "फ़्लिपकार्ट", "amazon": "अमेज़न", "jio": "जियो", "airtel": "एयरटेल",
    "laptop": "लैपटॉप", "processor": "प्रोसेसर", "display": "डिस्प्ले", "storage": "स्टोरेज",
    "recharge": "रीचार्ज", "discount": "डिस्काउंट", "electric": "इलेक्ट्रिक", "scooter": "स्कूटर",
    "bike": "बाइक", "car": "कार", "petrol": "पेट्रोल", "diesel": "डीज़ल",
    "election": "इलेक्शन", "budget": "बजट", "tax": "टैक्स", "policy": "पॉलिसी",
    "scheme": "स्कीम", "registration": "रजिस्ट्रेशन", "apply": "अप्लाई", "download": "डाउनलोड",
    "vacancy": "वैकेंसी", "recruitment": "रिक्रूटमेंट", "official": "ऑफ़िशियल", "portal": "पोर्टल",
}
LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "ए बी सी डी ई एफ़ जी एच आई जे के एल एम एन ओ पी क्यू आर एस टी यू वी डब्ल्यू एक्स वाई ज़ेड".split()))
_WORD = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]*[A-Za-z][A-Za-z0-9]*(?![A-Za-z0-9])")

LEARNED = {}   # is run me AI se mile uchcharan (sirf awaaz ke liye)


def ask_ai(prompt):
    """Gemini (fail ho to Groq) — wahi keys jo Title Doctor use karta hai; 4 koshish tak."""
    from title_doctor import ai_sources
    for name, ask in islice(ai_sources(), 4):
        try:
            yield ask(prompt)
        except Exception as e:  # noqa: BLE001
            print(f"🔤 {name} nakaam:", type(e).__name__)


def learn(texts, ask=ask_ai):
    """Script ke jo English shabd suchi me nahi, unka Devanagari uchcharan AI se ek hi baar me lo.
    Fail ho to kuch nahi badalta: video rukta nahi."""
    words = sorted({w for w in _WORD.findall(" ".join(texts))
                    if w.lower() not in WORDS and w.lower() not in LEARNED})[:80]
    if not words:
        return
    prompt = ("Neeche English shabd/naam hain jo ek Hindi news me bole jayenge. Har ek ka Hindi "
              "uchcharan sirf Devanagari me likho (anuvaad mat karo; BJP jaise sankshep akshar-akshar). "
              "Sirf JSON object lauta: {\"shabd\": \"uchcharan\"}.\n" + json.dumps(words))
    try:
        for reply in ask(prompt):
            try:
                data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
                for word in words:
                    value = str(data.get(word, "")).strip()
                    if re.fullmatch(r"[\u0900-\u097F\u200c\u200d -]+", value):
                        LEARNED[word.lower()] = value
                print(f"🔤 AI se {len(words)} me se {sum(w.lower() in LEARNED for w in words)} shabd mile")
                return
            except (ValueError, AttributeError):
                continue
    except Exception as e:  # noqa: BLE001
        print("🔤 AI uchcharan nahi mila:", type(e).__name__)


def to_spoken(text):
    unknown = []

    def change(match):
        word = match.group()
        if word.lower() in WORDS:
            return WORDS[word.lower()]
        if word.lower() in LEARNED:
            return LEARNED[word.lower()]
        if word.isalpha() and word.isupper() and 2 <= len(word) <= 4:   # BJP -> बी जे पी
            return " ".join(LETTERS[c] for c in word)
        unknown.append(word)
        return word

    result = _WORD.sub(change, text)
    if unknown:
        print("🔤 Suchi me nahi:", ", ".join(sorted(set(unknown))[:30]))
    return result

"""Awaaz ke liye English shabd Devanagari me badalta hai (captions/title par asar nahi).
Koi shabd galat bole to WORDS me ek line jodein: "english": "हिंदी उच्चारण"."""
import re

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


def to_spoken(text):
    unknown = []

    def change(match):
        word = match.group()
        if word.lower() in WORDS:
            return WORDS[word.lower()]
        if word.isalpha() and word.isupper() and 2 <= len(word) <= 4:   # BJP -> बी जे पी
            return " ".join(LETTERS[c] for c in word)
        unknown.append(word)
        return word

    result = _WORD.sub(change, text)
    if unknown:
        print("🔤 Suchi me nahi:", ", ".join(sorted(set(unknown))[:30]))
    return result

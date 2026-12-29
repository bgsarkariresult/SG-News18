# SG-News18 (SG News18 ऑटो न्यूज़ वीडियो बॉट)

न्यूज़ आर्टिकल का लिंक देने पर हिंदी न्यूज़ वीडियो (YouTube) और रील (YouTube + Instagram/Facebook, Buffer से) बनाता है। सब GitHub Actions पर चलता है। आर्टिकल की साइट: `bgnewswab.github.io/sgnewswab`

## Workflows (`.github/workflows/`)

| Workflow | कब चलता है | क्या करता है |
|---|---|---|
| `news-bot.yml` (SG News18 - Auto Video Bot) | हाथ से (`article_url`) या हर 5 मिनट का cron जो Telegram में आया लिंक उठाता है (GitHub cron अक्सर लेट) | `news_bot.py`: लंबा न्यूज़ वीडियो + थंबनेल → YouTube |
| `reels-bot.yml` (SG News18 - Reels Maker) | सिर्फ़ `workflow_dispatch` (`article_url`); रिपो में कोई cron नहीं, तो ऑटो ट्रिगर बाहर से होता है या हाथ से | `reels_maker.py`: रील → YouTube + Buffer |
| `title-doctor.yml` (Title Doctor) | दिन में 4 बार / हाथ से | `title_doctor.py`: नया title जब 1 घंटे पर 50 से कम, 24 घंटे पर 100 से कम, 48 घंटे पर 200 से कम views हों (72 घंटे तक 3 बार; 7-14 दिन पुराने, 200 से कम views वालों को सिर्फ़ रविवार को चौथी बार); आख़िरी बदलाव के 48 घंटे बाद रिपोर्ट |
| `pages-deploy.yml` | push / हाथ से | GitHub Pages (`index.html`, `sitemap.xml`) |

## फ़ाइलें

| फ़ाइल | काम |
|---|---|
| `news_bot.py` | मुख्य बॉट: आर्टिकल पढ़ना, AI स्क्रिप्ट, आवाज़, वीडियो, YouTube upload |
| `long_video_editing.py` | लंबे वीडियो की एडिटिंग |
| `thumbnail_maker.py` | थंबनेल (3 डिज़ाइन बारी-बारी, क्रम `.thumb_index` में); प्रेज़ेंटर फ़ोटो `assets/sg-news18-presenter.png` |
| `reels_maker.py`, `reel_editing.py` | रील: स्क्रिप्ट, फ़ोटो (DuckDuckGo), आवाज़, captions, ब्लर वेबसाइट बैकग्राउंड |
| `buffer_publisher.py` | रील को GitHub Release में डालकर Buffer से Instagram/Facebook पर भेजता है (आख़िरी 20 releases रखता है) |
| `kokoro_voice.py` | मुख्य आवाज़ (Kokoro), backup Edge TTS |
| `telegram_check.py` | Telegram से लिंक लेना; offset `.telegram_offset` में |

## Title Doctor

- डिफ़ॉल्ट **auto**: title अपने आप बदलता है। सिर्फ़ सुझाव चाहिए तो Settings → Secrets and variables → Actions → Variables में `TITLE_DOCTOR_MODE` = `dry`।
- `YT_TOKEN_JSON` में `youtube` scope चाहिए। न हो तो PC पर `get_token.py` चलाकर नया token बनाएँ।
- सिर्फ़ title बदलता है (Shorts और long दोनों)। रिकॉर्ड `title_state.json` में।

## AI और आवाज़

स्क्रिप्ट: Gemini (3 keys, मॉडल क्रम `GEMINI_MODELS`: `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3.6-flash`) → Groq backup। आवाज़: Kokoro → Edge TTS।

## Secrets (सिर्फ़ नाम)

`GEMINI_API_KEY_1/2/3`, `GROQ_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `YT_CLIENT_SECRETS_JSON`, `YT_TOKEN_JSON`, `BUFFER_ACCESS_TOKEN` (रील), `SG_NEWS18_PRESENTER_URL` (वैकल्पिक)

`README_SETUP.md` पुराना सेटअप-गाइड है; उसमें `YT_*_B64` नाम लिखे हैं, पर workflow अब `YT_CLIENT_SECRETS_JSON` / `YT_TOKEN_JSON` (raw JSON) इस्तेमाल करता है।

## समस्या आए तो

- `invalid_grant`: YouTube token एक्सपायर; नया `YT_TOKEN_JSON` बनाएँ (OAuth ऐप "Testing" में हो तो 7 दिन में एक्सपायर होता है)।
- Gemini `503` / `429`: व्यस्त या quota ख़त्म; Groq पर चला जाता है।
- रन हरा दिखे तब भी Telegram देखें।

## काम का इतिहास

- 2026-12-22: README लिखा (कोड पढ़कर)। रिपो में अभी कोई ऑटो-शेड्यूल/स्लॉट सिस्टम नहीं है।
- 2026-12-22: `static.yml` हटाई। वह "Sync Dashboard" नाम से हर 5 मिनट `sync.py` चलाती थी, जो इस रिपो में नहीं है, इसलिए हर रन फेल होता था। Pages deploy `pages-deploy.yml` से होती है।
- 2026-12-24: Title Doctor जोड़ा (`title_doctor.py`, `title-doctor.yml`, `get_token.py`), डिफ़ॉल्ट dry run।
- 2026-12-24: Title Doctor में Gemini client पहले ही बंद हो जाने वाली गड़बड़ी (`RuntimeError`) ठीक की।
- 2026-12-24: Title Doctor अब डिफ़ॉल्ट रूप से auto; record BG Automation dashboard में दिखता है।
- 2026-12-24: Title Doctor में Gemini के बाद Groq backup जोड़ा।
- 2026-12-24: Gemini मॉडल का नया क्रम: `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3.6-flash`। एक मॉडल सारी keys पर आज़माया जाता है, फिर अगला। workflow में `GEMINI_MODELS` से क्रम बदल सकते हैं। नकली API जवाब से जाँचा; असली रन पर जाँच बाकी।
- 2026-12-24: Title Doctor का नया नियम: 1 घंटा/50, 24 घंटे/100, 48 घंटे/200; 3 बार तक; नए और बदले title में colon के दोनों तरफ़ space। नकली डेटा से जाँचा।
- 2026-12-25: Title Doctor अब दिन में 4 बार चलता है (IST 05:53, 11:53, 17:53, 23:53)।
- 2026-12-25: Kokoro आवाज़ सुधारी: गति 1.25 से 1.1, EQ + de-esser, और `spoken_words.py` से English शब्द देवनागरी में बोले जाते हैं (captions/title वैसे ही)। कोई शब्द गलत बोले तो उसी फ़ाइल की सूची में जोड़ें।
- 2026-12-26: रील और लंबे वीडियो की editing: पहले 2.5 सेकंड title वाला hook, photo बदलने पर click आवाज़, captions का नया style (गहरा box, लाल highlight)। सब `reel_editing.py` में।
- 2026-12-27: रोज़ YouTube token जाँच जोड़ी (`yt-check.yml`)।
- 2026-12-27: Title Doctor में 7 दिन वाली जाँच जोड़ी (200 से कम views)। हर नए public वीडियो पर सवाल वाला comment (`ai-agent` रेपो का `comment_bot.py`, इसी workflow में; बंद करने को repo variable `COMMENT_BOT` = `off`)। comment तभी चलेगा जब token में `youtube.force-ssl` हो (`get_token.py` से नया token)। नकली डेटा से टेस्ट; असली रन पर जाँच बाकी।
- 2026-12-27: Title Doctor का 7 दिन वाला बदलाव अब सिर्फ़ रविवार (IST) को; 1, 24, 48 घंटे वाले पहले जैसे। नकली तारीखों से टेस्ट।
- 2026-12-29: Title Doctor अब "Test & Compare" वाले वीडियो को छोड़कर आगे बढ़ता है (पहले पूरा रन fail होता था)।
- 2026-12-29: आवाज़ की सूची में "News18" जोड़ा।
- 2026-12-29: आवाज़ की सूची में और आम शब्द जोड़े (Flipkart, Laptop, Discount आदि)।
- 2026-12-29: सूची से बाहर के English शब्दों का देवनागरी उच्चारण अब AI से लिया जाता है (सिर्फ़ आवाज़ में; captions/title वैसे ही)।

<div align="center">

<img src="tizen/icon.png" alt="Hushscreen icon" width="112">

# Hushscreen

**The quiet home screen for Samsung TVs.**<br>
<span dir="rtl">המסך השקט של הבית.</span>

<p>
  <a href="https://github.com/alonsa-93/hushscreen/actions/workflows/ci.yml"><img src="https://github.com/alonsa-93/hushscreen/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/License-MIT-blue" alt="License: MIT">
  <img src="https://img.shields.io/badge/Samsung-Tizen%203%2B-1428A0?logo=samsung&logoColor=white" alt="Samsung Tizen 3+">
  <img src="https://img.shields.io/badge/root-not%20needed-0d7f76" alt="No root">
  <img src="https://img.shields.io/badge/photos-stay%20at%20home-2ea44f" alt="Photos stay at home">
</p>

<a href="media/hushscreen.mp4"><img src="media/hero.gif" alt="The stock home screen fills with ads, collapses into a dot, and Hushscreen opens: the time, today's weather and your apps over a calm landscape" width="88%"></a>

<b>▶ <a href="media/hushscreen.mp4">Watch the 37-second film, with sound</a></b> · <span dir="rtl"><a href="media/hushscreen.mp4">לסרטון המלא, עם קול</a></span>

</div>

---

## Before and after

| The home screen you got | The home screen you choose |
|:---:|:---:|
| <img src="media/before.jpg" alt="Illustration: a TV home screen full of ad tiles and pop-ups" width="100%"> | <img src="media/after.jpg" alt="Hushscreen: clock, weather line and app shelf over a dusk landscape" width="100%"> |
| Banners, pop-ups, rows of "recommended for you" *(illustration)* | Your photos, the time, today's weather and your apps. Nothing else |

## A day with Hushscreen

| ☀️ 07:20 · Morning | 🌆 18:50 · Evening |
|:---:|:---:|
| <img src="media/day-morning.jpg" alt="Morning: the clock at 07:20 over a blue landscape" width="100%"> | <img src="media/day-evening.jpg" alt="The home screen in the evening, with the weather line in Hebrew" width="100%"> |
| First power-on of the day: the volume goes back to the level you picked *(optional)* | The time, today's weather and your apps. Home on the remote brings it back |
| **🖼️ 20:10 · Nobody's watching** | **🌙 22:30 · Bedtime** |
| <img src="media/day-frame.jpg" alt="Photo frame mode: a sunset over the sea with a small clock" width="100%"> | <img src="media/day-bedtime.jpg" alt="Bedtime: a crescent moon and 'time for bed' in Hebrew" width="100%"> |
| After five idle minutes the TV becomes a photo frame, with only the clock | A good-night message at the time you set, then the TV turns itself off *(optional)* |

<sub>Every screen above is the real app, rendered in a browser at 2x. The landscapes are demo pictures drawn for this page.</sub>

---

<div dir="rtl">

## 📖 בעברית

**Hushscreen** היא אפליקציה לטלוויזיות Samsung (מערכת Tizen) שמחליפה את מסך הבית. במקום באנרים והמלצות שלא ביקשתם, מופיעות התמונות שלכם, השעה, מזג האוויר של היום ומדף עם האפליקציות שבחרתם. בלי root, בלי פרצות, והכול הפיך: מוחקים את האפליקציה והטלוויזיה חוזרת להיות בדיוק כמו שהייתה.

### ✨ מה היא עושה

- 🏠 **עולה עם הטלוויזיה**: שנייה אחרי ההדלקה היא בחזית, וכפתור הבית בשלט מחזיר אליה. היא לא מושכת אתכם החוצה מאפליקציה שפתחתם, מהכבלים או מ-HDMI
- 🖼️ **מסגרת תמונות**: תיקיית תמונות מהמחשב נארזת לתוך האפליקציה. אחרי חמש דקות בלי לחיצה המסך הופך למסגרת, רק תמונה ושעון
- 🌤️ **מזג האוויר של היום**: שורה אחת מתחת לתאריך עם השמיים, הטמפרטורות והסיכוי לגשם, בעברית מימין לשמאל
- 📺 **מדף אפליקציות**: נטפליקס, יוטיוב וכל אפליקציה שמותקנת בטלוויזיה, בסדר שלכם
- 🌙 **שעת שינה**: הודעת לילה טוב בשעה שקבעתם, ואם תרצו, גם כיבוי של הטלוויזיה כמה שניות אחריה. רק טלוויזיה שדלקה בשעת השינה נכבית: מי שמדליק אותה מאוחר יותר באותו ערב רואה את ההודעה, והיא נשארת דולקת
- 🔊 **עוצמת בוקר**: בהדלקה הראשונה של הבוקר העוצמה חוזרת לרמה שבחרתם. טלוויזיה שכבר דולקת לא משתנה, גם לא באמצע סרט
- 💻 **מתזמן במחשב (רשות)**: משימות של Windows שמביאות את Hushscreen לחזית כשהטלוויזיה נדלקת, ומדליקות אותה בבוקר

### 🔒 בלי root. בלי פרצות. הכול הפיך.

האפליקציה מותקנת בדרך הרשמית של Samsung למפתחים (Developer Mode ותעודה שלכם), ולא נוגעת במערכת של הטלוויזיה. התמונות נארזות במחשב שלכם ונשמרות רק בטלוויזיה, בלי ענן, בלי חשבונות ובלי מעקב. בזמן הבנייה נמחקים מהן נתוני המיקום, המצלמה והתאריך, בלי לדחוס אותן מחדש. מחוץ לבית היא פונה רק לשירות מזג האוויר, לפי הקואורדינטות של העיר.

### 🚀 שלושה צעדים

1. **בטלוויזיה**: אפליקציות, מקישים 1 2 3 4 5, מפעילים Developer mode עם כתובת המחשב, ומפעילים מחדש
2. **במחשב**: מעתיקים את `config.example.properties` לקובץ `config.properties` וממלאים תיקיית תמונות, עיר ושעת שינה
3. **בונים ומתקינים**: `python tizen/build.py --sign <profile>` ואחריו `python tizen/install.py <TV IP>`. בפעם הראשונה לוחצים "אפשר" בטלוויזיה

</div>

---

## 🌍 In English

**Hushscreen** is an app for Samsung Smart TVs (Tizen) that takes over the home screen. Instead of banners and recommendations you never asked for, you get your photos, the time, today's weather and a shelf of the apps you chose. No root, no exploits, and it all comes undone: uninstall it and the TV is exactly as it was.

| | |
|---|---|
| 🏠 **Comes up with the TV** | in front a second after power-on, and Home on the remote brings it back. It never pulls you out of an app, a cable box or HDMI you opened yourself |
| 🖼️ **Photo frame** | a folder of photos is packed into the app; after five idle minutes the screen becomes a frame: the picture and a small clock |
| 🌤️ **Today's weather** | one line under the date: the sky, low and high, chance of rain. A Hebrew label puts the whole line in Hebrew, right to left |
| 📺 **App shelf** | Netflix, YouTube and any app installed on the TV, in your order |
| 🌙 **Bedtime** | a good-night message at the time you set and, if you want, the TV turns itself off a few seconds later. Only a TV that was on at bedtime: turn it on later that evening and it shows the message and stays on |
| 🔊 **Morning volume** | on the first power-on of the morning, the volume goes back to the level you picked. A TV that is already on is left alone, film included |
| 💻 **PC scheduler (optional)** | Windows tasks that bring Hushscreen to the front whenever the TV comes on, and turn the TV on in the morning |

### ⚡ Quick start

You need Python 3 and [Tizen Studio](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/installing-tv-sdk.html) with a Samsung certificate profile (the TV only installs signed apps).

```bash
# 1. On the TV: Apps, type 1 2 3 4 5, turn Developer mode on with this computer's IP, restart the TV.
# 2. Your settings (photos folder, city, bedtime...):
cp config.example.properties config.properties   # or just build: the first build makes it and stops
# 3. Build, sign and install:
python tizen/build.py --sign <your-profile>
python tizen/install.py <TV IP>          # the first time, choose Allow on the TV
```

No TV at hand? `python tizen/build.py --preview`, then open `out/tizen/index.html` in a browser.

<details>
<summary><b>Optional: the PC scheduler (Windows)</b></summary>

```powershell
pip install websocket-client
copy scheduler\tv.example.ini scheduler\tv.ini      # the TV's IP (and its MAC, for the morning)
python scheduler\tv.py pair                         # once: choose Allow on the TV
powershell -ExecutionPolicy Bypass -File scheduler\setup-tasks.ps1 -Morning 06:45
```

The pairing token, the TV's certificate fingerprint and the log live in `%LOCALAPPDATA%\Hushscreen\` (`~/.hushscreen` elsewhere), never in the repo. The TV's certificate is remembered on first use; if it ever changes, `tv.py` stops before sending the token and asks you to run `pair` again. After the PC wakes from sleep, the watcher waits for real readings before it opens anything, so it never jumps over what you are watching.

</details>

## 🧩 How it works

```mermaid
flowchart LR
  subgraph PC["💻 Your computer"]
    CFG["config.properties<br/>+ your photos"] --> BUILD["tizen/build.py<br/>packs and signs"]
  end
  BUILD -- "Hushscreen-tizen.wgt" --> INSTALL["tizen/install.py<br/>SDB over your Wi-Fi"]
  INSTALL --> APP
  subgraph TV["📺 Samsung TV"]
    APP["Hushscreen<br/>(ES5 web app)"] <--> LOCAL["TV's own local API<br/>on? which app is in front?"]
  end
  APP -- "weather only" --> METEO["🌤️ Open-Meteo"]
```

- **`web/`** is the app itself: plain ES5 JavaScript, HTML and CSS, so it runs on the older Chromium of 2017+ TVs.
- **`tools/webapp.py`** reads `config.properties`, checks every value, and packs the photos, fonts, icons and translations next to the code.
- **`tizen/build.py`** makes `Hushscreen-tizen.wgt` and signs it with Tizen Studio; **`tizen/install.py`** installs and opens it over SDB (port 26101), with Python only.
- **On the TV**, Hushscreen asks the TV's own local server (port 8001) whether it is on and which app is in front, and uses the TV's own APIs for bedtime and the volume.

## ✅ Tested

```bash
for t in tests/Web*.js; do node "$t"; done            # 12 unit suites (Node)
python tests/web_frame_test.py                        # 24 scenarios: the real app in headless Chrome, against a simulated TV
python -m unittest discover -s tests -p "test_*.py"   # 30 tests: the build, the PC watcher, the installer
```

The browser scenarios run the real app against a stand-in TV: power-on, the Home button, Live TV, HDMI-CEC and TV Plus, bedtime (also a TV turned on after it), midnight, a frozen night, a server that stops answering. The Python tests cover the photo-metadata stripping, config checks, the watcher after the PC sleeps, and certificate pinning. CI runs all of it on every push.

## 🔐 Privacy

On the internet, Hushscreen asks only for the weather (Open-Meteo, by the city's coordinates, over HTTPS; only Tizen 2 and 3 TVs fall back to plain HTTP). Everything else is off until you turn it on: movie and show picks (TMDB with your own key, or TVmaze), crypto prices, and Trakt, Watchmode or RPDB with your own account or key. No analytics, no accounts.

Photos are packed into the app on your computer, and the build strips their location, camera and date data (EXIF, XMP, IPTC, comments, the extra images phones hide inside), keeping only the orientation and colour profile, without re-compressing a pixel. `config.properties` and `scheduler/tv.ini` stay out of Git, and the pairing token lives outside the repo.

## 📄 License

MIT. See [LICENSE](LICENSE), which also carries the notice of the code Hushscreen builds on. The Inter font ([SIL OFL](assets/fonts/OFL.txt)) and Material Symbols ([Apache 2.0](assets/symbols/LICENSE-material-symbols.txt)) keep their own licences.

<div align="center">

<img src="tizen/icon.png" alt="Framely" width="128">

# Framely

### Your Samsung TV, calm and yours.
<p dir="rtl"><b>מסך הבית של הטלוויזיה הופך למסגרת תמונות שקטה, עם שעון, מזג אוויר והאפליקציות שלך.</b></p>
<p dir="ltr">A home screen for Samsung Smart TVs (Tizen): your photos, the time, today's weather and your apps. It comes up when the TV turns on, says good night at bedtime, and stays out of the way the rest of the time.</p>

<p>
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License: MIT">
  <img src="https://img.shields.io/badge/Samsung-Tizen%203%2B-1428A0?style=for-the-badge&logo=samsung&logoColor=white" alt="Samsung Tizen 3+">
  <img src="https://img.shields.io/badge/Photos-stay%20at%20home-2ea44f?style=for-the-badge" alt="Photos stay at home">
  <img src="https://img.shields.io/badge/Root-not%20needed-0d7f76?style=for-the-badge" alt="No root">
  <a href="https://github.com/alonsa-93/framely/actions/workflows/ci.yml"><img src="https://github.com/alonsa-93/framely/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
</p>

<img src="media/home.jpg" alt="Framely on a TV: the time, today's weather, and the app shelf over a landscape photo" width="90%"><br>
<sub>Demo photos drawn for this page. No real data.</sub>

▶️ <a href="media/framely.mp4">A 40-second tour (video)</a>

</div>

---

<div dir="rtl">

## 📖 בעברית

**Framely** היא אפליקציה לטלוויזיות Samsung (מערכת Tizen) שמחליפה את מסך הבית: התמונות שלכם מתחלפות ברקע, ומעליהן השעון, התאריך, שורת מזג אוויר של היום ומדף עם האפליקציות שבחרתם. בלי root, בלי פרצות, והכול הפיך: מוחקים את האפליקציה והטלוויזיה חוזרת להיות כמו שהייתה.

- 🖼️ **מסגרת תמונות**: תיקיית תמונות מהמחשב נארזת לתוך האפליקציה, והתמונות מתחלפות ברקע. אחרי חמש דקות בלי לחיצה, המסך הופך למסגרת תמונות עם שעון בלבד
- 🌤️ **שורת מזג אוויר**: מתחת לתאריך מופיעה תחזית היום, הטמפרטורות והסיכוי לגשם. כותרת בעברית מציגה את השורה כולה בעברית, מימין לשמאל
- 📺 **מדף אפליקציות**: נטפליקס, יוטיוב וכל אפליקציה אחרת שמותקנת בטלוויזיה, בסדר שבחרתם
- 🏠 **עולה עם הטלוויזיה**: שנייה אחרי ההדלקה Framely בחזית. כפתור הבית מחזיר אליה, אבל היא לא מושכת אתכם החוצה מאפליקציה שפתחתם, גם לא מכפתור נטפליקס שבשלט
- 🌙 **שעת שינה**: בשעה שקבעתם מופיעה הודעה (למשל "זה הזמן ללכת לישון"), ואחרי כמה שניות הטלוויזיה נכבית. רק אם היא דולקת: טלוויזיה כבויה לא תידלק בטעות
- 🔊 **עוצמת בוקר**: בהדלקה הראשונה של הבוקר העוצמה נקבעת פעם אחת לערך שבחרתם
- 💻 **מתזמן במחשב (רשות)**: משימות של Windows שפותחות את Framely כשהטלוויזיה נדלקת, ומדליקות אותה בבוקר
- 🔒 **פרטיות**: התמונות נארזות במחשב שלכם ונשמרות רק בטלוויזיה. הכלי `tools/tv_photos.py` מוחק מהן את נתוני ה-EXIF (מיקום, תאריך, מצלמה). ההגדרות האישיות והתמונות לא נכנסות ל-Git
- ✅ **בדיקות**: 11 קבוצות בדיקה ב-Node, ועוד 11 תרחישים שרצים בדפדפן מול טלוויזיה מדומה: הדלקה, כפתור הבית, שעת שינה, חצות, ושרת שלא עונה

### 🚀 התחלה מהירה

1. **מתקינים** את Tizen Studio ויוצרים בו פרופיל תעודה של Samsung
2. **בטלוויזיה**: אפליקציות, מקישים 1 2 3 4 5, מפעילים Developer mode עם כתובת המחשב, ומפעילים מחדש
3. **מעתיקים** את `config.example.properties` לקובץ `config.properties` וממלאים: תיקיית תמונות, עיר, שעת שינה
4. **בונים וחותמים**: `python tizen/build.py --sign <profile>`
5. **מתקינים**: `python tizen/install.py <TV IP>`, ובפעם הראשונה לוחצים "אפשר" בטלוויזיה
6. **רשות**: מעתיקים את `scheduler/tv.example.ini` לקובץ `tv.ini`, ומריצים את `scheduler/setup-tasks.ps1`

### 📸 צילומי מסך

| שורת מזג אוויר בעברית | שעת שינה |
|---|---|
| ![מסך הבית עם שורת מזג אוויר בעברית](media/home-he.jpg) | ![הודעת שעת שינה](media/bedtime.jpg) |

</div>

## 🌍 In English

**Framely** is an app for Samsung Smart TVs (Tizen) that takes over the home screen: your photos fade in the background, with the time, the date, a line of today's weather and a shelf of the apps you chose on top. No root, no exploits, and it all comes undone: uninstall it and the TV is as it was.

| | |
|---|---|
| 🖼️ **Photo frame** | a folder of photos is packed into the app; after five idle minutes the screen becomes a photo frame with only the clock |
| 🌤️ **Today's weather** | the day's sky, low and high and chance of rain under the date; a Hebrew label puts the whole line in Hebrew, right to left |
| 📺 **App shelf** | Netflix, YouTube and any app installed on the TV, in your order |
| 🏠 **Comes up with the TV** | in front a second after power-on; Home brings it back, but it never pulls you out of an app you opened, the remote's Netflix button included |
| 🌙 **Bedtime** | at the time you set, a message ("time for bed"), then the TV turns off a few seconds later, only if it's on |
| 🔊 **Morning volume** | set once, on the first power-on of the morning |
| 💻 **PC scheduler (optional)** | Windows tasks that open Framely whenever the TV comes on, and turn it on in the morning |
| 🔒 **Private** | photos are packed on your computer and live only on the TV; `tools/tv_photos.py` strips their EXIF; your settings and photos are kept out of Git |
| ✅ **Tested** | 11 Node test suites, plus 11 scenarios in a headless browser against a simulated TV |

## 📸 Screenshots

| Photo frame (after 5 idle minutes) | Bedtime |
|---|---|
| ![Photo frame mode](media/photo-frame.jpg) | ![Bedtime message](media/bedtime.jpg) |

## ⚡ Quick start

You need Python 3, and [Tizen Studio](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/installing-tv-sdk.html) with a Samsung certificate profile (the TV only installs signed apps).

```bash
# 1. On the TV: Apps, type 1 2 3 4 5, turn Developer mode on with this computer's IP, restart the TV.
# 2. Your settings (photos folder, city, bedtime...):
cp config.example.properties config.properties
# 3. Build, sign and install:
python tizen/build.py --sign <your-profile>
python tizen/install.py <TV IP>          # the first time, choose Allow on the TV
```

Optional, on a Windows PC that stays on:

```powershell
copy scheduler\tv.example.ini scheduler\tv.ini   # then fill in the TV's IP (and MAC for the morning)
powershell -ExecutionPolicy Bypass -File scheduler\setup-tasks.ps1 -Morning 06:45
```

To look at it without a TV: `python tizen/build.py --preview`, then open `out/tizen/index.html` in a browser.

## 🧩 How it works

- **`web/`** is the app itself: plain ES5 JavaScript, HTML and CSS, so it runs on the older Chromium in 2017+ TVs.
- **`tools/webapp.py`** reads `config.properties`, checks it, and packs the photos, fonts, icons and translations next to the code.
- **`tizen/build.py`** makes `Framely-tizen.wgt` and signs it with Tizen Studio; **`tizen/install.py`** talks to the TV over SDB (port 26101) to install and open it.
- **On the TV**, Framely asks the TV's own local server (port 8001) whether it is on and which app is in front, and uses the remote-control channel on the TV itself for bedtime and the volume.
- **`scheduler/tv.py`** is the optional PC side: it watches the TV and brings Framely to the front when the TV comes on.

## 🛠️ Development

```bash
for t in tests/Web*.js; do node "$t"; done   # unit tests
python tests/web_frame_test.py               # browser scenarios (Chrome or Edge, headless)
```

## 🔐 Privacy

On the internet, Framely asks only for the weather (Open-Meteo, by the city's coordinates). The rest is off until you turn it on: movie and show picks (TMDB with your own key, or TVmaze), crypto prices (`show_crypto`), and Trakt, Watchmode or RPDB with your own account or key. There are no analytics and no accounts. Photos are packed into the app on your computer, and `config.properties`, `scheduler/tv.ini` and the pairing token are in `.gitignore`. Inside your home, the app only talks to the TV it runs on.

## 📄 License

MIT. See [LICENSE](LICENSE), which also carries the notice of the code Framely builds on. The Inter font ([SIL OFL](assets/fonts/OFL.txt)) and Material Symbols ([Apache 2.0](assets/symbols/LICENSE-material-symbols.txt)) keep their own licences.

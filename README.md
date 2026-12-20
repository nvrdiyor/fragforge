<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="assets/logo/fragforge-logo-light.png">
    <img src="assets/logo/fragforge-logo.png" width="420" alt="FragForge logo: an angular letter F with a crosshair">
  </picture>
</p>

<p align="center"><b>PLAY. FRAG. CREATE.</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.2.53-7957FF" alt="Version 1.2.53">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-222B3D" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Windows%2011-10131D?logo=windows&logoColor=55E6FF" alt="Windows 11">
  <img src="https://img.shields.io/badge/100%25-local-55E6FF" alt="100% local">
  <img src="https://img.shields.io/badge/UI-O%CA%BBzbekcha-7957FF" alt="Uzbek interface">
</p>

<p align="center">
  <a href="#ozbekcha"><b>Oʻzbekcha</b></a> ·
  <a href="#english"><b>English</b></a> ·
  <a href="#credits-and-license">Credits &amp; license</a>
</p>

---

<a id="ozbekcha"></a>

## Oʻzbekcha

**FragForge** — gaming kontent yaratuvchilar uchun bepul Windows 11 dasturi. U YouTube, Twitch
yoki Kick VODlaringizdan (yoki kompyuteringizdagi istalgan video fayldan) eng zoʻr lahzalarni
topadi va ularni YouTube Shorts, TikTok va Instagram Reels uchun tayyor 9:16 kliplarga
aylantiradi. Hammasi **oʻz kompyuteringizda** ishlaydi: obuna yoʻq, pullik API yoʻq, bulut yoʻq.

FragForge ochiq kodli [SharkyClips](https://github.com/utkualsir/sharkyclips) (MIT litsenziyasi)
loyihasi asosida qurilgan va PUBG hamda Counter-Strike 2 uchun moslashtirilgan.

### Nimalar qiladi?

- **PUBG: Battlegrounds (Steam):** ekran markazidagi “YOU KILLED / YOU KNOCKED OUT” xabaridan
  kill, nokdaun, headshot va multikillarni; “WINNER WINNER CHICKEN DINNER” ekranidan gʻalabani topadi.
- **Counter-Strike 2:** kill feeddagi **qizil ramkali** qatorlardan (ular doim sizga tegishli)
  oʻz killaringiz va oʻlimlaringizni, raund taymeridan 2K–4K va **ace**ni topadi.
  **Clutch** HUDdan tekshirib boʻlmaydi, shuning uchun u har doim faqat taxmin sifatida koʻrsatiladi.
- **Boshqa oʻyinlar:** umumiy AI tahlili — ovoz balandligi, kulgi, hayajonli soʻzlar, chat
  portlashlari. (Delta Force va League of Legends uchun SharkyClipsʼning HUD oʻqishi ham saqlangan.)
- **Tasdiqlangan va taxminiy natijalar ajratiladi:** oʻyin ekranida koʻrilgan hodisa
  **✓** belgisi bilan, AI taxmini esa ishonch foizi bilan (masalan **~35%**) va chiziqli ramkada
  koʻrsatiladi. Oddiy ovoz choʻqqisi hech qachon tasdiqlangan kill deb koʻrsatilmaydi.
- Kesish, subtitrlar, soʻkinishlarni “bip”lash, sarlavha va heshteglar, 9:16 render (NVENC yoki CPU),
  YouTube / TikTok / Instagramga joylash — SharkyClipsʼdagi barcha imkoniyatlar saqlangan.
- Interfeys toʻliq **oʻzbek tilida** (lotin yozuvi). Sozlamalarda boshqa 7 tilni ham tanlash mumkin.

### Muhim: aniqlik haqida

PUBG va CS2 aniqlash kodi hozircha faqat **sunʼiy kadrlar va unit-testlarda** tekshirilgan.
Haqiqiy oʻyin videolarida sinovdan oʻtkazilmagan, shuning uchun HUD ramkalarini sozlash kerak
boʻlishi mumkin: loyihada **Oʻyin → HUD ramkalari** sahifasida istalgan kadrni oʻqib koʻring va
ramkalarni tuzating. Yaxshiroq natija uchun **Sozlamalar → Oʻyindagi nikingiz** boʻlimiga
PUBG / CS2 nikingizni yozing.

### Talablar

- Windows 11 yoki 10 (64-bit), **16 GB RAM** tavsiya etiladi (kamida 8 GB), ~12 GB boʻsh joy.
- NVIDIA GTX / RTX videokarta tavsiya etiladi; yoʻq boʻlsa, hammasi **CPU**da ishlaydi (sekinroq).
  - GTX 16xx (masalan 1650, 1660): nutqni tanish GPUʼda float16 / int8 rejimida.
  - GTX 10xx (masalan 1050 Ti, 1060): bu kartalarda tez FP16 yoʻq, shuning uchun FragForge
    oʻzi int8 rejimini tanlaydi.
  - 8 GB dan kam VRAM boʻlsa, mahalliy AI kichik model (qwen3.5:4b) bilan ishlaydi.
- Internet faqat oʻrnatish, modellarni bir marta yuklab olish va siz tanlagan videoni yuklab olish uchun kerak.

### Oʻrnatish (Windows)

1. Ushbu repozitoriyni ZIP qilib yuklab oling (yoki `git clone`) va papkani oching.
2. **`install.bat`** faylini ikki marta bosing. Windows ogohlantirsa, **Run** / **More info → Run anyway** ni tanlang.
3. Oʻrnatuvchi nimalarni oʻrnatishini koʻrsatadi (Python, FFmpeg, Git, Deno, Ollama, Python paketlari
   va AI modellari, koʻpi bilan ~12 GB). Bor narsalar qayta ishlatiladi. Boshlash uchun **Enter** ni bosing.
4. Tugagach, ish stolidagi **FragForge** belgisini ikki marta bosing. Dastur brauzeringizda ochiladi
   (`http://127.0.0.1:8000`). Soat yonidagi FragForge belgisi uni qayta ochadi yoki yopadi.

Bitta faylli oʻrnatuvchi (`FragForge-Setup.bat`) `python installer/build_release.py` bilan
yaratiladi; u kodni GitHubʼdagi `nvrdiyor/fragforge` repozitoriyasidan (`main` branch)
yuklab oladi.

### Foydalanish

1. **Yangi loyiha:** YouTube / Twitch / Kick havolasini qoʻying yoki video faylni tanlang.
   Faqat oʻzingizning yoki ishlatishga ruxsatingiz bor videolardan foydalaning: FragForge
   YouTube cheklovlarini (yopiq, yoshga cheklangan, pullik videolar) chetlab oʻtmaydi.
2. Rejim: **Gaming**. Oʻyin oʻzi aniqlanadi; kerak boʻlsa roʻyxatdan **PUBG** yoki
   **Counter-Strike 2** ni tanlang.
3. Tahlil tugagach, kliplar ballari va sabablari bilan chiqadi (✓ = tasdiqlangan, ~% = taxmin).
4. Klipni koʻrib chiqing, keraklilarini belgilang va **Render** qiling. Tayyor kliplar
   *Yuklanmalar* (Downloads) papkasidagi **FragForge** papkasida boʻladi.

### Yangilash va oʻchirish

- **Yangilash:** Sozlamalar → Yangilanishlar → Yangilanishlarni tekshirish.
- **Oʻchirish:** Windows Sozlamalari → Ilovalar → **FragForge** → Oʻchirish, yoki
  `installer\windows\uninstall.bat`. Loyihalaringiz va sozlamalaringiz oʻchirishdan oldin soʻraladi.

---

<a id="english"></a>

## English

**FragForge** is a free Windows 11 app for gaming content creators. It finds the best moments in
your YouTube, Twitch or Kick VODs (or any local video file) and turns them into ready-to-post 9:16
clips for YouTube Shorts, TikTok and Instagram Reels. Everything runs **on your own PC**: no
subscription, no paid API, no cloud.

FragForge is built on the open-source [SharkyClips](https://github.com/utkualsir/sharkyclips)
(MIT license) and adapted for PUBG and Counter-Strike 2.

### What it does

- **PUBG: Battlegrounds (Steam):** kills, knocks, headshots and multikills from the
  “YOU KILLED / YOU KNOCKED OUT” message under the crosshair; the win from the
  “WINNER WINNER CHICKEN DINNER” screen.
- **Counter-Strike 2:** your own kills and deaths from the **red-framed** kill-feed rows (those
  always involve you), 2K–4K and **aces** split by the round timer. A **clutch** can't be checked
  from the HUD, so it is always shown as a guess only.
- **Other games:** general AI highlight detection: loudness, laughter, reaction words, chat
  explosions. (SharkyClips' HUD reading for Delta Force and League of Legends is kept.)
- **Confirmed vs. uncertain:** events seen on the game screen get a **✓**; AI guesses show their
  confidence (e.g. **~35%**) on a dashed chip. A generic audio peak is never shown as a confirmed kill.
- Cutting, subtitles, swear bleeping, titles and hashtags, 9:16 rendering (NVENC or CPU) and
  posting to YouTube / TikTok / Instagram: every SharkyClips feature is kept.
- The interface is fully in **Uzbek** (Latin script) by default; 7 other languages are in Settings.

### Accuracy, honestly

The PUBG and CS2 detectors have so far been tested only on **synthetic frames and unit tests**,
not on real gameplay videos. Expect to adjust the HUD boxes: open **Game → HUD boxes** in a
project, read any frame and move the boxes. For better results add your in-game name in
**Settings → In-game names**.

### Requirements

- Windows 11 or 10 (64-bit), **16 GB RAM** recommended (8 GB minimum), ~12 GB free disk space.
- An NVIDIA GTX / RTX GPU is recommended; without one everything runs on the **CPU** (slower).
  - GTX 16xx (e.g. 1650, 1660): speech-to-text on the GPU in float16 / int8.
  - GTX 10xx (e.g. 1050 Ti, 1060): no fast FP16 on these cards, so FragForge picks int8 by itself.
  - With less than 8 GB VRAM the local AI uses the small model (qwen3.5:4b).
- Internet is only needed to install, to download the models once, and to download a video you choose.

### Install (Windows)

1. Download this repository as a ZIP (or `git clone` it) and open the folder.
2. Double-click **`install.bat`**. If Windows warns you, choose **Run** / **More info → Run anyway**.
3. The installer lists what it will set up (Python, FFmpeg, Git, Deno, Ollama, the Python packages
   and the AI models, ~12 GB at most) and reuses what you already have. Press **Enter** to start.
4. Double-click **FragForge** on your desktop. It opens in your browser (`http://127.0.0.1:8000`);
   the FragForge icon next to the clock opens it again or quits it.

The one-file installer (`FragForge-Setup.bat`) is made with `python installer/build_release.py`;
it downloads the code from `github.com/nvrdiyor/fragforge` (branch `main`).

Developers:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r backend/requirements.txt
python -m pip install -r backend/requirements-nvidia.txt
cd backend
python cli.py doctor --download-models
python cli.py serve
```

Tests: `python -m pytest -q` and `python -m ruff check backend` from the repository root;
UI: `cd frontend && npm run build && node scripts/check-i18n.mjs`.

### Using it

1. **New project:** paste a YouTube / Twitch / Kick link or pick a video file. Only use videos you
   own or may use: FragForge does not get around YouTube's restrictions (private, age-restricted
   or paid videos).
2. Mode: **Gaming**. The game is detected by itself; otherwise pick **PUBG** or **Counter-Strike 2**.
3. After the analysis the clips come with a score and the reasons (✓ = confirmed, ~% = guess).
4. Review, keep the ones you like and **Render**. Finished clips land in *Downloads/FragForge*
   (an existing *Downloads/SharkyClips* folder keeps being used).

More about the features FragForge inherits: [SharkyClips README](docs/SHARKYCLIPS-README.md),
[technical guide](docs/how-it-works.md).

---

## Credits and license

FragForge is a modified version of **SharkyClips** by the SharkyClips contributors
([utkualsir/sharkyclips](https://github.com/utkualsir/sharkyclips)), released under the
[MIT license](LICENSE), whose copyright notice is kept unchanged. FragForge does not claim
ownership of the SharkyClips code; see [NOTICE.md](NOTICE.md) for what was changed.
PUBG: Battlegrounds, Counter-Strike 2 and the other game names are trademarks of their owners;
FragForge is not affiliated with them and ships no game art.

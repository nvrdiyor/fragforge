# FragForge’ga hissa qo‘shish

Loyihani [nvrdiyor](https://github.com/nvrdiyor) yuritadi. Xatolar, o‘zbekcha tarjimalar, o‘yin hodisalarini aniqlash bo‘yicha misollar va pull requestlar qabul qilinadi.

## Xato haqida xabar berish

[Issue oching](https://github.com/nvrdiyor/fragforge/issues/new/choose). FragForge versiyasi, Windows versiyasi, videokarta, bajarilgan qadamlar va kutgan natijangizni yozing. O‘rnatish yoki ochilish xatosi uchun `%LOCALAPPDATA%\Programs\FragForge` papkasidagi `setup.log` yoki `desktop.log` faylidan kerakli satrlarni qo‘shing. Shaxsiy yo‘llar, tokenlar va videolarni olib tashlang. Xavfsizlik muammosi bo‘lsa, [SECURITY.md](SECURITY.md) fayliga qarang.

PUBG va CS2 uchun ekran o‘lchami, HUD masshtabi, interfeys tili va hodisa vaqtini ko‘rsating. Masalan, «02:14 da bitta kill ikki marta sanaldi». Imkon bo‘lsa, shaxsiy ma’lumotsiz sun’iy kadr yordamida xatoni takrorlaydigan test yozing.

## Dasturlash muhiti

Python 3.12 x64, Git, FFmpeg va Node.js 24 kerak. PowerShell’da quyidagi buyruqlarni bajaring.

```powershell
git clone https://github.com/nvrdiyor/fragforge.git
Set-Location fragforge
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
npm --prefix frontend ci
.\.venv\Scripts\python.exe backend/cli.py serve --no-browser
```

Mahalliy sinov uchun `http://127.0.0.1:8000` manzilini oching. Jonli interfeys tahriri uchun boshqa terminalda `npm --prefix frontend run dev` buyrug‘ini bajaring.

## Pull requestdan oldin

```powershell
.\.venv\Scripts\python.exe -m ruff check backend installer
.\.venv\Scripts\python.exe -m pytest -q
npm --prefix frontend run build
node frontend/scripts/check-i18n.mjs
```

- Forkingizda alohida branch oching. Pull requestni [main](https://github.com/nvrdiyor/fragforge/tree/main) uchun yuboring. Nimani o‘zgartirganingizni va qanday tekshirganingizni yozing.
- Interfeys o‘zgarsa, sakkiz tildagi kalitlarni va `frontend/dist` fayllarini yangilang.
- O‘yin qoidalari `backend/sharkyclips/game/` papkasida. Tasdiqlangan hodisalarni taxminlardan ajrating. Sinovlar `backend/tests/test_game_fragforge.py` faylida.
- Windows o‘rnatgichini yig‘ish uchun Inno Setup 6 va .NET Framework kerak. `py -3.12 installer/build_setup_exe.py` buyrug‘idan keyin `installer/dist/FragForge-Setup.exe` faylini sinang. EXE, jurnallar, AI modellari va shaxsiy sozlamalarni Git’ga qo‘shmang.

## License

Contributions to FragForge are distributed under the [MIT License](LICENSE). Keep third-party notices with any code you reuse and document its source in [NOTICE.md](NOTICE.md).

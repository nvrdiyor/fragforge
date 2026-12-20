# NOTICE

FragForge is a modified version of **SharkyClips**
(<https://github.com/utkualsir/sharkyclips>, formerly ClipForge),
Copyright (c) 2026 SharkyClips contributors, licensed under the MIT License.
The original copyright and permission notice is kept in [LICENSE](LICENSE) and applies to
the SharkyClips code that FragForge contains. FragForge does not claim ownership of that code.

## What FragForge changed (from SharkyClips 1.2.52)

- Name, logo, app icon, loading screen, window titles, installers, shortcuts and documentation:
  SharkyClips → FragForge (tagline "PLAY. FRAG. CREATE."). The logo and icon are new artwork made
  for FragForge (`installer/make_icons.py`); the SharkyClips shark logo is not used.
- Uzbek (Latin script) interface and installer messages, Uzbek as the default language.
- PUBG: Battlegrounds and Counter-Strike 2 HUD reading (kill message, kill feed with the red
  "you" frame, round timer, result screens), multikill / ace detection, a possible-clutch guess,
  and a confirmed / uncertain mark with a confidence on every game event.
- Whisper setup for GTX 10xx cards (int8 where FP16 is slow).

Internal names were kept so existing data keeps working: the Python package `sharkyclips`, the
settings folder `~/.sharkyclips`, the `SHARKYCLIPS_*` environment variables and the stored-secret
service name.

Third-party components keep their own licenses (FFmpeg, faster-whisper / CTranslate2, RapidOCR,
yt-dlp, Ollama and the models it downloads, React and the other npm / PyPI packages); see each
package's license.

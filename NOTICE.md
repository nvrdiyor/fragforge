# FragForge

[**nvrdiyor**](https://github.com/nvrdiyor) maintains FragForge and distributes it under the [MIT License](LICENSE).

FragForge includes code from [SharkyClips](https://github.com/utkualsir/sharkyclips) 1.2.52 (formerly ClipForge), copyright (c) 2026 SharkyClips contributors. The original MIT notice and permission terms are in LICENSE. The [v1.2.53 tag](https://github.com/nvrdiyor/fragforge/tree/v1.2.53) preserves the earlier commit history.

## FragForge changes

- Windows desktop app with a WebView2 window, local Python service, installer and shortcuts.
- PUBG and Counter-Strike 2 event detection using HUD regions, OCR and event rules. Estimated events include a confidence score.
- Uzbek interface and installer text, FragForge artwork, and GTX 10-series Whisper settings.

The Python package name, settings directory and environment variables retain their original names for compatibility. Ollama integration for local language models is part of the inherited code.

## Third-party software

The Windows package includes Microsoft WebView2 SDK components with their license in WebView2-LICENSE.txt. FFmpeg, faster-whisper, CTranslate2, RapidOCR, yt-dlp, Ollama, downloaded models, React and other dependencies retain their respective licenses.

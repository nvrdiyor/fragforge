# Contributing to FragForge

[**nvrdiyor**](https://github.com/nvrdiyor) maintains FragForge. We welcome bug reports, translations, improvements to game detection, and pull requests.

## Report a bug

[Open an issue](https://github.com/nvrdiyor/fragforge/issues/new/choose) and include your FragForge version, Windows version, GPU, steps to reproduce the problem, and what you expected to happen.

For installation or startup problems, include relevant lines from `setup.log` or `desktop.log` in `%LOCALAPPDATA%\Programs\FragForge`. Remove personal file paths and tokens. Keep private videos out of public issues. For security reports, follow [SECURITY.md](SECURITY.md).

For PUBG or Counter-Strike 2 detection errors, include the screen resolution, HUD scale, interface language, and timestamp. For example, “At 02:14, FragForge counted the same kill twice.” If possible, add a test that reproduces the problem with a synthetic frame.

## Set up a development environment

Install Python 3.12 x64, Git, FFmpeg, and Node.js 24. If you plan to submit changes, fork the repository and replace `nvrdiyor` in the clone URL with your GitHub username. Run these commands in PowerShell.

```powershell
git clone https://github.com/nvrdiyor/fragforge.git
Set-Location fragforge
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
npm --prefix frontend ci
.\.venv\Scripts\python.exe backend/cli.py serve --no-browser
```

Open `http://127.0.0.1:8000` to test the local build. For live UI changes, run `npm --prefix frontend run dev` in a second terminal from the repository root and open the URL it prints.

## Test your changes

Run these checks from the repository root.

```powershell
.\.venv\Scripts\python.exe -m ruff check backend installer
.\.venv\Scripts\python.exe -m pytest -q
npm --prefix frontend run build
node frontend/scripts/check-i18n.mjs
```

- **Interface changes** — Keep translation keys consistent across all eight languages and commit the rebuilt `frontend/dist` files.
- **Game detection** — Update the rules in `backend/sharkyclips/game/` and add regression tests in `backend/tests/test_game_fragforge.py`. Keep confirmed events separate from estimates.
- **Windows installer** — Install Inno Setup 6 and .NET Framework. Run `py -3.12 installer/build_setup_exe.py` and test `installer/dist/FragForge-Setup.exe`.

## Submit a pull request

Create a branch in your fork and open a pull request against [main](https://github.com/nvrdiyor/fragforge/tree/main). Describe what changed and how you tested it. Keep executables, logs, AI models, and personal settings out of your commits.

## License

Contributions to FragForge are distributed under the [MIT License](LICENSE). Keep third-party notices with any code you reuse and document its source in [NOTICE.md](NOTICE.md).

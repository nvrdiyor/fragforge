"""Build the per-user Windows desktop installer with .NET Framework and Inno Setup 6."""
import hashlib
import os
import tempfile
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

from build_bundle import build_bundle, BUNDLE_DIR

HERE = Path(__file__).resolve().parent
SDK = HERE / "wv.zip"
VERSION = "1.0.2903.40"


def bundle_python():
    """Ship a private CPython so stale Windows package registrations cannot block setup."""
    name = "python.3.12.10.nupkg"
    package = Path(tempfile.gettempdir()) / name
    digest = "0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8"
    if not package.exists() or hashlib.sha256(package.read_bytes()).hexdigest() != digest:
        urllib.request.urlretrieve(
            "https://api.nuget.org/v3-flatcontainer/python/3.12.10/" + name, package)
    if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
        raise SystemExit("Python runtime checksum mismatch")
    with zipfile.ZipFile(package) as archive:
        for member in archive.infolist():
            if member.filename.startswith("tools/") and not member.is_dir():
                dest = BUNDLE_DIR / "runtime" / member.filename[len("tools/"):]
                dest.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, dest.open("wb") as output:
                    shutil.copyfileobj(source, output)


def main():
    build_bundle()
    bundle_python()
    if not SDK.exists():
        urllib.request.urlretrieve(
            f"https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{VERSION}/"
            f"microsoft.web.webview2.{VERSION}.nupkg", SDK)
    if hashlib.sha256(SDK.read_bytes()).hexdigest() != "ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74":
        raise SystemExit("WebView2 SDK checksum mismatch")
    refs = []
    with zipfile.ZipFile(SDK) as package:
        for part in ("Core", "WinForms"):
            name = f"Microsoft.Web.WebView2.{part}.dll"
            (BUNDLE_DIR / name).write_bytes(package.read("lib/net462/" + name))
            refs.append("/reference:" + name)
        (BUNDLE_DIR / "WebView2Loader.dll").write_bytes(package.read("runtimes/win-x64/native/WebView2Loader.dll"))
        (BUNDLE_DIR / "WebView2-LICENSE.txt").write_bytes(package.read("LICENSE.txt"))
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([csc, "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                    "/win32icon:assets/icon/fragforge.ico", "/out:FragForge.exe",
                    "/reference:Microsoft.VisualBasic.dll", *refs, HERE / "launcher.cs"],
                   cwd=BUNDLE_DIR, check=True)
    compiler = shutil.which("ISCC.exe") or next(
        str(Path(os.environ[key]) / suffix / "Inno Setup 6/ISCC.exe")
        for key, suffix in (("LOCALAPPDATA", "Programs"), ("ProgramFiles(x86)", ""))
        if (Path(os.environ[key]) / suffix / "Inno Setup 6/ISCC.exe").exists())
    version = (HERE.parent / "VERSION").read_text().strip()
    subprocess.run([compiler, "/Qp", "/DVersion=" + version, HERE / "setup.iss"], check=True)


if __name__ == "__main__":
    main()

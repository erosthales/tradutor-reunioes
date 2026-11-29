"""Gera o pacote MSIX do Ponte para enviar à Microsoft Store.

Uso (na pasta do projeto, no PowerShell):
    python store\\build_msix.py
    python store\\build_msix.py --version 1.0.1.0     # versões seguintes

Resultado: dist\\Ponte-<versão>.msix  ->  envie em Partner Center > Pacotes.
O pacote não precisa ser assinado: a Microsoft Store assina na publicação.
"""
import argparse
import io
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

# ---- Identidade do app (Partner Center > Product management > Product identity) ----
IDENTITY_NAME = "ErosThales.TradutordeReunies"
PUBLISHER = "CN=58459AE3-B71A-4BC7-9102-3F022D6B2544"
PUBLISHER_DISPLAY = "Eros Thales"
DISPLAY_NAME = "Tradutor de Reuniões"   # precisa ser IGUAL ao nome reservado no Partner Center
DESCRIPTION = "Legendas, interpretação e notas de reuniões em português, inglês, espanhol e italiano."

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"
TOOLS = BUILD / "tools"
NUGET_BUILDTOOLS = "https://www.nuget.org/api/v2/package/Microsoft.Windows.SDK.BuildTools"


def run(cmd: list) -> None:
    print("›", " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT)


def build_exe() -> Path:
    print("\n[1/4] Gerando o app com PyInstaller…")
    run([sys.executable, "-m", "pip", "install", "-q", "pyinstaller==6.22.3", "-r", "requirements.txt"])
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
         "--name", "Ponte",
         "--icon", "ponte/assets/icon.ico",
         "--add-data", "ponte/assets;ponte/assets",
         "--collect-all", "soundcard",
         "--collect-all", "edge_tts",
         "--collect-all", "keyring",
         "--collect-data", "docx",
         "--hidden-import", "keyring.backends.Windows",
         "--hidden-import", "miniaudio",
         "main.py"])
    app = DIST / "Ponte"
    if not (app / "Ponte.exe").exists():
        raise SystemExit("PyInstaller não gerou dist\\Ponte\\Ponte.exe")
    return app


def manifest(version: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Package
  xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
  xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
  xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
  IgnorableNamespaces="uap rescap">
  <Identity Name="{IDENTITY_NAME}" Publisher="{PUBLISHER}" Version="{version}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{escape(DISPLAY_NAME)}</DisplayName>
    <PublisherDisplayName>{escape(PUBLISHER_DISPLAY)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="pt-BR" />
    <Resource Language="en-US" />
  </Resources>
  <Applications>
    <Application Id="Ponte" Executable="Ponte.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{escape(DISPLAY_NAME)}" Description="{escape(DESCRIPTION)}"
        BackgroundColor="transparent"
        Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" Square310x310Logo="Assets\\Square310x310Logo.png" />
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
    <DeviceCapability Name="microphone" />
  </Capabilities>
</Package>
"""


def layout(app: Path, version: str) -> Path:
    print("\n[2/4] Montando o pacote…")
    pkg = BUILD / "msix"
    shutil.rmtree(pkg, ignore_errors=True)
    shutil.copytree(app, pkg)
    # Nomes reservados em pacotes MSIX: a biblioteca python-docx traz um modelo
    # descompactado com "[Content_Types].xml", que o app não usa (usa default.docx)
    shutil.rmtree(pkg / "_internal" / "docx" / "templates" / "default-docx-template", ignore_errors=True)
    for f in list(pkg.rglob("*")):
        if f.is_file() and f.name.lower() in ("[content_types].xml", "appxmanifest.xml", "appxblockmap.xml",
                                              "appxsignature.p7x"):
            f.unlink()
    assets = pkg / "Assets"
    assets.mkdir()
    for name in ("StoreLogo", "Square44x44Logo", "Square150x150Logo", "Wide310x150Logo", "Square310x310Logo"):
        shutil.copy(ROOT / "assets" / "store" / f"{name}.png", assets / f"{name}.png")
    (pkg / "AppxManifest.xml").write_text(manifest(version), encoding="utf-8")
    return pkg


def makeappx() -> Path:
    print("\n[3/4] Obtendo o MakeAppx (Microsoft.Windows.SDK.BuildTools, oficial da Microsoft)…")
    kits = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
    found = sorted(TOOLS.glob("bin/*/x64/makeappx.exe")) or sorted(kits.glob("*/x64/makeappx.exe"))
    if found:
        return found[-1]
    TOOLS.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(NUGET_BUILDTOOLS, timeout=300) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for m in z.namelist():
            if m.startswith("bin/") and "/x64/" in m:
                z.extract(m, TOOLS)
    found = sorted(TOOLS.glob("bin/*/x64/makeappx.exe"))
    if not found:
        raise SystemExit("Não encontrei o makeappx.exe no pacote de ferramentas.")
    return found[-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="1.0.0.0", help="formato A.B.C.0 (o último número deve ser 0)")
    ap.add_argument("--skip-exe", action="store_true", help="reaproveita o dist\\Ponte já gerado")
    a = ap.parse_args()
    parts = a.version.split(".")
    if len(parts) != 4 or not all(p.isdigit() for p in parts) or parts[3] != "0":
        raise SystemExit("Versão inválida. Use A.B.C.0, por exemplo 1.0.0.0")
    app = DIST / "Ponte" if a.skip_exe else build_exe()
    pkg = layout(app, a.version)
    tool = makeappx()
    print("\n[4/4] Empacotando…")
    out = DIST / f"Ponte-{a.version}.msix"
    out.unlink(missing_ok=True)
    log = BUILD / "makeappx.log"
    cmd = [str(tool), "pack", "/v", "/d", str(pkg), "/p", str(out), "/o"]
    print("›", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    log.write_text((r.stdout or "") + "\n" + (r.stderr or ""), encoding="utf-8")
    if r.returncode != 0:
        tail = [l for l in (r.stdout + "\n" + r.stderr).splitlines() if l.strip()][-25:]
        print("\n".join(tail))
        raise SystemExit(f"\n✗ O MakeAppx falhou. Detalhes completos em {log}")
    print(f"\n✓ Pronto: {out}\n  Envie este arquivo em Partner Center > seu app > Pacotes.")


if __name__ == "__main__":
    main()

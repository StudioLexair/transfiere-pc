#!/usr/bin/env python3
"""
TransfierePC - Lanzador con túnel DIRECTO (sin nube ni almacenamiento)

Arranca dos cosas en tu PC:
  1. El servidor local (server.py) sobre la carpeta que elijas.
  2. Un túnel público de Cloudflare (cloudflared) que expone ese servidor
     con una URL tipo https://xxxx-xxxx.trycloudflare.com

Los archivos NUNCA se guardan en la nube: el móvil los descarga o
reproduce DIRECTO de esta PC, a través del túnel. La nube solo es el
"tubo", no el almacén.

Uso:
    python3 lanzar.py                      # carpeta uploads/, puerto 8000
    python3 lanzar.py "C:/Películas"       # carpeta concreta
    python3 lanzar.py "D:/Pelis" 9000      # carpeta + puerto
    python3 lanzar.py 9000                 # solo puerto
    python3 lanzar.py --sin-abrir          # no abrir el navegador
"""
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time
import urllib.request
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(BASE, "server.py")
URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def parse_args():
    folder, port, open_browser = None, None, True
    for arg in sys.argv[1:]:
        if arg in ("--sin-abrir", "--no-open"):
            open_browser = False
        elif arg.isdigit():
            port = arg
        elif not folder:
            folder = arg
    if folder:
        folder = os.path.abspath(os.path.expanduser(folder))
        if not os.path.isdir(folder):
            sys.exit(f"❌ La carpeta no existe: {folder}")
    return folder, int(port or 8000), open_browser


def cloudflared_target():
    """Devuelve (nombre_fichero, url_descarga, formato) según este sistema."""
    system = platform.system().lower()
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    base = "https://github.com/cloudflare/cloudflared/releases/latest/download"
    if system.startswith("win"):
        return "cloudflared.exe", f"{base}/cloudflared-windows-amd64.exe", "bin"
    if system == "darwin":
        arch = "arm64" if arm else "amd64"
        return "cloudflared", f"{base}/cloudflared-darwin-{arch}.tgz", "tgz"
    arch = "arm64" if arm else "amd64"
    return "cloudflared", f"{base}/cloudflared-linux-{arch}", "bin"


def ensure_cloudflared():
    """Descarga cloudflared si aún no está en la carpeta del proyecto."""
    name, url, fmt = cloudflared_target()
    path = os.path.join(BASE, name)
    if os.path.isfile(path) and os.path.getsize(path) > 1_000_000:
        return path
    print(f"⬇️  Descargando cloudflared ({name}) la primera vez…")
    tmp = path + ".part"
    try:
        urllib.request.urlretrieve(url, tmp)
        if fmt == "tgz":
            with tarfile.open(tmp, "r:gz") as tar:
                member = next(m for m in tar.getmembers() if m.name.endswith("cloudflared"))
                member.name = "cloudflared"
                try:
                    tar.extract(member, path=BASE, filter="data")
                except TypeError:  # Python antiguo sin parámetro filter
                    tar.extract(member, path=BASE)
            os.remove(tmp)
        else:
            os.replace(tmp, path)
        if os.name != "nt":
            os.chmod(path, 0o755)
    except Exception as exc:
        if os.path.exists(tmp):
            os.remove(tmp)
        sys.exit(f"❌ No se pudo descargar cloudflared: {exc}\n"
                 f"   Descárgalo a mano desde https://github.com/cloudflare/cloudflared/releases "
                 f"y ponlo en:\n   {BASE}")
    print("✅ cloudflared listo.")
    return path


def wait_for_server(port, timeout=15):
    url = f"http://127.0.0.1:{port}/api/info"
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.3)
    return False


def main():
    # Consola o tubería: queremos el enlace visible enseguida, sin búfer.
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    # Si el sistema nos detiene (SIGTERM), cerramos hijo e hijo tunnel limpio.
    def _salir(*_):
        raise KeyboardInterrupt
    try:
        signal.signal(signal.SIGTERM, _salir)
    except Exception:
        pass
    folder, port, open_browser = parse_args()
    print("=" * 58)
    print("  TransfierePC - transferencia DIRECTA PC ⇄ Móvil (sin nube)")
    print("=" * 58)

    cf_path = ensure_cloudflared()

    server_cmd = [sys.executable, SERVER]
    if folder:
        server_cmd.append(folder)
    server_cmd.append(str(port))
    print(f"🖥️  Servidor local en http://127.0.0.1:{port}")
    p_server = subprocess.Popen(server_cmd, cwd=BASE)
    try:
        if not wait_for_server(port):
            raise RuntimeError("El servidor local no arrancó (¿puerto ocupado?).")
    except Exception:
        p_server.terminate()
        raise

    print("🌐 Abriendo túnel público (cloudflared)…")
    p_cf = subprocess.Popen(
        [cf_path, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace", bufsize=1, cwd=BASE,
    )

    public_url = None
    try:
        for line in p_cf.stdout:
            if URL_RE.search(line):
                public_url = URL_RE.search(line).group(0)
                print()
                print("=" * 58)
                print("  ✅ ENLACE PÚBLICO (válido mientras dure esta sesión):")
                print(f"     {public_url}")
                print("  Ábrelo en la PC y escanea el QR con el móvil.")
                print("  Funciona desde CUALQUIER red (WiFi o datos).")
                print("=" * 58)
                if open_browser:
                    try:
                        webbrowser.open(public_url)
                    except Exception:
                        pass
                # Sigue leyendo la salida para detectar caídas del túnel.
                continue
            low = line.lower()
            if "err" in low or "fail" in low or "unable" in low:
                print("  [cloudflared]", line.rstrip())
        if public_url is None:
            print("❌ El túnel terminó sin dar una URL. Comprueba tu conexión "
                  "y vuelve a intentarlo.")
    except KeyboardInterrupt:
        print("\n🛑 Deteniendo…")
    finally:
        for proc in (p_cf, p_server):
            try:
                proc.terminate()
            except Exception:
                pass
        for proc in (p_cf, p_server):
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
    print("TransfierePC detenido. ¡Hasta luego!")


if __name__ == "__main__":
    main()

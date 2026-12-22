#!/usr/bin/env python3
"""
TransfierePC - Servidor de transferencia directa PC ⇄ Móvil
Sirve una carpeta de esta PC por HTTP: el móvil la ve, descarga o
reproduce en streaming. Sin dependencias externas: solo Python 3 (stdlib).

Los archivos se sirven DIRECTO desde el disco de esta PC; no se guarda
nada en la nube. Para acceso desde cualquier red usa `lanzar.py`
(arranca este servidor + un túnel público de Cloudflare).

Uso:
    python3 server.py                    # carpeta uploads/, puerto 8000
    python3 server.py "D:/Películas"     # carpeta concreta
    python3 server.py "D:/Películas" 9000
    python3 server.py 8080               # solo puerto (carpeta por defecto)
"""
import os
import sys
import json
import mimetypes
import socket
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")


def parse_args():
    """Argumentos: [carpeta] [puerto]. Un valor numérico = puerto."""
    folder = os.environ.get("TRANSFERE_FOLDER")
    port = os.environ.get("PORT")
    for arg in sys.argv[1:]:
        if arg.isdigit():
            port = arg
        elif not folder:
            folder = arg
    if folder:
        folder = os.path.abspath(os.path.expanduser(folder))
        if not os.path.isdir(folder):
            sys.exit(f"❌ La carpeta no existe: {folder}")
    else:
        folder = os.path.join(BASE_DIR, "uploads")
        os.makedirs(folder, exist_ok=True)
    return folder, int(port or 8000)


UPLOAD_DIR, PORT = parse_args()
os.makedirs(PUBLIC_DIR, exist_ok=True)


def get_lan_ip():
    """Detecta la IP local de la PC en la red WiFi/LAN."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


LAN_IP = get_lan_ip()


def safe_name(name: str) -> str:
    """Evita path traversal: solo el nombre del archivo, sin carpetas."""
    name = urllib.parse.unquote(name or "").strip()
    name = os.path.basename(name).replace("\\", "_").replace("/", "_")
    return name or "archivo"


def unique_path(filename: str) -> str:
    """Si ya existe, añade (1), (2)... para no sobrescribir."""
    path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(filename)
    i = 1
    while os.path.exists(path):
        path = os.path.join(UPLOAD_DIR, f"{base} ({i}){ext}")
        i += 1
    return path


def file_info(path: str):
    st = os.stat(path)
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    kind = "other"
    if ext in (".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"):
        kind = "video"
    elif ext in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"):
        kind = "image"
    elif ext in (".mp3", ".wav", ".ogg", ".m4a", ".flac"):
        kind = "audio"
    elif ext in (".pdf", ".doc", ".docx", ".txt", ".md", ".xls", ".xlsx", ".ppt", ".pptx"):
        kind = "doc"
    elif ext in (".zip", ".rar", ".7z", ".tar", ".gz"):
        kind = "zip"
    return {
        "name": name,
        "size": st.st_size,
        "modified": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "kind": kind,
        "ext": ext.lstrip("."),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "TransfierePC/1.0"

    # ---------- utilidades ----------
    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_file_range(self, path: str, download: bool = False):
        """Sirve un archivo con soporte de Range (para reproducir vídeo en el móvil)."""
        if not os.path.isfile(path):
            self.send_json({"error": "Archivo no encontrado"}, 404)
            return
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        range_header = self.headers.get("Range")
        start, end, status = 0, size - 1, 200

        if range_header and range_header.startswith("bytes="):
            try:
                spec = range_header[6:].split(",")[0].strip()
                a, _, b = spec.partition("-")
                start = int(a) if a else 0
                end = int(b) if b else size - 1
                end = min(end, size - 1)
                if start > end or start >= size:
                    raise ValueError
                status = 206
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return

        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download:
            fname = os.path.basename(path)
            self.send_header(
                "Content-Disposition",
                f'attachment; filename="{fname}"',
            )
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(1024 * 256, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def log_message(self, fmt, *args):
        # Log limpio en consola
        sys.stdout.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))
        sys.stdout.flush()

    # ---------- rutas ----------
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Range")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            index = os.path.join(PUBLIC_DIR, "index.html")
            if os.path.isfile(index):
                self.send_file_range(index)
            else:
                self.send_json({"error": "Falta public/index.html"}, 404)
            return

        if path == "/api/files":
            files = []
            for name in sorted(os.listdir(UPLOAD_DIR)):
                full = os.path.join(UPLOAD_DIR, name)
                if os.path.isfile(full) and not name.startswith("."):
                    files.append(file_info(full))
            total = sum(f["size"] for f in files)
            self.send_json({"files": files, "count": len(files), "total_size": total})
            return

        if path == "/api/info":
            self.send_json({
                "lan_ip": LAN_IP,
                "port": PORT,
                "url": f"http://{LAN_IP}:{PORT}",
                "local_url": f"http://localhost:{PORT}",
            })
            return

        if path.startswith("/api/download/"):
            name = safe_name(path[len("/api/download/"):])
            download = qs.get("dl", ["0"])[0] == "1"
            self.send_file_range(os.path.join(UPLOAD_DIR, name), download=download)
            return

        # Archivos estáticos dentro de public/ (css, js, imágenes...)
        static_path = os.path.normpath(os.path.join(PUBLIC_DIR, path.lstrip("/")))
        if static_path.startswith(PUBLIC_DIR) and os.path.isfile(static_path):
            self.send_file_range(static_path)
            return

        self.send_json({"error": "No encontrado"}, 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/upload":
            self.send_json({"error": "Ruta no encontrada"}, 404)
            return
        qs = urllib.parse.parse_qs(parsed.query)
        filename = safe_name(qs.get("name", ["archivo"])[0])
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            self.send_json({"error": "Archivo vacío o sin Content-Length"}, 400)
            return

        dest = unique_path(filename)
        written = 0
        with open(dest, "wb") as out:
            remaining = length
            while remaining > 0:
                chunk = self.rfile.read(min(1024 * 256, remaining))
                if not chunk:
                    break
                out.write(chunk)
                written += len(chunk)
                remaining -= len(chunk)
        self.send_json({"ok": True, "name": os.path.basename(dest), "size": written})

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if not parsed.path.startswith("/api/files/"):
            self.send_json({"error": "Ruta no encontrada"}, 404)
            return
        name = safe_name(parsed.path[len("/api/files/"):])
        target = os.path.join(UPLOAD_DIR, name)
        if os.path.isfile(target):
            os.remove(target)
            self.send_json({"ok": True})
        else:
            self.send_json({"error": "No existe"}, 404)


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("=" * 55)
    print("  TransfierePC - Transferencia directa PC ⇄ Móvil")
    print("=" * 55)
    print(f"  En esta PC:   http://localhost:{PORT}")
    print(f"  Misma WiFi:   http://{LAN_IP}:{PORT}")
    print(f"  Carpeta:      {UPLOAD_DIR}")
    print("  (Para entrar desde cualquier red, ejecuta: python3 lanzar.py)")
    print("  Ctrl + C para detener")
    print("=" * 55)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido. ¡Hasta luego!")


if __name__ == "__main__":
    main()

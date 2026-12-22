# ⇄ TransfierePC — Tu nube local (PC ⇄ Móvil)

Una página web que se lanza en tu PC. Subes películas o cualquier archivo desde la PC
(o desde el móvil) y los **descargas o reproduces en streaming desde el móvil**.
Sin cuentas, sin nube de terceros, sin dependencias.

## 📶 ¿Cable + WiFi? ¿Funcionan juntos?

**Sí, si van al mismo router.** Que la laptop vaya por cable Ethernet y el móvil por
WiFi **no importa**: ambos quedan en la misma red local (ej. `192.168.1.x`) y se ven
entre sí. La versión local (`server.py`) funciona en ese caso.

**Si son redes distintas** (routers diferentes, o el móvil con datos), usa la
**versión Cloudflare** de la carpeta [`cloudflare/`](cloudflare/README.md):
se publica en Internet y ambos entran desde cualquier red.

## 🚀 Cómo usarlo

### 1. Requisitos
- **Python 3** instalado en la PC ([python.org](https://www.python.org/downloads/)) — en Windows marca *"Add Python to PATH"* al instalar.

### 2. Arrancar el servidor
| Sistema | Comando |
|---|---|
| **Windows** | Doble clic en `run.bat` |
| **Mac / Linux** | `./run.sh` |
| Manual | `python3 server.py` (o `python server.py` en Windows) |

Verás algo como:
```
  En esta PC:   http://localhost:8000
  En tu móvil:  http://192.168.1.50:8000   <- misma WiFi
```

### 3. Conectar el móvil
1. Conecta el móvil a la **misma WiFi** que la PC.
2. Abre la página en la PC y escanea el **código QR** con la cámara del móvil,
   o escribe la dirección `http://TU-IP:8000` en el navegador del móvil.

### 4. Subir y descargar
- **Subir:** arrastra archivos a la zona de subida (desde la PC o desde el móvil).
- **Descargar:** pulsa **⬇ Descargar** en cualquier archivo.
- **Ver películas:** pulsa **▶ Ver** y se reproducen en streaming (sin esperar a que se descarguen).
- **Borrar:** botón 🗑. Los archivos quedan guardados en la carpeta `uploads/`.

## 📁 Estructura del repositorio

```
transfiere-pc/
├── server.py          # Servidor (Python, solo librería estándar)
├── public/
│   └── index.html     # La página web (interfaz)
├── uploads/           # Aquí se guardan tus archivos subidos
├── run.bat            # Arranque rápido para Windows
├── run.sh             # Arranque rápido para Mac/Linux
└── README.md
```

## ⚙️ Opciones

```bash
python3 server.py 8080     # Cambiar el puerto (por defecto 8000)
PORT=9000 python3 server.py
```

## 🔧 Solución de problemas

| Problema | Solución |
|---|---|
| El móvil no abre la página | Confirma que ambos están en la **misma WiFi** (no en datos móviles) y que el firewall de Windows permite Python en el puerto 8000 (normalmente pregunta la primera vez: pulsa *Permitir*). |
| "Página no encontrada" en el móvil | Usa la IP que muestra la consola (ej. `192.168.x.x`), **no** `localhost`. |
| La película no se reproduce | Prueba con MP4/WebM (los formatos más compatibles). MKV puede no reproducirse en el navegador del móvil, pero sí se puede descargar. |
| Puerto ocupado | Ejecuta `python3 server.py 8001` y usa ese puerto. |

## 🔒 Seguridad

- Funciona **solo en tu red local**: nadie fuera de tu WiFi puede entrar.
- No lo expongas a Internet sin añadir contraseña/autenticación.
- Los archivos se quedan en tu PC, en `uploads/`. Haz copia de seguridad de esa carpeta si te importa.

## 🛠️ API (para desarrolladores)

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Página web |
| `GET` | `/api/files` | Lista de archivos (JSON) |
| `POST` | `/api/upload?name=archivo.mp4` | Sube un archivo (cuerpo = binario) |
| `GET` | `/api/download/<nombre>` | Descarga / streaming con Range |
| `DELETE` | `/api/files/<nombre>` | Borra un archivo |
| `GET` | `/api/info` | IP local y puerto del servidor |

## 📄 Licencia
Uso personal y educativo. Haz lo que quieras con el código.

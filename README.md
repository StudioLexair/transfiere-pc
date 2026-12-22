# ⇄ TransfierePC — Transferencia directa PC ⇄ Móvil

Una página web que se lanza en tu PC: el móvil **ve la carpeta que tú elijas** de la
PC y **descarga o reproduce los archivos directamente del disco de la PC**.
Sin cuentas, sin nube, sin almacenamiento externo: los archivos **no se guardan
en ningún sitio de Internet**, viajan directo de tu PC a tu móvil.

```
 [Móvil en cualquier red] ⇄ https://….trycloudflare.com ⇄ [túnel en tu PC]
                                                              ⇄ server.py
                                                              ⇄ TU CARPETA
              el archivo viaja directo de tu disco al móvil (la nube solo transporta)
```

## 📶 ¿Cable + WiFi? ¿Funcionan juntos?

**Sí.** Que la laptop vaya por cable Ethernet y el móvil por WiFi **no importa**:
la opción por defecto (`run.bat` / `run.sh`) levanta un **túnel público** con
Cloudflare, así que el móvil entra desde **cualquier red** (la WiFi de casa, datos
móviles, otra casa…). Solo hace falta que la PC esté encendida con el programa abierto.

## 🚀 Cómo usarlo

### 1. Requisitos
- **Python 3** en la PC ([python.org](https://www.python.org/downloads/)) — en Windows marca *"Add Python to PATH"*.
- Internet en la PC (la primera vez descarga `cloudflared`, ~40 MB).

### 2. Arrancar
| Sistema | Comando |
|---|---|
| **Windows** | Doble clic en `run.bat` |
| **Mac / Linux** | `./run.sh` |

La primera vez descarga `cloudflared` solo. Después verás algo como:

```
  ✅ ENLACE PÚBLICO (válido mientras dure esta sesión):
     https://palabras-aleatorias.trycloudflare.com
```

Y se abrirá solo en el navegador de la PC.

### 3. Elegir qué carpeta compartir
```bat
run.bat "D:\Películas"          :: Windows
./run.sh "/home/user/Pelis"     :: Mac / Linux
```
Sin argumentos usa la carpeta `uploads/` del proyecto.

### 4. Conectar el móvil
1. Abre la página en la PC (el lanzador la abre sola) y escanea el **QR** con la
   cámara del móvil, o escribe la dirección en el móvil.
2. El móvil muestra **los archivos de la carpeta de la PC**.
3. **⬇ Descargar** → el archivo viaja directo de la PC al móvil.
   **▶ Ver** → las películas se reproducen en streaming sin descargarlas.

### 5. Detener
`Ctrl + C` en la ventana de la PC (o ciérrala).

## 📁 Estructura del repositorio

```
transfiere-pc/
├── server.py          # Servidor HTTP (Python, solo librería estándar)
├── lanzar.py          # Lanzador: servidor + túnel público directo
├── public/
│   └── index.html     # La página web (interfaz)
├── uploads/           # Carpeta por defecto si no eliges otra
├── run.bat            # Arranque rápido para Windows
├── run.sh             # Arranque rápido para Mac/Linux
└── README.md
```

## ⚙️ Opciones

```bash
python3 server.py                     # solo local (misma WiFi), sin túnel
python3 server.py "C:/Videos" 9000    # carpeta + puerto
python3 lanzar.py "C:/Videos" 9000    # túnel público con carpeta y puerto
python3 lanzar.py --sin-abrir         # no abrir el navegador
PORT=9000 python3 server.py           # puerto por variable de entorno
```

## 🔧 Solución de problemas

| Problema | Solución |
|---|---|
| El enlace tarda en abrirse | Normal: el dominio del túnel tarda **1-4 minutos** en propagarse. Espera y recarga. |
| No aparece la URL pública | Comprueba tu conexión a Internet y reintenta. Si usas un proxy/VPN corporativo, prueba sin él. |
| "Python no se reconoce" en Windows | reinstala Python marcando *Add Python to PATH*, o usa `py lanzar.py`. |
| La descarga desde el móvil va lenta | La velocidad la marca tu **línea de subida** de la PC (el túnel viaja por ella). |
| Firewall pregunta al arrancar | Pulsa **Permitir** (Python y cloudflared necesitan salir a Internet). |
| La película no se reproduce | Prueba MP4/WebM (los más compatibles). MKV suele requerir descarga. |
| Puerto ocupado | `run.bat "D:\Pelis" 8001`. |
| Cerré la ventana y el móvil ya no entra | Normal: el enlace es **de sesión**. Vuelve a arrancar y escanea el QR nuevo. |

## 🔒 Seguridad

- El enlace `trycloudflare.com` es **aleatorio y privado** (como una clave), pero
  **trátalo como secreto**: quien lo tenga podrá ver la carpeta mientras la PC esté encendida.
- **Nada se almacena en la nube**: los archivos viven solo en tu disco.
- Si necesitas acceso permanente con contraseña, este proyecto no la incluye aún.

## 🛠️ API (para desarrolladores)

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Página web |
| `GET` | `/api/files` | Lista de archivos (JSON) |
| `POST` | `/api/upload?name=archivo.mp4` | Sube un archivo (cuerpo = binario) |
| `GET` | `/api/download/<nombre>` | Descarga / streaming con Range (`?dl=1` fuerza descarga) |
| `DELETE` | `/api/files/<nombre>` | Borra un archivo |
| `GET` | `/api/info` | IP local, puerto y carpeta |

## 📄 Licencia
Uso personal y educativo. Haz lo que quieras con el código.

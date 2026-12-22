# ☁️ TransfierePC en Cloudflare (versión Internet)

Esta versión funciona **desde cualquier red**: la laptop por cable y el móvil por
WiFi/datos, aunque no estén en la misma red local. Ambos entran a la misma URL pública.

## Requisitos (una sola vez, en el panel de Cloudflare)

1. Entra a https://dash.cloudflare.com → **Workers & Pages** (la primera vez crea tu subdominio `workers.dev`).
2. Activa **R2**: menú **R2** → *Enable R2* (plan gratuito, para guardar películas/archivos).

## Desplegar

```bash
cd cloudflare
npm install
npx wrangler login          # o usa tu API Token
npx wrangler r2 bucket create transfiere-pc-files
npx wrangler deploy
```

Al terminar verás una URL como `https://transfiere-pc.tu-subdominio.workers.dev`.
Ábrela en la PC y en el móvil: sube desde un lado y descarga/reproduce desde el otro.

## Notas

- Los archivos se guardan en el bucket R2 `transfiere-pc-files` (no en tu PC).
- Sin R2 puedes usar KV (límite 25 MB por archivo) descomentando el bloque en `wrangler.toml`.
- **Nunca subas tus tokens al repositorio.** Usa `wrangler login` o variables de entorno.

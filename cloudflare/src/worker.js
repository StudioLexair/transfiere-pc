/**
 * TransfierePC - Versión Cloudflare Workers
 * Misma API que server.py, pero corriendo en Internet:
 * la PC (cable) y el móvil (WiFi/datos) entran desde cualquier red.
 *
 * Almacenamiento:
 *  - Preferido: R2 (bucket FILES) -> ideal para películas grandes.
 *  - Alternativo: KV (namespace KV) -> límite 25 MB por archivo.
 */

const JSON_HEADERS = { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" };

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: JSON_HEADERS });
}

function safeName(raw) {
  const decoded = decodeURIComponent(raw || "").trim();
  return decoded.split("/").pop().split("\\").pop().replace(/^\.+/, "") || "archivo";
}

function kindOf(name) {
  const ext = (name.split(".").pop() || "").toLowerCase();
  if (["mp4", "webm", "mkv", "mov", "avi", "m4v"].includes(ext)) return "video";
  if (["jpg", "jpeg", "png", "gif", "webp", "bmp", "svg"].includes(ext)) return "image";
  if (["mp3", "wav", "ogg", "m4a", "flac"].includes(ext)) return "audio";
  if (["pdf", "doc", "docx", "txt", "md", "xls", "xlsx", "ppt", "pptx"].includes(ext)) return "doc";
  if (["zip", "rar", "7z", "tar", "gz"].includes(ext)) return "zip";
  return "other";
}

/* ---------- Capa de almacenamiento (R2 o KV) ---------- */
async function storeList(env) {
  if (env.FILES) {
    const listed = await env.FILES.list();
    return listed.objects.map((o) => ({
      name: o.key, size: o.size,
      modified: o.uploaded ? new Date(o.uploaded).toISOString().slice(0, 19) : "",
      kind: kindOf(o.key), ext: (o.key.split(".").pop() || "").toLowerCase(),
    }));
  }
  if (env.KV) {
    const listed = await env.KV.list();
    const out = [];
    for (const k of listed.keys) {
      const meta = await env.KV.get(k.name, { type: "json" }).catch(() => null);
      out.push({
        name: k.name, size: meta?.size ?? 0,
        modified: meta?.modified || "",
        kind: kindOf(k.name), ext: (k.name.split(".").pop() || "").toLowerCase(),
      });
    }
    return out;
  }
  return [];
}

async function storePut(env, name, body, size) {
  if (env.FILES) { await env.FILES.put(name, body); return; }
  if (env.KV) {
    const buf = await new Response(body).arrayBuffer();
    await env.KV.put(name, buf, { metadata: { size: buf.byteLength, modified: new Date().toISOString().slice(0, 19) } });
    return;
  }
  throw new Error("Sin almacenamiento configurado (falta R2 o KV)");
}

async function storeGet(env, name) {
  if (env.FILES) return env.FILES.get(name);
  if (env.KV) {
    const buf = await env.KV.get(name, "arrayBuffer");
    return buf ? { body: buf, size: buf.byteLength, httpMetadata: {} } : null;
  }
  return null;
}

async function storeDelete(env, name) {
  if (env.FILES) await env.FILES.delete(name);
  if (env.KV) await env.KV.delete(name);
}

/* ---------- Descarga con Range (streaming de vídeo) ---------- */
async function serveDownload(env, name, request, asAttachment) {
  const obj = await storeGet(env, name);
  if (!obj) return json({ error: "Archivo no encontrado" }, 404);
  const size = obj.size ?? obj.body?.byteLength ?? 0;
  const type = obj.httpMetadata?.contentType || "application/octet-stream";
  const headers = new Headers({
    "Content-Type": type,
    "Accept-Ranges": "bytes",
    "Access-Control-Allow-Origin": "*",
  });
  if (asAttachment) headers.set("Content-Disposition", `attachment; filename="${name}"`);

  const range = request.headers.get("Range");
  if (range && range.startsWith("bytes=") && env.FILES) {
    const spec = range.slice(6).split(",")[0].trim();
    const [a, b] = spec.split("-");
    const start = a ? parseInt(a, 10) : 0;
    const end = b ? parseInt(b, 10) : size - 1;
    const ranged = await env.FILES.get(name, { range: { offset: start, length: end - start + 1 } });
    if (ranged) {
      headers.set("Content-Range", `bytes ${start}-${end}/${size}`);
      headers.set("Content-Length", String(end - start + 1));
      return new Response(ranged.body, { status: 206, headers });
    }
  }
  if (range && range.startsWith("bytes=") && obj.body instanceof ArrayBuffer) {
    const spec = range.slice(6).split(",")[0].trim();
    const [a, b] = spec.split("-");
    const start = a ? parseInt(a, 10) : 0;
    const end = Math.min(b ? parseInt(b, 10) : size - 1, size - 1);
    headers.set("Content-Range", `bytes ${start}-${end}/${size}`);
    headers.set("Content-Length", String(end - start + 1));
    return new Response(obj.body.slice(start, end + 1), { status: 206, headers });
  }
  headers.set("Content-Length", String(size));
  return new Response(obj.body, { headers });
}

/* ---------- Router principal ---------- */
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;

    if (request.method === "OPTIONS") {
      return new Response(null, {
        status: 204,
        headers: {
          "Access-Control-Allow-Origin": "*",
          "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
          "Access-Control-Allow-Headers": "Content-Type, Range",
        },
      });
    }

    try {
      if (path === "/api/files" && request.method === "GET") {
        const files = await storeList(env);
        files.sort((x, y) => x.name.localeCompare(y.name));
        return json({ files, count: files.length, total_size: files.reduce((s, f) => s + f.size, 0) });
      }

      if (path === "/api/info" && request.method === "GET") {
        return json({ cloud: true, storage: env.FILES ? "R2" : env.KV ? "KV" : "ninguno", url: url.origin });
      }

      if (path === "/api/upload" && request.method === "POST") {
        const name = safeName(url.searchParams.get("name") || "archivo");
        if (!request.body) return json({ error: "Archivo vacío" }, 400);
        await storePut(env, name, request.body, request.headers.get("Content-Length"));
        const obj = await storeGet(env, name);
        return json({ ok: true, name, size: obj?.size ?? 0 });
      }

      if (path.startsWith("/api/download/") && request.method === "GET") {
        const name = safeName(path.slice("/api/download/".length));
        return serveDownload(env, name, request, url.searchParams.get("dl") === "1");
      }

      if (path.startsWith("/api/files/") && request.method === "DELETE") {
        const name = safeName(path.slice("/api/files/".length));
        await storeDelete(env, name);
        return json({ ok: true });
      }

      // Todo lo demás: la página web (archivos estáticos)
      if (env.ASSETS) return env.ASSETS.fetch(request);
      return new Response("TransfierePC Worker activo. Configura [assets] en wrangler.toml", { status: 200 });
    } catch (err) {
      return json({ error: String(err?.message || err) }, 500);
    }
  },
};

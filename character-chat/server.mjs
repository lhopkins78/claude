// Local server: serves public/ and hands /api/* to lib/api.mjs, saving data in ./data.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { Readable } from "node:stream";
import { handleApi } from "./lib/api.mjs";
import { fileStore } from "./lib/store-fs.mjs";

const PORT = Number(process.env.PORT) || 3000;
const PUBLIC_DIR = path.join(import.meta.dirname, "public");
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml" };
const env = {
  key: process.env.POLLINATIONS_KEY,
  wiro: { key: process.env.WIRO_API_KEY, secret: process.env.WIRO_API_SECRET },
  store: fileStore(path.join(import.meta.dirname, "data")) };

if (!env.key?.startsWith("sk_")) {
  console.error("POLLINATIONS_KEY must be set to a secret key (sk_...).");
  process.exit(1);
}

http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
  if (!url.pathname.startsWith("/api/")) {
    const file = path.normalize(path.join(PUBLIC_DIR, url.pathname === "/" ? "index.html" : decodeURIComponent(url.pathname)));
    if (!file.startsWith(PUBLIC_DIR + path.sep)) return void res.writeHead(404).end("Not found");
    return fs.readFile(file, (err, data) => {
      if (err) return void res.writeHead(404).end("Not found");
      res.writeHead(200, { "Content-Type": MIME[path.extname(file)] || "application/octet-stream" }).end(data);
    });
  }
  const hasBody = req.method !== "GET" && req.method !== "HEAD";
  const request = new Request(url, {
    method: req.method,
    headers: Object.entries(req.headers).flatMap(([k, v]) => (Array.isArray(v) ? v.map((x) => [k, x]) : [[k, v]])),
    body: hasBody ? Readable.toWeb(req) : undefined,
    duplex: hasBody ? "half" : undefined,
  });
  const response = await handleApi(request, env);
  const headers = {};
  response.headers.forEach((v, k) => (headers[k] = v));
  res.writeHead(response.status, headers);
  if (response.body) Readable.fromWeb(response.body).pipe(res);
  else res.end();
}).listen(PORT, () => console.log(`Character Chat on http://localhost:${PORT}`));

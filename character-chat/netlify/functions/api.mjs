import { getStore } from "@netlify/blobs";
import { handleApi } from "../../lib/api.mjs";

function blobStore() {
  const s = getStore({ name: "character-chat", consistency: "strong" });
  return {
    get: (key) => s.get(key, { type: "json" }),
    set: (key, value) => s.setJSON(key, value),
    del: (key) => s.delete(key),
    list: async (prefix) => (await s.list({ prefix })).blobs.map((b) => b.key),
  };
}

export default (req) => handleApi(req, {
  key: Netlify.env.get("POLLINATIONS_KEY"),
  wiro: { key: Netlify.env.get("WIRO_API_KEY"), secret: Netlify.env.get("WIRO_API_SECRET") },
  store: blobStore(),
});

export const config = { path: "/api/*" };

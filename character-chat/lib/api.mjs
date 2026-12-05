import { createHmac } from "node:crypto";
// Character Chat API, written against web-standard Request/Response so the same
// code runs in a Netlify Function and in the local Node server.
// `store` provides async get(key), set(key, value), del(key), list(prefix).
const GEN = "https://gen.pollinations.ai";
const MEDIA = "https://media.pollinations.ai";
const PHOTO_MODEL = "tongyi-mai/z-image-turbo";
const HISTORY = 40; // messages of history sent to the model

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

const json = (status, body) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

const str = (v, max = 4000) => (typeof v === "string" ? v.slice(0, max) : "");
const validId = (id) => typeof id === "string" && /^[a-zA-Z0-9-]{8,64}$/.test(id);

async function upstreamError(r) {
  let msg = await r.text().catch(() => "");
  for (let i = 0; i < 3 && msg.trim().startsWith("{"); i++) {
    try {
      const j = JSON.parse(msg);
      msg = j.error?.message || j.message || (typeof j.error === "string" ? j.error : msg);
      if (typeof msg !== "string") msg = JSON.stringify(msg);
    } catch {
      break;
    }
  }
  return new HttpError(r.status >= 400 ? r.status : 502, (msg || `Pollinations returned ${r.status}`).slice(0, 500));
}

// ---------- models ----------
let modelCache = { at: 0, data: null };
async function textModels(auth) {
  if (modelCache.data && Date.now() - modelCache.at < 10 * 60 * 1000) return modelCache.data;
  const r = await fetch(`${GEN}/text/models`, { headers: auth });
  if (!r.ok) throw await upstreamError(r);
  const list = await r.json();
  const perMillion = (v) => (v ? Math.round(Number(v) * 1e6 * 100) / 100 : null);
  const data = list
    .filter((m) => !m.community && !m.is_specialized && !m.agent
      && (m.supported_endpoints || []).includes("/v1/chat/completions")
      && (m.output_modalities || []).join() === "text")
    .map((m) => ({
      id: m.name,
      title: m.title || m.name,
      description: m.description || "",
      reasoning: !!m.reasoning,
      paidOnly: !!m.paid_only,
      inPrice: perMillion(m.pricing?.promptTextTokens),
      outPrice: perMillion(m.pricing?.completionTextTokens),
    }))
    .sort((a, b) => a.title.localeCompare(b.title));
  modelCache = { at: Date.now(), data };
  return data;
}

// ---------- prompts ----------
function systemPrompt(c, settings, localTime, inPerson, ctx = {}) {
  const user = settings.userName || "the user";
  const lines = [
    inPerson
      ? `This is a creative role-play that ${user} set up. You play ${c.name}, a character they created. The two of you have met up and are together in person right now, not texting. Reply as ${c.name} would.`
      : `This is a creative role-play that ${user} set up. You play ${c.name}, a character they created, and the two of you are texting in a messaging app like WhatsApp. Reply as ${c.name} would.`,
    `Stay in character the whole time: never step out of it to talk about the role-play, being an AI or an assistant, and never ask ${user} what they'd like to do next as if offering a service.`,
    "",
    "Your profile:",
  ];
  const fields = [
    ["Who you are", c.bio],
    ["Appearance", c.appearance],
    ["Personality", c.personality],
    ["Tendencies and habits", c.tendencies],
    ["Backstory", c.backstory],
    [`Relationship with ${settings.userName || "the user"}`, c.relationship],
    ["How you text", c.style],
    ["Things to remember", c.memory],
  ];
  for (const [label, v] of fields) if (v && v.trim()) lines.push(`- ${label}: ${v.trim()}`);
  if (settings.userAbout?.trim()) lines.push("", `About ${settings.userName || "the user"}: ${settings.userAbout.trim()}`);
  lines.push("", `What ${user} looks like: ${ME.appearance}.`);
  if (localTime) lines.push("", `Their local date and time right now: ${localTime}.`);
  lines.push("", "You both live in Auckland, New Zealand.");
  if (c.address?.trim() || c.home?.trim()) lines.push(`Your home${c.address?.trim() ? ` is at ${c.address.trim()}` : ""}.${c.home?.trim() ? ` ${c.home.trim()}` : ""}`);
  if (settings.homeAddress?.trim() || settings.home?.trim()) lines.push(`${user}'s home${settings.homeAddress?.trim() ? ` is at ${settings.homeAddress.trim()}` : ""}.${settings.home?.trim() ? ` ${settings.home.trim()}` : ""}`);
  if (ctx.outfit) lines.push(`${user} bought you this outfit and you're wearing it these days: ${ctx.outfit}.`);
  if (inPerson && ctx.place) lines.push(`Right now you're together at ${ctx.place.name}: ${ctx.place.about}`);
  if (ctx.myOutfit) lines.push(`${user} is wearing: ${ctx.myOutfit}.`);
  if (inPerson) {
    lines.push(
      "",
      "How to reply:",
      "- Say what you say out loud, in your own voice. Put brief actions, gestures and expressions in *asterisks*.",
      "- Keep replies fairly short and conversational, and react to where you are and what is happening.",
      `- Keep the role-play going naturally from ${c.name}'s point of view. You can suggest going somewhere or doing something.`,
      "",
      "Scene:",
      `- End every reply with a line on its own: [SCENE: ...] describing a photo of ${c.name} at this exact moment, as ${user} sees them.`,
      `- Capture what just happened in this reply: the action, gesture and expression that go with what ${c.name} just said and did (laughing, leaning in, raising a glass, looking away shyly, walking ahead…). It must look clearly different from the previous scene.`,
      `- Write it in the third person about ${c.name} only, starting with their name, e.g. "${c.name} leans across the table, grinning…". Include their pose, hands, expression and where they're looking, what they're wearing, the place, the lighting and time of day.`,
      `- ${c.name} is the only person in the photo: never describe ${user} or anyone else, and don't use the words you, your or viewer.`,
      "- Keep the place and outfit consistent with the conversation, and change them when you move somewhere or change clothes.",
      "- Don't describe your face or body there; your appearance is added automatically.",
    );
    return lines.join("\n");
  }
  lines.push(
    "",
    "How to reply:",
    "- Write like a real person texting: natural, usually short, in your own voice. Emoji only if it suits you.",
    "- To send several messages in a row, separate them with a blank line.",
    `- Keep the role-play going naturally from ${c.name}'s point of view.`,
    "",
    "Photos:",
    "- You can send photos of yourself from your phone. Do it when asked, or occasionally when it fits naturally.",
    "- To send one, put a line on its own: [PHOTO: what the photo shows]",
    "- In the description say where you are, what you're doing and wearing, your pose and expression, the framing (selfie, mirror selfie, someone else took it…) and the lighting. Keep it consistent with the conversation: place, time of day, what you said you're wearing.",
    "- Don't describe your face or body there; your appearance is added automatically.",
    "- Send at most one photo per reply, and talk about it the way a person would when sending a pic.",
    `- ${user} can be in a photo only when you're actually together, e.g. a selfie of the two of you. Then mention ${user} by name in the description (their appearance is added automatically); otherwise don't mention them.`,
    "",
    "Voice notes:",
    "- Now and then, when it suits the moment (you're out, excited, busy, being playful, or they ask), send a voice note instead of typing: start the reply with [VOICE] and write exactly what you say out loud, no emoji.",
    "- You can add cues in square brackets like [laughs], [sighs] or [whispers]. Keep voice notes under about 40 words, and don't send them every time.",
  );
  return lines.join("\n");
}

function historyMessages(messages) {
  return messages.slice(-HISTORY).flatMap((m) => {
    if (m.role === "user" && m.text) return [{ role: "user", content: str(m.text, 8000) }];
    if (m.role === "event" && m.text) return [{ role: "system", content: `(${str(m.text, 300)})` }];
    if (m.role === "assistant") {
      const parts = [];
      if (m.text) parts.push((m.voice ? "[VOICE] " : "") + str(m.text, 8000));
      if (m.photo?.scene) parts.push(`[PHOTO: ${str(m.photo.scene, 1000)}]`);
      if (m.scene) parts.push(`[SCENE: ${str(m.scene, 1000)}]`);
      return parts.length ? [{ role: "assistant", content: parts.join("\n") }] : [];
    }
    return [];
  });
}

// ---------- voices ----------
const VOICE_MODEL = "elevenlabs/eleven-v4-turbo";
const VOICES = ["rachel", "domi", "bella", "elli", "charlotte", "dorothy", "sarah", "emily", "lily", "matilda",
  "adam", "antoni", "arnold", "josh", "sam", "daniel", "charlie", "james", "fin", "callum", "liam", "george", "brian", "bill"];

// ---------- photos ----------
// The user's own look: their portrait is the face reference whenever they're in
// a photo, and the description is shared with characters.
const ME = {
  photo: "https://media.pollinations.ai/20f7e263-1e5b-4e1f-93a5-89c764f7f5c6",
  appearance: "man in his 40s with a shaved bald head, a short salt-and-pepper beard, blue-grey eyes and fair skin",
};
const IN_PERSON_STYLE = "Point-of-view photo at eye level from about a metre away, the camera at head height of someone standing or sitting with them, framed from the head down to the thighs, the person filling most of the frame";
const DEFAULT_STYLE = "Candid photo, authentic and unposed";

// Appended to every photo prompt: pushes Z-Image away from the smooth, "plastic"
// AI look towards real skin and real film.
const REALISM_LIGHT = "Soft, directional natural light from the side falls across the face, highlighting natural skin texture, fine lines around the eyes, visible pores and subtle blemishes.";
const REALISM_FILM = "Shot on 35mm film, 85mm lens at f/2.0, shallow depth of field, natural film grain, unretouched, raw candid photography, authentic expression, subtle catchlights in the eyes.";
// In person: close framing that shows most of the body, with little background.
const REALISM_FULL = "Soft, directional natural light, real skin texture, visible pores, unretouched. Shot on 35mm film, 50mm lens at f/2.0, shallow depth of field so the background is softly blurred and only hinted at, natural film grain, raw candid photography, authentic expression, subtle catchlights in the eyes. Only one person in the photo, no other people or hands in frame; tight framing with very little background visible.";
const REALISM_PHONE = "Shot on a smartphone camera, natural sensor noise, unretouched, raw candid photo, authentic expression, subtle catchlights in the eyes.";

function photoPrompt(c, scene, inPerson) {
  const style = inPerson ? IN_PERSON_STYLE : c.photoStyle?.trim() || DEFAULT_STYLE;
  const realism = inPerson ? [REALISM_FULL] : [REALISM_LIGHT, /selfie/i.test(scene) ? REALISM_PHONE : REALISM_FILM];
  if (inPerson) { // lead with the moment so the model follows it, then who they are, then the look
    return [scene.replace(/\.?$/, "."), `${c.name || "The person"} is an adult: ${c.appearance?.trim() || c.name}.`, `${style}.`, ...realism]
      .join(" ").replace(/\.\./g, ".").slice(0, 3500);
  }
  return [`${style}.`, `The person: ${c.appearance?.trim() || c.name}.`, `Scene: ${scene}`, ...realism]
    .join(" ").replace(/\.\./g, ".").slice(0, 3500);
}

// In-person backgrounds use Seedream 5.5 Uncensored on Wiro when its keys are
// set, with the character's profile picture as the reference for their face.
const WIRO_API = "https://api.wiro.ai/v1";
// Wiro runs as a background task: start it, then check on it. A single request
// waiting for the image doesn't fit Netlify's 30-second limit, and phones drop
// long requests when the app goes to the background.
async function wiroCall(wiro, path, payload) {
  const nonce = String(Date.now());
  const signature = createHmac("sha256", wiro.key).update(wiro.secret + nonce).digest("hex");
  const r = await fetch(`${WIRO_API}/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-api-key": wiro.key, "x-nonce": nonce, "x-signature": signature },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(15_000),
  });
  const j = await r.json().catch(() => ({}));
  const err = j.errors?.map((e) => e.message || e).join("; ");
  if (!r.ok || !j.result) throw new HttpError(502, `Wiro: ${err || r.status}`);
  return j;
}
// Returns { task } when started, { busy: true } when Wiro's one-task-at-a-time limit is hit.
async function wiroStart(wiro, spec) {
  try {
    const j = await wiroCall(wiro, `Run/${spec.model}`, { outputFormat: "jpeg", watermark: "false", ...spec.params });
    return { task: String(j.taskid) };
  } catch (e) {
    if (/concurrent/i.test(e.message)) return { busy: true };
    throw e;
  }
}
// Returns { url } when done, { failed } when it ended without an image, {} while running.
async function wiroCheck(wiro, task) {
  const j = await wiroCall(wiro, "Task/Detail", { taskid: task });
  const t = j.tasklist?.[0] || {};
  const url = t.outputs?.find((o) => o.contenttype?.startsWith("image/") || /\.(jpe?g|png|webp)$/i.test(o.url || ""))?.url;
  if (t.status === "task_postprocess_end" || t.status === "task_cancel") {
    return t.pexit === "0" && url ? { url } : { failed: `Wiro task ended: ${t.status} ${t.pexit ?? ""}` };
  }
  return {};
}

const KEEP_FACE = "keep their faces, hair and features exactly the same, as a brand-new photo, not the reference photos' poses, clothes or backgrounds.";

// All Wiro photos use Seedream 5 Pro (uncensored): the best likeness and realism.
// 1k is $0.045 a photo, 2k $0.09; in-person backgrounds change every reply, so 1k.
const WIRO_MODEL = "bytedance/seedream-v5-pro-uncensored";

// In-person background, with the character's profile picture as the face.
function wiroInPerson(c, prompt) {
  const face = httpsUrl(c.avatar);
  return spec(WIRO_MODEL, {
    prompt: face ? `Use the person in the reference image: ${KEEP_FACE} ${prompt}` : prompt,
    ...(face ? { inputImage: [face] } : {}),
    resolution: "1k", aspectRatio: "9:16",
  });
}

// A photo with both the character and the user, using both faces as references.
function wiroTogether(c, userName, scene, myOutfit) {
  const charFace = httpsUrl(c.avatar);
  const refs = charFace ? [charFace, ME.photo] : [ME.photo];
  const who = charFace
    ? `The first reference image is ${c.name}; the second is ${userName}.`
    : `The reference image is ${userName}.`;
  const camera = /selfie/i.test(scene) ? REALISM_PHONE : REALISM_FILM;
  return spec(WIRO_MODEL, {
    prompt: `${who} Show both of them together and ${KEEP_FACE} ${scene.replace(/\.?$/, ".")} ` +
      `${c.name} is an adult: ${c.appearance?.trim() || c.name}. ${userName}: ${ME.appearance}${myOutfit ? `, wearing ${myOutfit}` : ""}. ${REALISM_LIGHT} ${camera}`,
    inputImage: refs,
    resolution: "2k", aspectRatio: "3:4",
  });
}

// A chat photo of the character alone: Seedream 5.5 with their profile picture as the face.
function wiroSolo(c, prompt) {
  const face = httpsUrl(c.avatar);
  if (!face) return null; // nothing to lock the face to: Pollinations is as good
  return spec(WIRO_MODEL, {
    prompt: `Use the person in the reference image: ${KEEP_FACE} ${prompt}`,
    inputImage: [face], resolution: "2k", aspectRatio: "3:4",
  });
}

const spec = (model, params) => ({ model, params });
const httpsUrl = (u) => (typeof u === "string" && u.startsWith("https://") ? u : "");

async function uploadMedia(auth, buf, contentType) {
  const r = await fetch(`${MEDIA}/upload`, {
    method: "POST",
    headers: { ...auth, "Content-Type": contentType, "Content-Length": String(buf.byteLength) },
    body: buf,
  });
  if (!r.ok) throw await upstreamError(r);
  return (await r.json()).url;
}

async function makePhoto(auth, c, scene, { width = 768, height = 1024, inPerson = false } = {}) {
  const seed = Math.floor(Math.random() * 2147483647);
  const qs = new URLSearchParams({ model: PHOTO_MODEL, width, height, seed });
  const r = await fetch(`${GEN}/image/${encodeURIComponent(photoPrompt(c, scene, inPerson))}?${qs}`, { headers: auth });
  if (!r.ok) throw await upstreamError(r);
  const type = r.headers.get("content-type") || "image/jpeg";
  if (!type.startsWith("image/")) throw new HttpError(502, "Image generation failed");
  return uploadMedia(auth, await r.arrayBuffer(), type);
}

// ---------- characters ----------
const CHARACTER_FIELDS = {
  name: 80, avatar: 500, bio: 2000, appearance: 2000, personality: 3000, tendencies: 3000,
  backstory: 4000, relationship: 1000, style: 1500, memory: 4000, photoStyle: 500, greeting: 1000, model: 200, voice: 40,
  address: 200, home: 1500, homeAt: 40,
};
function cleanCharacter(id, body) {
  const c = { id };
  for (const [k, max] of Object.entries(CHARACTER_FIELDS)) c[k] = str(body[k], max);
  if (!c.name.trim()) throw new HttpError(400, "Name is required");
  if (c.avatar && !c.avatar.startsWith("https://")) c.avatar = "";
  c.learnedAt = Number(body.learnedAt) || 0;
  c.createdAt = Number(body.createdAt) || Date.now();
  c.updatedAt = Date.now();
  return c;
}

function cleanMessages(list) {
  if (!Array.isArray(list)) throw new HttpError(400, "messages must be an array");
  return list.slice(-2000).map((m) => {
    const role = ["assistant", "event"].includes(m.role) ? m.role : "user";
    const out = { id: str(m.id, 64), role, time: Number(m.time) || Date.now() };
    if (m.text) out.text = str(m.text, 8000);
    if (m.inPerson) out.inPerson = true;
    if (m.initiated) out.initiated = true;
    if (m.voice && typeof m.voice === "object") {
      out.voice = {};
      if (typeof m.voice.url === "string" && m.voice.url.startsWith("https://")) out.voice.url = m.voice.url;
      if (m.voice.error) out.voice.error = str(m.voice.error, 300);
    }
    if (m.scene) out.scene = str(m.scene, 1000);
    if (m.photo && typeof m.photo === "object") {
      out.photo = { scene: str(m.photo.scene, 1000) };
      if (typeof m.photo.url === "string" && m.photo.url.startsWith("https://")) out.photo.url = m.photo.url;
      if (m.photo.error) out.photo.error = str(m.photo.error, 300);
      if (m.photo.job && typeof m.photo.job === "object") out.photo.job = { task: str(m.photo.job.task, 40), started: Number(m.photo.job.started) || 0 };
    }
    return out;
  });
}

// In-person state: whether you're together, and the current background photo.
function cleanPerson(p) {
  if (!p || typeof p !== "object" || !p.active) return null;
  return {
    active: true,
    sceneUrl: typeof p.sceneUrl === "string" && p.sceneUrl.startsWith("https://") ? p.sceneUrl : "",
    scene: str(p.scene, 1000),
    since: Math.max(0, Math.min(99, Number(p.since) || 0)),
    place: str(p.place, 60),
  };
}

// ---------- learning ----------
// Profile fields the character "learns": updated from the conversation by a
// model that reads the profile plus the messages since the last update.
const LEARN_FIELDS = {
  memory: "Things to remember: a concise bullet list of what matters for the future — facts the user shared about themselves (job, family, likes, plans, worries), things you did together, promises, plans, inside jokes, and anything you told them about yourself that you must stay consistent with. Merge with the existing list, drop trivia, keep it under about 2500 characters.",
  relationship: "Relationship with the user: 1-3 sentences on where the relationship stands now and how it feels, updated if it has changed.",
  tendencies: "Tendencies and habits: the existing list, plus new habits, preferences or quirks the character has shown or revealed. Keep what's there unless the conversation contradicts it.",
};

function learnPrompt(c, settings, messages) {
  const user = settings.userName || "the user";
  const transcript = messages.map((m) =>
    m.role === "event" ? `(${m.text})`
      : `${m.role === "user" ? user : c.name}: ${m.text || ""}${m.photo?.scene ? ` [sent a photo: ${m.photo.scene}]` : ""}`).join("\n");
  return [
    `You keep the character profile of ${c.name} up to date for an ongoing role-play chat with ${user}. Read the profile and the new part of the conversation, then update these fields:`,
    ...Object.entries(LEARN_FIELDS).map(([k, d]) => `- "${k}": ${d}`),
    "",
    "Current profile:",
    `Name: ${c.name}`,
    ...[["Who they are", c.bio], ["Personality", c.personality], ...Object.keys(LEARN_FIELDS).map((k) => [k, c[k]])]
      .map(([k, v]) => `${k}: ${v?.trim() || "(empty)"}`),
    "",
    "New conversation:",
    transcript,
    "",
    'Reply with only a JSON object with the keys "memory", "relationship" and "tendencies", each holding the full new text of that field (plain text, bullets as "- " lines). Copy a field unchanged if nothing new was learned for it.',
  ].join("\n");
}

function parseJsonObject(text) {
  const start = text.indexOf("{"), end = text.lastIndexOf("}");
  if (start < 0 || end <= start) return null;
  try { return JSON.parse(text.slice(start, end + 1)); } catch { return null; }
}

// ---------- router ----------
export async function handleApi(req, { key, store, wiro }) {
  try {
    if (!key || !key.startsWith("sk_")) throw new HttpError(500, "Server is missing POLLINATIONS_KEY");
    const auth = { Authorization: `Bearer ${key}` };
    const { pathname } = new URL(req.url);
    const body = req.method === "POST" || req.method === "PUT"
      ? await req.json().catch(() => { throw new HttpError(400, "Invalid JSON"); })
      : null;

    if (req.method === "GET" && pathname === "/api/models") return json(200, await textModels(auth));

    if (pathname === "/api/settings") {
      if (req.method === "GET") return json(200, (await store.get("settings")) || {});
      if (req.method === "PUT") {
        const s = { userName: str(body.userName, 80), userAbout: str(body.userAbout, 2000), defaultModel: str(body.defaultModel, 200),
          homeAddress: str(body.homeAddress, 200), home: str(body.home, 1500), homeAt: str(body.homeAt, 40) };
        await store.set("settings", s);
        return json(200, s);
      }
    }

    if (req.method === "GET" && pathname === "/api/characters") {
      const keys = await store.list("characters/");
      const items = await Promise.all(keys.map(async (k) => {
        const id = k.slice("characters/".length);
        const [c, chat] = await Promise.all([store.get(k), store.get(`chats/${id}`)]);
        const last = chat?.messages?.at(-1);
        return c && {
          ...c,
          last: last ? { text: last.text?.replace(/\[(?:PHOTO|SCENE):[^\]]*\]?/gi, "").trim() || (last.photo ? "📷 Photo" : ""), role: last.role, time: last.time } : null,
        };
      }));
      return json(200, items.filter(Boolean).sort((a, b) => (b.last?.time || b.updatedAt) - (a.last?.time || a.updatedAt)));
    }

    let m = pathname.match(/^\/api\/characters\/([^/]+)$/);
    if (m) {
      if (!validId(m[1])) throw new HttpError(400, "Bad id");
      if (req.method === "PUT") {
        const c = cleanCharacter(m[1], body);
        await store.set(`characters/${m[1]}`, c);
        return json(200, c);
      }
      if (req.method === "DELETE") {
        await Promise.all([store.del(`characters/${m[1]}`), store.del(`chats/${m[1]}`), store.del(`backups/${m[1]}`), store.del(`gallery/${m[1]}`)]);
        return json(200, { ok: true });
      }
    }

    m = pathname.match(/^\/api\/chats\/([^/]+)$/);
    if (m) {
      if (!validId(m[1])) throw new HttpError(400, "Bad id");
      if (req.method === "GET") return json(200, (await store.get(`chats/${m[1]}`)) || { messages: [] });
      if (req.method === "POST" && body.restore) {
        const backup = await store.get(`backups/${m[1]}`);
        if (!backup) throw new HttpError(404, "No earlier conversation saved");
        const cur = await store.get(`chats/${m[1]}`);
        await store.set(`chats/${m[1]}`, backup);
        if (cur) await store.set(`backups/${m[1]}`, cur);
        return json(200, backup);
      }
      if (req.method === "PUT") {
        const chat = { messages: cleanMessages(body.messages), person: cleanPerson(body.person), updatedAt: Date.now() };
        // Before a save that drops most of a conversation (e.g. "start over"),
        // keep the old version as a backup so it can be restored.
        const old = await store.get(`chats/${m[1]}`);
        if (old?.messages?.length > 4 && chat.messages.length < old.messages.length / 2) {
          await store.set(`backups/${m[1]}`, old);
        }
        await store.set(`chats/${m[1]}`, chat);
        return json(200, { ok: true });
      }
    }

    // Stream a character's reply. The browser parses OpenAI-style SSE chunks.
    if (req.method === "POST" && pathname === "/api/reply") {
      const c = body.character || {};
      if (!str(c.name)) throw new HttpError(400, "character is required");
      const settings = (await store.get("settings")) || {};
      const model = str(body.model, 200) || c.model || settings.defaultModel || "mistralai/mistral-large-4";
      const inPerson = !!body.inPerson;
      const ctx = {
        place: body.place?.name ? { name: str(body.place.name, 100), about: str(body.place.about, 500) } : null,
        outfit: str(body.outfit, 300), myOutfit: str(body.myOutfit, 300),
      };
      const messages = [
        { role: "system", content: systemPrompt(c, settings, str(body.localTime, 100), inPerson, ctx) },
        ...historyMessages(Array.isArray(body.messages) ? body.messages : []),
      ];
      if (body.initiate) {
        // The character speaks first instead of waiting to be spoken to.
        const user = settings.userName || "they";
        const gap = str(body.gap, 60) || "a while";
        messages.push({ role: "system", content: inPerson
          ? `There's been a pause of ${gap} and ${user} hasn't said anything. Take the initiative: say or do something yourself — react to where you are, start a new topic, ask them something, tease them, suggest doing something or going somewhere. Don't remark on the silence unless it fits naturally.`
          : `${user} hasn't messaged for ${gap}. Message them first on your own initiative, like a real person would: follow up on something you talked about, tell them what you're up to (a photo is fine if it fits), ask a question, or start something new. Don't complain that they've been quiet unless it really fits.` });
        messages.push({ role: "system", content: "Say something new: don't repeat or rephrase anything from your previous messages, including questions they haven't answered yet." });
      }
      if (body.wantPhoto && !inPerson) {
        messages.push({ role: "system", content: "They are asking you for a photo right now. Your reply must include exactly one [PHOTO: ...] line." });
      }
      // Some models answer as an assistant ("I can continue the role-play…") when the
      // conversation ends on a system note, e.g. arriving somewhere from the map.
      // Always end on a user turn that asks for the character's next line.
      if (messages.at(-1).role !== "user") {
        const event = [...messages].reverse().find((x) => x.role !== "system" || x.content.startsWith("("));
        const what = event?.role === "system" ? `${event.content.slice(1, -1)}. ` : "";
        messages.push({ role: "user", content: `(${what}Reply now as ${c.name}, fully in character, with what ${c.name} says${inPerson ? " and does" : ""} next. No narration about the story or role-play, no offers of help, no questions about what I'd like to do.)` });
      }
      const r = await fetch(`${GEN}/v1/chat/completions`, {
        method: "POST",
        headers: { ...auth, "Content-Type": "application/json" },
        body: JSON.stringify({ model, messages, stream: true, temperature: 0.9 }),
      });
      if (!r.ok) throw await upstreamError(r);
      return new Response(r.body, { headers: { "Content-Type": "text/event-stream", "Cache-Control": "no-cache" } });
    }

    // Photos. Face-locked ones run on Wiro as a background task: /api/photo starts
    // it and returns a job, and the page calls /api/photo/check every few seconds
    // with the same body plus the job until there's a url. Pollinations is the
    // fallback (no Wiro keys, no face to lock to, a Wiro error or a stuck task).
    if (req.method === "POST" && (pathname === "/api/photo" || pathname === "/api/photo/check")) {
      const c = body.character || {};
      const scene = str(body.scene, 1000).trim();
      if (!scene) throw new HttpError(400, "scene is required");
      const size = body.inPerson ? { width: 768, height: 1344, inPerson: true } : body.square ? { width: 768, height: 768 } : undefined;
      // Does the photo include the user? Characters mention them by name when it does.
      const userName = ((await store.get("settings")) || {}).userName?.trim() || "";
      const withUser = !!(!body.square && !body.inPerson && userName &&
        new RegExp(`\\b${userName.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "i").test(scene));
      const plan = !wiro?.key || !wiro?.secret ? null
        : body.inPerson ? wiroInPerson(c, photoPrompt(c, scene, true))
        : withUser ? wiroTogether(c, userName, scene, str(body.myOutfit, 300))
        : !body.square ? wiroSolo(c, photoPrompt(c, scene, false)) : null;
      const job = pathname === "/api/photo/check" && body.job && typeof body.job === "object"
        ? { task: str(body.job.task, 40), started: Number(body.job.started) || Date.now() } : null;
      const age = job ? Date.now() - job.started : 0;

      const done = async (url) => {
        // Keep chat and in-person photos in the character's gallery (not avatars).
        if (!body.square && validId(str(c.id, 64))) {
          const g = (await store.get(`gallery/${c.id}`)) || { items: [], hidden: [] };
          if (!g.items.some((x) => x.url === url)) g.items.push({ url, scene, inPerson: !!body.inPerson, time: Date.now() });
          await store.set(`gallery/${c.id}`, g);
        }
        return json(200, { url, withUser });
      };
      const fallback = async (why) => {
        if (why) console.error("Wiro failed, using Pollinations:", why);
        return done(await makePhoto(auth, c, withUser ? `${scene} With them: ${userName}, ${ME.appearance}.` : scene, size));
      };
      if (!plan) return fallback();
      try {
        if (job?.task) {
          const r = await wiroCheck(wiro, job.task);
          if (r.url) return done(r.url);
          if (r.failed) return fallback(r.failed);
          if (age > 180_000) return fallback("Wiro task took too long");
          return json(200, { job });
        }
        // Not started yet (or Wiro was busy with another photo): start it.
        if (age > 90_000) return fallback("Wiro stayed busy");
        const r = await wiroStart(wiro, plan);
        return json(200, { job: { task: r.task || "", started: job?.started || Date.now() } });
      } catch (e) {
        return fallback(e.message);
      }
    }

    // A voice note: ElevenLabs speech via Pollinations, stored on the media host.
    if (req.method === "POST" && pathname === "/api/voice") {
      const text = str(body.text, 1500).trim();
      if (!text) throw new HttpError(400, "text is required");
      const voice = VOICES.includes(body.voice) ? body.voice : "sarah";
      const r = await fetch(`${GEN}/v1/audio/speech`, {
        method: "POST",
        headers: { ...auth, "Content-Type": "application/json" },
        body: JSON.stringify({ model: VOICE_MODEL, voice, input: text }),
      });
      if (!r.ok) throw await upstreamError(r);
      return json(200, { url: await uploadMedia(auth, Buffer.from(await r.arrayBuffer()), "audio/mpeg") });
    }

    // Game state (map, quests, bank, wardrobe): kept as one document, logic lives in the page.
    if (pathname === "/api/game") {
      if (req.method === "GET") return json(200, (await store.get("game")) || {});
      if (req.method === "PUT") {
        const g = body && typeof body === "object" ? body : {};
        if (JSON.stringify(g).length > 200_000) throw new HttpError(413, "Game state too large");
        await store.set("game", g);
        return json(200, { ok: true });
      }
    }

    // A character's photos: everything saved to the gallery, plus any photos
    // already in the conversation from before the gallery existed.
    m = pathname.match(/^\/api\/gallery\/([^/]+)$/);
    if (m) {
      if (!validId(m[1])) throw new HttpError(400, "Bad id");
      const g = (await store.get(`gallery/${m[1]}`)) || { items: [], hidden: [] };
      if (req.method === "POST" && body.remove) {
        const url = str(body.remove, 500);
        g.items = g.items.filter((x) => x.url !== url);
        if (url && !g.hidden.includes(url)) g.hidden.push(url);
        await store.set(`gallery/${m[1]}`, g);
        return json(200, { ok: true });
      }
      if (req.method === "GET") {
        const chat = (await store.get(`chats/${m[1]}`)) || {};
        const seen = new Set(g.hidden), items = [];
        const add = (x) => { if (x.url && !seen.has(x.url)) { seen.add(x.url); items.push(x); } };
        g.items.forEach(add);
        for (const msg of chat.messages || []) if (msg.photo?.url) add({ url: msg.photo.url, scene: msg.photo.scene, inPerson: false, time: msg.time });
        if (chat.person?.sceneUrl) add({ url: chat.person.sceneUrl, scene: chat.person.scene, inPerson: true, time: chat.updatedAt });
        return json(200, items.sort((a, b) => b.time - a.time));
      }
    }

    if (req.method === "POST" && pathname === "/api/learn") {
      const id = str(body.id, 64);
      if (!validId(id)) throw new HttpError(400, "Bad id");
      const [c, chat, settings] = await Promise.all([store.get(`characters/${id}`), store.get(`chats/${id}`), store.get("settings")]);
      if (!c) throw new HttpError(404, "No such character");
      const fresh = (chat?.messages || []).filter((m) => m.time > (c.learnedAt || 0) && (m.text || m.photo)).slice(-80);
      if (fresh.length < 2) return json(200, { character: c, changed: [] });
      const model = c.model || settings?.defaultModel || "mistralai/mistral-large-4";
      const r = await fetch(`${GEN}/v1/chat/completions`, {
        method: "POST",
        headers: { ...auth, "Content-Type": "application/json" },
        body: JSON.stringify({ model, temperature: 0.3, messages: [{ role: "user", content: learnPrompt(c, settings || {}, fresh) }] }),
      });
      if (!r.ok) throw await upstreamError(r);
      const content = (await r.json()).choices?.[0]?.message?.content;
      const text = typeof content === "string" ? content
        : Array.isArray(content) ? content.map((p) => (p?.type === "text" ? p.text || "" : "")).join("") : "";
      const out = parseJsonObject(text);
      if (!out) throw new HttpError(502, "The model didn't return a profile update");
      const changed = [];
      for (const k of Object.keys(LEARN_FIELDS)) {
        const v = typeof out[k] === "string" ? out[k].trim().slice(0, CHARACTER_FIELDS[k]) : "";
        if (v && v !== (c[k] || "").trim()) { c[k] = v; changed.push(k); }
      }
      c.learnedAt = fresh.at(-1).time;
      c.updatedAt = Date.now();
      await store.set(`characters/${id}`, c);
      return json(200, { character: c, changed });
    }

    if (req.method === "POST" && pathname === "/api/upload") {
      // body: { data: base64 data URL } — small avatar images only
      const match = /^data:(image\/[a-z+.-]+);base64,(.+)$/.exec(str(body.data, 6_000_000));
      if (!match) throw new HttpError(400, "Expected an image data URL");
      return json(200, { url: await uploadMedia(auth, Buffer.from(match[2], "base64"), match[1]) });
    }

    throw new HttpError(404, "Not found");
  } catch (err) {
    const status = err instanceof HttpError && err.status >= 400 && err.status < 600 ? err.status : 500;
    if (status >= 500) console.error(err);
    return json(status, { error: err.message || "Server error" });
  }
}

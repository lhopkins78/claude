// Auckland map mode: places to meet up, quests that unlock more of them,
// shops for outfits and a bank account that pays for it all.
// Uses the page's shared helpers (state, api, el, $, toast, openChat, meet, ...).

const PLACES = [
  { id: "ponsonby", name: "Ponsonby Road", emoji: "☕", lat: -36.8560, lng: 174.7445, cost: 15, about: "a busy café strip on Ponsonby Road, flat whites at a pavement table under the plane trees" },
  { id: "viaduct", name: "Viaduct Harbour", emoji: "🍸", lat: -36.8430, lng: 174.7590, cost: 45, about: "a waterfront bar at the Viaduct, superyachts and harbour lights" },
  { id: "britomart", name: "Britomart", emoji: "🍜", lat: -36.8445, lng: 174.7685, cost: 35, about: "a buzzing restaurant in the Britomart precinct, brick laneways and fairy lights" },
  { id: "newmarket", name: "Newmarket", emoji: "🛍️", lat: -36.8700, lng: 174.7780, cost: 0, shop: "casual", about: "the shops and boutiques of Broadway in Newmarket" },
  { id: "cornwall", name: "Cornwall Park", emoji: "🌳", lat: -36.8935, lng: 174.7840, cost: 20, about: "a picnic rug under the huge old trees of Cornwall Park, sheep grazing nearby, One Tree Hill rising behind" },
  { id: "maungawhau", name: "Maungawhau / Mt Eden", emoji: "⛰️", lat: -36.8765, lng: 174.7640, cost: 0, about: "the summit of Maungawhau / Mt Eden beside the grassy crater, the whole city and harbour spread out below" },
  { id: "missionbay", name: "Mission Bay", emoji: "🏖️", lat: -36.8475, lng: 174.8320, cost: 25, about: "the beach at Mission Bay, the fountain and pōhutukawa trees, Rangitoto across the water, ice creams from the kiosk" },
  { id: "devonport", name: "Devonport", emoji: "⛴️", lat: -36.8300, lng: 174.7960, cost: 25, about: "Devonport after the ferry ride, its old villas and a walk up North Head" },
  { id: "commercialbay", name: "Commercial Bay", emoji: "💎", lat: -36.8455, lng: 174.7660, cost: 0, shop: "luxury", about: "the designer boutiques of Commercial Bay" },
  { id: "takapuna", name: "Takapuna Beach", emoji: "🌊", lat: -36.7875, lng: 174.7735, cost: 30, about: "Takapuna Beach on the North Shore, a beachfront café and Rangitoto on the horizon" },
  { id: "domain", name: "Auckland Domain", emoji: "🏛️", lat: -36.8600, lng: 174.7775, cost: 15, about: "the Auckland Domain, the Wintergardens glasshouses and the museum on the hill" },
  { id: "kroad", name: "Karangahape Road", emoji: "🎶", lat: -36.8590, lng: 174.7570, cost: 50, about: "a late night on K Road, a dim bar with live music and neon" },
  { id: "skytower", name: "Sky Tower", emoji: "🗼", lat: -36.8485, lng: 174.7622, cost: 60, about: "the revolving restaurant at the top of the Sky Tower, the city lights far below" },
  { id: "piha", name: "Piha", emoji: "🏄", lat: -36.9545, lng: 174.4695, cost: 40, about: "wild black-sand Piha beach on the west coast, Lion Rock and crashing surf" },
  { id: "waiheke", name: "Waiheke Island", emoji: "🍷", lat: -36.7930, lng: 175.0860, cost: 150, about: "a vineyard terrace on Waiheke Island, wine tasting looking out over the Hauraki Gulf" },
];

const SHOP = {
  casual: [
    { id: "sundress", name: "Floral sundress", price: 85, wear: "a light floral sundress", for: "her" },
    { id: "linen", name: "Linen shirt", price: 60, wear: "a relaxed white linen shirt" },
    { id: "denim", name: "Denim jacket", price: 90, wear: "a faded denim jacket" },
    { id: "knit", name: "Knit jumper", price: 75, wear: "a chunky cream knit jumper" },
    { id: "swim", name: "Swimwear", price: 70, wear: "swimwear" },
    { id: "active", name: "Activewear", price: 95, wear: "fitted black activewear" },
  ],
  luxury: [
    { id: "slip", name: "Black silk slip dress", price: 220, wear: "a black silk slip dress", for: "her" },
    { id: "suit", name: "Navy tailored suit", price: 450, wear: "a sharp navy tailored suit" },
    { id: "cocktail", name: "Red cocktail dress", price: 240, wear: "a fitted red cocktail dress", for: "her" },
    { id: "leather", name: "Leather jacket", price: 320, wear: "a black leather jacket" },
    { id: "lingerie", name: "Silk lingerie set", price: 160, wear: "a silk lingerie set" },
  ],
};
const ITEMS = Object.fromEntries(Object.values(SHOP).flat().map((x) => [x.id, x]));

const QUESTS = [
  { id: "firstdate", name: "First date", hint: "Meet up with someone", test: (s) => s.meetups >= 1, reward: 100, unlock: ["cornwall"] },
  { id: "picnic", name: "Picnic in the park", hint: "Go to Cornwall Park", test: (s) => s.visits.cornwall, reward: 80, unlock: ["maungawhau"] },
  { id: "summit", name: "Top of the city", hint: "Climb Maungawhau / Mt Eden", test: (s) => s.visits.maungawhau, reward: 100, unlock: ["missionbay", "devonport"] },
  { id: "treat", name: "Treat them", hint: "Buy someone an outfit", test: (s) => s.gifts >= 1, reward: 50, unlock: ["commercialbay"] },
  { id: "beach", name: "Beach day", hint: "Go to Mission Bay", test: (s) => s.visits.missionbay, reward: 120, unlock: ["takapuna", "domain"] },
  { id: "selfie", name: "Say cheese", hint: "Get a photo of the two of you", test: (s) => s.selfies >= 1, reward: 80, unlock: ["kroad"] },
  { id: "regulars", name: "Regulars", hint: "Meet up 5 times", test: (s) => s.meetups >= 5, reward: 150, unlock: ["skytower"] },
  { id: "skyhigh", name: "Sky high", hint: "Dinner at the Sky Tower", test: (s) => s.visits.skytower, reward: 150, unlock: ["piha"] },
  { id: "westcoast", name: "West coast", hint: "Road trip to Piha", test: (s) => s.visits.piha, reward: 200, unlock: ["waiheke"] },
  { id: "island", name: "Island life", hint: "Take the ferry to Waiheke", test: (s) => s.visits.waiheke, reward: 300, unlock: [] },
  { id: "chatter", name: "Chatterbox", hint: "Send 100 messages", test: (s) => s.messages >= 100, reward: 100, unlock: [] },
  { id: "nightin", name: "Night in", hint: "Invite someone over to your place", test: (s) => s.homes?.mine, reward: 60, unlock: [] },
  { id: "theirplace", name: "Their place", hint: "Visit someone at their home", test: (s) => s.homes?.theirs, reward: 60, unlock: [] },
  { id: "explorer", name: "Explorer", hint: "Visit 8 different places", test: (s) => Object.keys(s.visits).length >= 8, reward: 250, unlock: [] },
];
const UNLOCKED_BY = {};
for (const q of QUESTS) for (const p of q.unlock) UNLOCKED_BY[p] = q;

const PAYDAY = 60, PAYDAY_MAX_DAYS = 7, START_BALANCE = 300;
const money = (n) => "$" + Math.round(n).toLocaleString();

// ---------- state ----------
let game = null, gameTimer = null;
function freshGame() {
  return {
    balance: START_BALANCE, lastPay: Date.now(), unlocked: ["ponsonby", "viaduct", "britomart", "newmarket"], done: [],
    stats: { meetups: 0, visits: {}, gifts: 0, messages: 0, selfies: 0 },
    wardrobe: {}, outfit: {}, log: [{ text: "Opening balance", amount: START_BALANCE, time: Date.now() }],
  };
}
async function loadGame() {
  if (game) return game;
  const g = await api("/api/game").catch(() => null);
  game = g && g.stats ? g : freshGame();
  game.stats.visits ||= {};
  payday();
  return game;
}
function saveGame() {
  clearTimeout(gameTimer);
  gameTimer = setTimeout(() => api("/api/game", { method: "PUT", body: game }).catch((e) => console.error("game save failed", e)), 400);
}
function txn(text, amount) {
  game.balance += amount;
  game.log.unshift({ text, amount, time: Date.now() });
  game.log.length = Math.min(game.log.length, 100);
  saveGame();
  updateBalance();
}
function payday() {
  const days = Math.floor((Date.now() - game.lastPay) / 864e5);
  if (days < 1) return;
  const n = Math.min(days, PAYDAY_MAX_DAYS);
  game.lastPay += days * 864e5;
  txn(n === 1 ? "Pay day" : `Pay day ×${n}`, n * PAYDAY);
  toast(`💰 Pay day! +${money(n * PAYDAY)}`);
}

// Quests are checked whenever something counts towards one.
function checkQuests() {
  for (const q of QUESTS) {
    if (game.done.includes(q.id) || !q.test(game.stats)) continue;
    game.done.push(q.id);
    for (const p of q.unlock) if (!game.unlocked.includes(p)) game.unlocked.push(p);
    txn(`Quest: ${q.name}`, q.reward);
    const names = q.unlock.map((p) => PLACES.find((x) => x.id === p).name);
    toast(`🏆 ${q.name} complete! +${money(q.reward)}${names.length ? ` · Unlocked ${names.join(", ")}` : ""}`);
  }
  saveGame();
  if (map) drawMarkers();
}
// Called by the chat page: "message", "selfie".
async function gameEvent(kind) {
  if (!game) await loadGame().catch(() => null);
  if (!game) return;
  if (kind === "message") game.stats.messages++;
  if (kind === "selfie") game.stats.selfies++;
  checkQuests();
}

// ---------- homes ----------
// Your home (from Settings) and each character's (from their profile), placed on
// the map by looking the address up on OpenStreetMap, or with Move pin.
const CENTRE = [-36.862, 174.77];
function parseAt(v) {
  const m = /^(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)$/.exec(v || "");
  return m ? [+m[1], +m[2]] : null;
}
async function geocode(q) {
  try {
    const url = "https://nominatim.openstreetmap.org/search?" + new URLSearchParams({ q, format: "jsonv2", limit: "1", countrycodes: "nz", viewbox: "174.4,-36.6,175.2,-37.1" });
    const r = await fetch(url, { signal: AbortSignal.timeout(8000), headers: { Accept: "application/json" } });
    const [hit] = r.ok ? await r.json() : [];
    return hit ? `${(+hit.lat).toFixed(5)},${(+hit.lon).toFixed(5)}` : null;
  } catch { return null; }
}
function homes() {
  const st = state.settings || {}, list = [];
  if (st.homeAddress?.trim() || st.home?.trim() || st.homeAt)
    list.push({ id: "home:me", owner: "me", name: "your place", title: "🏠 Your place", at: parseAt(st.homeAt), address: st.homeAddress || "", about: st.home || "" });
  for (const c of state.characters) if (c.address?.trim() || c.home?.trim() || c.homeAt)
    list.push({ id: `home:${c.id}`, owner: c.id, name: `${c.name}'s place`, title: `🏡 ${c.name}'s place`, at: parseAt(c.homeAt), address: c.address || "", about: c.home || "", avatar: c.avatar });
  // Homes without a location wait in a ring around the city centre until moved.
  list.forEach((h, i) => { if (!h.at) { h.unset = true; h.at = [CENTRE[0] + 0.012 * Math.sin(i * 1.3), CENTRE[1] + 0.016 * Math.cos(i * 1.3)]; } });
  return list;
}
function findPlace(id) {
  return id ? PLACES.find((p) => p.id === id) || homes().find((h) => h.id === id) : null;
}

// What reply() sends so they know where you are and what you're wearing.
function placeCtx(placeId, forId) {
  const p = PLACES.find((x) => x.id === placeId);
  if (p) return { name: p.name, about: p.about };
  const h = homes().find((x) => x.id === placeId);
  if (!h) return null;
  const where = h.address ? ` (${h.address})` : "";
  if (h.owner === forId) return { name: `your own home${where}`, about: h.about || "your home" };
  if (h.owner === "me") return { name: `${state.settings.userName || "their"}'s home${where}`, about: h.about || "their home" };
  return { name: h.name + where, about: h.about || "a friend's home" };
}
function outfitText(who) {
  return (game && ITEMS[game.outfit?.[who]]?.wear) || "";
}

// ---------- map ----------
let map = null, layer = null, mapWith = null;
async function openMap(withId) {
  await loadGame();
  mapWith = withId || mapWith || state.current || state.characters[0]?.id || null;
  $("mapView").hidden = false;
  fillWith();
  updateBalance();
  if (!window.L) {
    $("mapEl").replaceChildren(el("div", { class: "note" }, "The map couldn't load — check your connection."));
    return;
  }
  if (!map) {
    map = L.map("mapEl", { zoomControl: false }).setView([-36.862, 174.77], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    L.control.zoom({ position: "bottomright" }).addTo(map);
    layer = L.layerGroup().addTo(map);
  }
  setTimeout(() => map.invalidateSize(), 50);
  drawMarkers();
}
function closeMap() { $("mapView").hidden = true; }
function fillWith() {
  const s = $("mapWith");
  s.replaceChildren(...state.characters.map((c) => el("option", { value: c.id }, c.name)));
  if (mapWith) s.value = mapWith;
}
function updateBalance() {
  if (game) for (const n of document.querySelectorAll(".balance")) n.textContent = money(game.balance);
}
function drawMarkers() {
  if (!map) return;
  layer.clearLayers();
  for (const p of PLACES) {
    const open = game.unlocked.includes(p.id), here = mapWith && state.person[mapWith]?.place === p.id;
    const icon = L.divIcon({ className: "pin" + (open ? "" : " locked") + (here ? " here" : ""), html: `<span>${open ? p.emoji : "🔒"}</span>`, iconSize: [40, 40], iconAnchor: [20, 20] });
    L.marker([p.lat, p.lng], { icon, title: p.name }).addTo(layer).bindPopup(() => popupFor(p), { minWidth: 220 });
  }
  for (const h of homes()) {
    const here = mapWith && state.person[mapWith]?.place === h.id;
    const face = el("span", {}, h.avatar ? "" : "🏠");
    if (h.avatar) face.style.backgroundImage = `url("${encodeURI(h.avatar)}")`;
    const html = el("div", {}, face, h.avatar ? el("i", {}, "🏠") : null);
    const icon = L.divIcon({ className: "pin home" + (h.unset ? " unset" : "") + (here ? " here" : ""), html, iconSize: [44, 44], iconAnchor: [22, 22] });
    L.marker(h.at, { icon, title: h.title.slice(2).trim(), zIndexOffset: 500 }).addTo(layer).bindPopup(() => homePopup(h), { minWidth: 220 });
  }
}
function homePopup(h) {
  const box = el("div", { class: "pop" }, el("b", {}, h.title));
  if (h.address) box.append(el("p", { class: "muted" }, h.address));
  if (h.about) box.append(el("p", { class: "muted" }, h.about));
  if (h.unset) box.append(el("p", { class: "muted" }, "📍 Location not set yet — use Move pin."));
  const c = state.characters.find((x) => x.id === (h.owner === "me" ? mapWith : h.owner));
  if (c) {
    const together = !!state.person[c.id];
    const label = h.owner === "me" ? (together ? `Head back to yours with ${c.name}` : `Invite ${c.name} over`)
      : together ? `Head back to ${c.name}'s` : `Visit ${c.name}`;
    box.append(el("button", { class: "btn", onclick: () => goTo(h, c) }, `${label} · free`));
  }
  box.append(el("button", { class: "btn ghost", onclick: () => pickHome(h) }, "📍 Move pin"));
  return box;
}
function pickHome(h) {
  map.closePopup();
  toast(`Tap the map where ${h.name} is`);
  $("mapEl").classList.add("picking");
  map.once("click", async (e) => {
    $("mapEl").classList.remove("picking");
    const homeAt = `${e.latlng.lat.toFixed(5)},${e.latlng.lng.toFixed(5)}`;
    try {
      if (h.owner === "me") state.settings = await api("/api/settings", { method: "PUT", body: { ...state.settings, homeAt } });
      else {
        const c = state.characters.find((x) => x.id === h.owner);
        Object.assign(c, await api(`/api/characters/${c.id}`, { method: "PUT", body: { ...c, homeAt } }));
      }
      drawMarkers();
      toast(`📍 Moved ${h.name}`);
    } catch (err) { toast(err.message); }
  });
}
function popupFor(p) {
  const c = state.characters.find((x) => x.id === mapWith);
  const box = el("div", { class: "pop" }, el("b", {}, `${p.emoji} ${p.name}`));
  if (!game.unlocked.includes(p.id)) {
    const q = UNLOCKED_BY[p.id];
    box.append(el("p", {}, "🔒 Locked"), el("p", { class: "muted" }, q ? `Quest “${q.name}”: ${q.hint}` : ""));
    return box;
  }
  box.append(el("p", { class: "muted" }, p.about[0].toUpperCase() + p.about.slice(1)));
  if (p.shop) {
    box.append(el("button", { class: "btn", onclick: () => openShop(p.shop) }, "Go shopping"));
    return box;
  }
  if (!c) return box.append(el("p", {}, "Create a character first.")), box;
  const together = !!state.person[c.id];
  const label = together ? `Head here with ${c.name}` : `Meet ${c.name} here`;
  box.append(el("button", { class: "btn", onclick: () => goTo(p, c) }, `${label} · ${p.cost ? money(p.cost) : "free"}`));
  return box;
}
async function goTo(p, c) {
  if (state.busy[c.id]) return toast(`${c.name} is busy typing…`);
  if (game.balance < (p.cost || 0)) return toast(`Not enough money (${money(game.balance)}). Complete quests or wait for pay day.`);
  if (p.cost) txn(`${p.name} with ${c.name}`, -p.cost);
  const fresh = !state.person[c.id];
  if (p.owner) {
    const k = p.owner === "me" ? "mine" : "theirs";
    (game.stats.homes ||= {})[k] = (game.stats.homes[k] || 0) + 1;
  } else game.stats.visits[p.id] = (game.stats.visits[p.id] || 0) + 1;
  if (fresh) game.stats.meetups++;
  checkQuests();
  closeMap();
  if (state.current !== c.id || !state.chats[c.id]) await openChat(c.id);
  if (!state.chats[c.id]) return;
  meet(p.id);
}
// A meet-up without a place (the 🤝 button's "they pick" option).
async function meetAnywhere() {
  const c = state.characters.find((x) => x.id === mapWith);
  if (!c) return;
  closeMap();
  if (state.current !== c.id || !state.chats[c.id]) await openChat(c.id);
  if (!state.chats[c.id] || state.person[c.id]) return;
  game.stats.meetups++;
  checkQuests();
  meet("");
}

// ---------- quests, bank ----------
function openQuests() {
  const box = $("questList");
  box.replaceChildren(...QUESTS.map((q) => {
    const done = game.done.includes(q.id);
    const places = q.unlock.map((p) => PLACES.find((x) => x.id === p)).map((p) => `${p.emoji} ${p.name}`).join(", ");
    return el("div", { class: "quest" + (done ? " done" : "") },
      el("div", { class: "qi" }, done ? "✅" : "⬜"),
      el("div", {}, el("b", {}, q.name), el("div", { class: "muted" }, q.hint),
        el("div", { class: "muted" }, `Reward ${money(q.reward)}${places ? ` · unlocks ${places}` : ""}`)));
  }));
  $("questsDlg").showModal();
}
function openBank() {
  const next = game.lastPay + 864e5;
  $("bankInfo").textContent = `Pay day: +${money(PAYDAY)} every day (next ${new Date(next).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" })}). Quests pay bonuses.`;
  $("bankLog").replaceChildren(...game.log.map((t) => el("div", { class: "txn" },
    el("div", {}, el("div", {}, t.text), el("div", { class: "muted" }, new Date(t.time).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }))),
    el("div", { class: t.amount < 0 ? "neg" : "pos" }, (t.amount < 0 ? "−" : "+") + money(Math.abs(t.amount))))));
  $("bankDlg").showModal();
}

// ---------- shops & wardrobe ----------
let shopKind = "casual";
function people() {
  return [...state.characters.map((c) => ({ id: c.id, name: c.name })), { id: "me", name: "Me" }];
}
function openShop(kind) {
  shopKind = kind;
  $("shopTitle").textContent = kind === "luxury" ? "💎 Commercial Bay" : "🛍️ Newmarket";
  const s = $("shopFor");
  s.replaceChildren(...people().map((p) => el("option", { value: p.id }, p.name)));
  s.value = mapWith && state.characters.some((c) => c.id === mapWith) ? mapWith : people()[0].id;
  renderShop();
  $("shopDlg").showModal();
}
function renderShop() {
  const who = $("shopFor").value;
  const owned = game.wardrobe[who] || [];
  $("shopItems").replaceChildren(...SHOP[shopKind].map((it) => {
    const has = owned.includes(it.id), wearing = game.outfit[who] === it.id;
    return el("div", { class: "shopitem" },
      el("div", {}, el("b", {}, it.name), el("div", { class: "muted" }, has ? (wearing ? "Wearing" : "Owned") : money(it.price))),
      has ? el("button", { class: "btn ghost", onclick: () => wear(who, wearing ? "" : it.id) }, wearing ? "Take off" : "Wear")
        : el("button", { class: "btn", onclick: () => buy(who, it) }, "Buy"));
  }));
  updateBalance();
}
async function buy(who, it) {
  if (game.balance < it.price) return toast(`Not enough money for ${it.name} (${money(game.balance)}).`);
  const name = people().find((p) => p.id === who)?.name;
  txn(`${it.name} for ${who === "me" ? "you" : name}`, -it.price);
  (game.wardrobe[who] ||= []).push(it.id);
  if (who !== "me") game.stats.gifts++;
  checkQuests();
  wear(who, it.id, true);
}
// Tell the character about it so the conversation knows.
async function wear(who, itemId, bought = false) {
  if (itemId) game.outfit[who] = itemId; else delete game.outfit[who];
  saveGame();
  renderShop();
  const it = ITEMS[itemId];
  if (!it) return;
  if (who === "me") return toast(`You're now wearing ${it.wear}`);
  const c = state.characters.find((x) => x.id === who);
  if (!state.chats[who]) {
    try { const chat = await api(`/api/chats/${who}`); state.chats[who] = chat.messages || []; state.person[who] = chat.person || null; } catch { return; }
  }
  state.chats[who].push({ id: uid(), role: "event", inPerson: !!state.person[who] || undefined, time: Date.now(),
    text: bought ? `You bought ${c.name} ${it.wear}, and they're wearing it` : `${c.name} changed into ${it.wear}` });
  saveChat(who);
  refresh(who);
  toast(bought ? `🎁 Bought ${it.name} for ${c.name}` : `${c.name} is wearing ${it.wear}`);
}
function openWardrobe() {
  openShop(shopKind);
  $("shopTitle").textContent = "👗 Wardrobe";
  const who = $("shopFor").value;
  renderWardrobe(who);
}
function renderWardrobe() {
  const who = $("shopFor").value, owned = game.wardrobe[who] || [];
  $("shopItems").replaceChildren(...(owned.length ? owned.map((id) => {
    const it = ITEMS[id], wearing = game.outfit[who] === id;
    return el("div", { class: "shopitem" }, el("div", {}, el("b", {}, it.name), el("div", { class: "muted" }, wearing ? "Wearing" : "Owned")),
      el("button", { class: "btn ghost", onclick: () => { wear(who, wearing ? "" : id); renderWardrobe(); } }, wearing ? "Take off" : "Wear"));
  }) : [el("p", { class: "muted" }, "Nothing here yet — buy clothes at Newmarket or Commercial Bay.")]));
}

// ---------- wiring ----------
$("mapBtn").addEventListener("click", () => openMap());
$("mapClose").addEventListener("click", closeMap);
$("mapWith").addEventListener("change", (e) => { mapWith = e.target.value; drawMarkers(); map?.closePopup(); });
$("mapAnywhere").addEventListener("click", meetAnywhere);
$("questsBtn").addEventListener("click", openQuests);
$("bankBtn").addEventListener("click", openBank);
$("wardrobeBtn").addEventListener("click", openWardrobe);
$("shopFor").addEventListener("change", () => ($("shopTitle").textContent === "👗 Wardrobe" ? renderWardrobe() : renderShop()));
loadGame().catch(() => {});

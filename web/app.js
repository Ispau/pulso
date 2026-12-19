// Pulso · interfaz web. Sin dependencias: habla con la API de /api.
const $app = document.getElementById("app");
const $toast = document.getElementById("toast");

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const eur = (v) => v.toLocaleString("es-ES", { maximumFractionDigits: 0 }) + " €";
const fmtDate = (iso) => new Date(iso + "T00:00:00").toLocaleDateString("es-ES", { day: "numeric", month: "short" }).replace(".", "");

const PULSE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12h4l3-7 4 14 3-7h6"/></svg>';
const ICON = (d, size = 20) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
const I = {
  back: "M15 6l-6 6 6 6", next: "M9 6l6 6-6 6", search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4",
  out: "M7 17L17 7M9 7h8v8", shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4",
};
const CAT_ICON = {
  moviles: "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM11 18h2",
  portatiles: "M4 5h16v10H4zM2 19h20",
  auriculares: "M4 15v-3a8 8 0 0 1 16 0v3M3 14h4v6H3zM17 14h4v6h-4z",
  relojes: "M9 2h6l1 4H8zM8 18h8l-1 4H9zM6 8a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2zM12 10v2l1 1",
  tablets: "M6 2h12a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM10 18h4",
  camaras: "M4 7h3l2-3h6l2 3h3a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z",
  televisores: "M3 5h18v12H3zM9 21h6M12 17v4",
  aspiradores: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM6 15a8 8 0 0 0 12 0",
  cafeteras: "M7 3h10v12H7zM9 7h6M10 18h4M5 21h14M12 11v3",
  freidoras: "M7 3h10a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3zM8 12h8v5H8zM12 7a1 1 0 1 0 0 .01",
  lavadoras: "M5 2h14v20H5zM5 6h14M12 9a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM8 4h.01",
  zapatillas: "M2 17c0-2 1-3 3-3l5-1 3-4c1-1 2-1 3 0l2 3c1 2 3 2 5 3v4H2zM2 19h20M10 11l2 1",
  chaquetas: "M9 3l3 2 3-2 5 3 2 8-4 1-1-4v11H8V11l-1 4-4-1 2-8zM12 5v17",
};
const STAR = (fill) => `<svg viewBox="0 0 24 24" fill="${fill}" aria-hidden="true"><path d="M12 2l3 6.5 7 .8-5.2 4.8 1.4 7L12 17.6 5.8 21l1.4-7L2 9.3l7-.8z"/></svg>`;

const state = {
  categories: [],
  groups: [],
  group: "tecnologia",
  detected: null,
  form: { category: "auriculares", query: "", budget: 200, priorities: ["Calidad/precio", "Batería"], include_refurbished: true, include_previous: true, size: null },
  session: null,
  busy: false,
};

function toast(msg) {
  $toast.textContent = msg;
  $toast.classList.add("show");
  clearTimeout(toast.t);
  toast.t = setTimeout(() => $toast.classList.remove("show"), 2200);
}

async function api(path, body) {
  const res = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || "Error de conexión");
  return res.json();
}

// ---------- Búsqueda ----------
const catById = (id) => state.categories.find((c) => c.id === id);

function selectCategory(id, keepBudget = false) {
  const f = state.form;
  const c = catById(id);
  if (!c) return;
  f.category = id;
  state.group = c.group;
  if (!keepBudget) f.budget = c.budget;
  f.priorities = f.priorities.filter((p) => c.priorities.includes(p));
  if (!f.priorities.length) f.priorities = ["Calidad/precio"];
  if (!c.sizes.includes(f.size)) f.size = null;
}

function renderSearch() {
  const f = state.form;
  const cat = catById(f.category);
  const tiles = state.categories.filter((c) => c.group === state.group);
  $app.innerHTML = `
    <header>
      <div class="brand" style="color:var(--lime)">${PULSE}<span style="color:var(--ink)">Pulso</span></div>
      <h1 style="margin-top:14px">¿Qué quieres comprar?</h1>
      <p class="lead">Te decimos cuál, dónde y con qué cupón.</p>
    </header>
    <div style="display:flex;flex-direction:column;gap:6px">
      <label class="search"><span style="color:var(--lime)">${ICON(I.search)}</span>
        <span class="sr">Producto que buscas</span>
        <input id="q" type="search" placeholder="Ej.: cafetera con espumador" value="${esc(f.query)}" autocomplete="off" enterkeyhint="go">
      </label>
      <span class="hint" id="hint">${state.detected ? `Buscando en <b>${esc(catById(state.detected).label)}</b>` : ""}</span>
    </div>
    <div class="tabs" role="tablist" aria-label="Sección">
      ${state.groups.map((g) => `<button role="tab" class="tab" data-group="${g.id}" aria-selected="${g.id === state.group}">${esc(g.label)}</button>`).join("")}
    </div>
    <section class="grid3" aria-label="Categoría">
      ${tiles.map((c) => `<button class="tile" data-cat="${c.id}" aria-pressed="${c.id === f.category}">${ICON(CAT_ICON[c.id] || CAT_ICON.tablets, 22)}<span>${esc(c.label)}</span></button>`).join("")}
    </section>
    ${cat.sizes.length ? `<section style="display:flex;flex-direction:column;gap:10px">
      <span class="label">Tu talla</span>
      <div class="chips sizes">${cat.sizes.map((z) => `<button class="chip size" data-size="${esc(z)}" aria-pressed="${f.size === z}">${esc(z)}</button>`).join("")}</div>
    </section>` : ""}
    <section class="panel">
      <div class="row"><label class="label" for="budget">Presupuesto máximo</label><span class="big" id="budget-v">${eur(f.budget)}</span></div>
      <input id="budget" type="range" min="20" max="${Math.max(2000, cat.presets.at(-1) * 2)}" step="10" value="${f.budget}">
      <div class="presets">${cat.presets.map((p) => `<button class="preset" data-budget="${p}" aria-pressed="${f.budget === p}">${eur(p)}</button>`).join("")}</div>
    </section>
    <section style="display:flex;flex-direction:column;gap:10px">
      <span class="label">¿Qué te importa más?</span>
      <div class="chips">${cat.priorities.map((p) => `<button class="chip" data-prio="${esc(p)}" aria-pressed="${f.priorities.includes(p)}">${esc(p)}</button>`).join("")}</div>
    </section>
    <section class="toggles">
      <label class="toggle"><span>Reacondicionados</span><input type="checkbox" id="refurb" ${f.include_refurbished ? "checked" : ""}></label>
      <label class="toggle"><span>Modelos anteriores</span><input type="checkbox" id="prev" ${f.include_previous ? "checked" : ""}></label>
    </section>
    <div class="cta">
      <button class="btn btn-primary btn-xl" id="go">${PULSE.replace("<svg", '<svg width="20" height="20"')}Echar un pulso</button>
      <p class="fine" style="margin:0">Solo tiendas verificadas · cupones comprobados a diario</p>
      ${state.demo ? `<p class="demo-banner" style="margin:0">Versión de demostración: marcas, tiendas y precios de ejemplo</p>` : ""}
    </div>`;

  const q = $app.querySelector("#q");
  q.addEventListener("input", (e) => { f.query = e.target.value; detect(); });
  q.addEventListener("keydown", (e) => e.key === "Enter" && start());
  $app.querySelectorAll("[data-group]").forEach((b) => b.addEventListener("click", () => {
    state.group = b.dataset.group;
    const first = state.categories.find((c) => c.group === state.group);
    if (catById(f.category).group !== state.group) selectCategory(first.id);
    renderSearch();
  }));
  $app.querySelectorAll("[data-cat]").forEach((b) => b.addEventListener("click", () => { state.detected = null; selectCategory(b.dataset.cat); renderSearch(); }));
  $app.querySelectorAll("[data-size]").forEach((b) => b.addEventListener("click", () => {
    f.size = f.size === b.dataset.size ? null : b.dataset.size; renderSearch();
  }));
  const range = $app.querySelector("#budget");
  range.addEventListener("input", (e) => {
    f.budget = Number(e.target.value);
    $app.querySelector("#budget-v").textContent = eur(f.budget);
    $app.querySelectorAll("[data-budget]").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.budget) === f.budget)));
  });
  $app.querySelectorAll("[data-budget]").forEach((b) => b.addEventListener("click", () => { f.budget = Number(b.dataset.budget); renderSearch(); }));
  $app.querySelectorAll("[data-prio]").forEach((b) => b.addEventListener("click", () => {
    const p = b.dataset.prio;
    f.priorities = f.priorities.includes(p) ? f.priorities.filter((x) => x !== p) : [...f.priorities, p];
    b.setAttribute("aria-pressed", String(f.priorities.includes(p)));
  }));
  $app.querySelector("#refurb").addEventListener("change", (e) => (f.include_refurbished = e.target.checked));
  $app.querySelector("#prev").addEventListener("change", (e) => (f.include_previous = e.target.checked));
  $app.querySelector("#go").addEventListener("click", start);
}

// Mientras escribe, adivinamos la categoría ("quiero una cafetera" → Cafeteras).
function detect() {
  clearTimeout(detect.t);
  detect.t = setTimeout(async () => {
    const text = state.form.query.trim();
    if (text.length < 3) return;
    const { category } = await api(`/api/detect?q=${encodeURIComponent(text)}`).catch(() => ({}));
    if (category && category !== state.form.category) {
      const q = $app.querySelector("#q");
      const pos = q.selectionStart;
      state.detected = category;
      selectCategory(category);
      renderSearch();
      const nq = $app.querySelector("#q");
      nq.focus(); nq.setSelectionRange(pos, pos);
    }
  }, 350);
}

async function start() {
  if (state.busy) return;
  state.busy = true;
  clearTimeout(detect.t);
  $app.innerHTML = `<div class="top"><div class="brand" style="color:var(--lime)">${PULSE}<span style="color:var(--ink)">Pulso</span></div></div>
    <p class="label">Buscando las mejores opciones…</p><div class="skeleton"></div><div class="skeleton"></div>`;
  try {
    const s = await api("/api/sessions", state.form);
    show(s);
    history.pushState(null, "", `#/s/${s.id}`);
  } catch (e) { toast(e.message); renderSearch(); }
  state.busy = false;
}

// ---------- Tarjetas ----------
function sparkline(hist, w = 120, h = 28, big = false) {
  if (!hist || hist.length < 2) return "";
  const ps = hist.map((x) => x.p);
  const lo = Math.min(...ps), hi = Math.max(...ps), span = hi - lo || 1;
  const pad = big ? 6 : 3;
  const X = (i) => pad + (i / (ps.length - 1)) * (w - pad * 2);
  const Y = (v) => pad + (1 - (v - lo) / span) * (h - pad * 2);
  const d = ps.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join("");
  const iMin = ps.indexOf(lo), last = ps.length - 1;
  const area = `${d}L${X(last).toFixed(1)} ${h}L${X(0).toFixed(1)} ${h}Z`;
  const label = `Precio en los últimos meses: mínimo ${eur(lo)}, hoy ${eur(ps[last])}`;
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${label}" preserveAspectRatio="none">
    <path d="${area}" fill="rgba(198,244,50,.08)"/><path d="${d}" fill="none" stroke="#C9CCD3" stroke-width="${big ? 2 : 1.5}" stroke-linejoin="round"/>
    <circle cx="${X(iMin)}" cy="${Y(lo)}" r="${big ? 4 : 2.5}" fill="var(--good)"/>
    <circle cx="${X(last)}" cy="${Y(ps[last])}" r="${big ? 5 : 3}" fill="var(--lime)" stroke="var(--card)" stroke-width="2"/></svg>`;
}

function historyChart(c) {
  const ps = c.history.map((x) => x.p);
  if (ps.length < 2) return "";
  const lo = Math.min(...ps), now = ps.at(-1);
  return `<div class="history"><div class="row"><span class="label">Precio con envío · 6 meses</span>
      <span class="legend"><i style="background:var(--good)"></i>Mín. ${eur(lo)} <i style="background:var(--lime)"></i>Hoy ${eur(now)}</span></div>
    ${sparkline(c.history, 340, 80, true)}</div>`;
}

function sizesLine(c) {
  if (!c.sizes || !c.sizes.length) return "";
  const want = state.session?.params?.size;
  return `<span class="sizes-line">${want ? `Tu talla <b>${esc(want)}</b> disponible` : `Tallas ${esc(c.sizes[0])}–${esc(c.sizes.at(-1))}`} · Devolución ${c.store.return_days} días</span>`;
}
function stars(r) {
  const n = r.stars.toFixed(1).replace(".", ",");
  const w = Math.max(0, Math.min(100, (r.stars / 5) * 100));
  return `<div class="stars"><div class="starbar" role="img" aria-label="${n} de 5 estrellas">
      <span>${STAR("#3A3E49").repeat(5)}</span><span class="on" style="--w:${w}%">${STAR("var(--star)").repeat(5)}</span></div>
    <span><b>${n}</b> (${r.reviews.toLocaleString("es-ES")} opiniones)</span></div>`;
}

function prosCons(c, nPros = 1, nCons = 1) {
  return `<ul class="pc">${c.pros.slice(0, nPros).map((p) => `<li class="pro"><i aria-label="Ventaja">+</i>${esc(p)}</li>`).join("")}
    ${c.cons.slice(0, nCons).map((p) => `<li class="con"><i aria-label="Inconveniente">−</i>${esc(p)}</li>`).join("")}</ul>`;
}

function coupon(cp) {
  return `<button class="coupon" data-code="${esc(cp.code)}" title="Copiar código ${esc(cp.code)}">
    <span class="off">${esc(cp.label)}</span><span class="fin">Queda <b>${esc(cp.final)}</b></span>
    <span class="when">Hallado ${fmtDate(cp.found)}</span></button>`;
}

function storeLine(c) {
  return `<div class="meta"><span style="color:var(--good)">${ICON(I.shield, 13)}</span><span>${esc(c.store.name)}</span>
    <span aria-hidden="true" style="color:#5B606B">·</span>
    <a href="${c.product_url}" target="_blank" rel="noopener">Ver producto ${ICON(I.out, 11)}</a></div>`;
}

function card(c, isChamp) {
  const role = isChamp ? `<span class="role champ">Recomendada</span>` : `<span class="role chal">Alternativa · ${esc(c.kind)}</span>`;
  return `<article class="card ${isChamp ? "champ" : ""}" aria-label="${isChamp ? "Opción recomendada" : "Opción alternativa"}: ${esc(c.name)}">
    <div class="card-main">
      ${role}
      <div class="head"><img class="thumb" src="${esc(c.image)}" alt="${esc(c.name)}" loading="lazy"><h2 class="name">${esc(c.name)}</h2></div>
      ${storeLine(c)}
      <div class="price-row"><span class="price">${esc(c.final)}</span><span class="note ${c.price_insight.tone}">${esc(c.price_insight.label)}</span></div>
      <div class="mini">${sparkline(c.history)}<span>6 meses</span></div>
      ${stars(c.rating)}
      ${sizesLine(c)}
      ${prosCons(c)}
      <span class="verdict">${esc(c.price_insight.verdict_text)}</span>
      <div class="actions">
        <a class="btn ${isChamp ? "btn-primary" : "btn-light"}" href="${c.buy_url}" target="_blank" rel="noopener">Comprar</a>
        <button class="btn" data-pick="${isChamp ? "champion" : "challenger"}">Me la quedo</button>
      </div>
    </div>
    <div class="coupons"><span class="coupons-title">Cupones</span>
      ${c.coupons.length ? c.coupons.map(coupon).join("") : `<span class="no-coupons">Sin cupones fiables ahora mismo</span>`}
    </div>
  </article>`;
}

function topBar(s) {
  const p = s.params;
  const cat = catById(p.category);
  return `<header class="top">
    <button class="icon-btn" id="home" aria-label="Volver a la búsqueda">${ICON(I.back)}</button>
    <div class="brand" style="color:var(--lime);font-size:21px">${PULSE}<span style="color:var(--ink)">Pulso</span></div>
    <span class="pill">${esc(cat ? cat.label : p.category)}${p.size ? " · " + esc(p.size) : ""} · ${eur(p.budget)}</span>
  </header>`;
}

// ---------- Pantallas de sesión ----------
function show(s) {
  state.session = s;
  if (!s.champion && !s.winner) return renderEmpty(s);
  if (s.done) return renderWinner(s);
  const segs = Array.from({ length: s.rounds }, (_, i) => `<div class="seg ${i < s.round - 1 ? "done" : i === s.round - 1 ? "now" : ""}"></div>`).join("");
  $app.innerHTML = `${topBar(s)}
    <div class="progress"><span>Pulso ${s.round} de ${s.rounds}</span><div class="segs">${segs}</div></div>
    <div class="arena">${card(s.champion, true)}<span class="vs" aria-hidden="true">VS</span>${card(s.challenger, false)}</div>
    <nav class="nav" aria-label="Navegación del pulso">
      <button class="round-btn" id="undo" aria-label="Deshacer el último pulso" ${s.can_undo ? "" : "disabled"}>${ICON(I.back, 22)}</button>
      <p class="fine" style="margin:0">Quédate una o compra directamente</p>
      <button class="round-btn" id="skip" aria-label="Saltar esta comparación">${ICON(I.next, 22)}</button>
    </nav>`;
  bindCommon();
  $app.querySelectorAll("[data-pick]").forEach((b) => b.addEventListener("click", () => act(`/api/sessions/${s.id}/pick`, { outcome: b.dataset.pick })));
  $app.querySelector("#undo").addEventListener("click", () => act(`/api/sessions/${s.id}/undo`, {}));
  $app.querySelector("#skip").addEventListener("click", () => act(`/api/sessions/${s.id}/pick`, { outcome: "skip" }));
}

function renderWinner(s) {
  const w = s.winner;
  const r = s.runner_up;
  $app.innerHTML = `${topBar(s)}
    <section class="winner" aria-label="Ganador del pulso">
      <span class="role champ">${s.rounds === 0 ? "Única opción" : "Ganador del pulso"}</span>
      ${s.rounds === 0 ? `<p class="fine" style="margin:0;text-align:left">Es la única que encaja con tus filtros. Sube el presupuesto o quita filtros para comparar más.</p>` : ""}
      <div class="head" style="gap:14px"><img class="thumb" src="${esc(w.image)}" alt="${esc(w.name)}">
        <div style="display:flex;flex-direction:column;gap:6px;min-width:0"><h2 class="name">${esc(w.name)}</h2>${storeLine(w)}</div></div>
      ${stars(w.rating)}
      ${sizesLine(w)}
      ${prosCons(w, 3, 2)}
      ${historyChart(w)}
      <div class="pricebox"><div style="display:flex;flex-direction:column;gap:4px">
          <span class="label" style="color:var(--ink-3)">${w.saving_value > 0 ? "Con el mejor cupón" : "Precio final"}</span>
          <span class="price">${esc(w.final)}</span>
          <span class="note ${w.price_insight.tone}">${esc(w.price_insight.label)} · ${esc(w.price_insight.verdict_text)}</span></div>
        ${w.saving_value > 0 ? `<span class="save">Ahorras ${esc(w.saving)}</span>` : ""}</div>
      ${w.coupons.length ? `<div class="coupon-row">${w.coupons.map(coupon).join("")}</div>` : ""}
      <a class="btn btn-primary btn-xl" href="${w.buy_url}" target="_blank" rel="noopener">Comprar en ${esc(w.store.name)}</a>
      <div class="two"><button class="btn" id="alert">Avísame si baja</button><button class="btn" id="share">Ayúdame a elegir</button></div>
    </section>
    ${r ? `<div class="runner"><img src="${esc(r.image)}" alt=""><span>Segunda opción: <b style="color:var(--ink)">${esc(r.name)}</b> · ${esc(r.final)}</span></div>` : ""}
    <nav class="nav"><button class="round-btn" id="undo" aria-label="Deshacer el último pulso" ${s.can_undo ? "" : "disabled"}>${ICON(I.back, 22)}</button>
      <button class="btn" id="again" style="border:0;color:var(--lime)">Echar otro pulso</button><span style="width:52px"></span></nav>`;
  bindCommon();
  $app.querySelector("#undo").addEventListener("click", () => act(`/api/sessions/${s.id}/undo`, {}));
  $app.querySelector("#again").addEventListener("click", goHome);
  $app.querySelector("#alert").addEventListener("click", async () => {
    const target = Math.floor(w.final_value * 0.9);
    try { await api("/api/alerts", { offer_id: w.offer_id, target_price: target }); toast(`Te avisaremos si baja de ${eur(target)}`); }
    catch (e) { toast(e.message); }
  });
  $app.querySelector("#share").addEventListener("click", async () => {
    const url = `${location.origin}/#/s/${s.id}`;
    const text = `¿Cuál me compro? Mi pulso eligió ${w.name} por ${w.final}`;
    if (navigator.share) { try { await navigator.share({ title: "Pulso", text, url }); } catch { /* cancelado */ } }
    else { await navigator.clipboard?.writeText(`${text} ${url}`); toast("Enlace copiado"); }
  });
}

function renderEmpty(s) {
  $app.innerHTML = `${topBar(s)}<div class="empty"><h1 style="font-size:24px">No hay opciones con esos filtros</h1>
    <p class="lead">Prueba a subir el presupuesto o a incluir reacondicionados.</p>
    <button class="btn btn-primary" id="again">Cambiar la búsqueda</button></div>`;
  bindCommon();
  $app.querySelector("#again").addEventListener("click", goHome);
}

function bindCommon() {
  $app.querySelector("#home")?.addEventListener("click", goHome);
  $app.querySelectorAll("[data-code]").forEach((b) => b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(b.dataset.code); toast(`Código ${b.dataset.code} copiado`); }
    catch { toast(`Código: ${b.dataset.code}`); }
  }));
}

async function act(path, body) {
  if (state.busy) return;
  state.busy = true;
  try { show(await api(path, body)); window.scrollTo({ top: 0, behavior: "smooth" }); }
  catch (e) { toast(e.message); }
  state.busy = false;
}

function goHome() {
  history.pushState(null, "", "#/");
  renderSearch();
}

async function route() {
  const m = location.hash.match(/^#\/s\/([a-z0-9]+)/);
  if (m) {
    try { return show(await api(`/api/sessions/${m[1]}`)); }
    catch { toast("Ese pulso ya no existe"); }
  }
  renderSearch();
}

window.addEventListener("popstate", route);
(async () => {
  try {
    const data = await api("/api/categories");
    state.categories = data.categories; state.groups = data.groups; state.demo = data.demo;
  }
  catch { $app.innerHTML = `<div class="empty"><h1>No se puede conectar con Pulso</h1><p class="lead">Comprueba que el servidor está en marcha.</p></div>`; return; }
  route();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
})();

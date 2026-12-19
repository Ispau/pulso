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
  $app.querySelector("#go").addEventListener("click", () => start());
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

async function start(seed = null) {
  if (state.busy) return;
  state.busy = true;
  clearTimeout(detect.t);
  $app.innerHTML = `<div class="top"><div class="brand" style="color:var(--lime)">${PULSE}<span style="color:var(--ink)">Pulso</span></div></div>
    <p class="label">Buscando las mejores opciones…</p><div class="skeleton"></div><div class="skeleton"></div>`;
  try {
    const s = await api("/api/sessions", { ...state.form, seed });
    state.session = s;
    nav(`#/s/${s.id}`);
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
  return `<div class="history"><div class="row"><span class="label">Precio sin cupón · 6 meses</span>
      <span class="legend"><i style="background:var(--good)"></i>Mín. ${eur(lo)} <i style="background:var(--lime)"></i>Hoy ${eur(now)}</span></div>
    ${sparkline(c.history, 340, 80, true)}</div>`;
}

function sizesLine(c) {
  if (!c.sizes || !c.sizes.length) return "";
  const want = state.session?.params?.size;
  return `<span class="sizes-line">${want ? `Tu talla <b>${esc(want)}</b> disponible` : `Tallas ${esc(c.sizes[0])}–${esc(c.sizes.at(-1))}`} · Devolución ${c.store.return_days} días</span>`;
}
function stars(r, compact = false) {
  const n = r.stars.toFixed(1).replace(".", ",");
  const w = Math.max(0, Math.min(100, (r.stars / 5) * 100));
  return `<div class="stars"><div class="starbar" role="img" aria-label="${n} de 5 estrellas">
      <span>${STAR("#3A3E49").repeat(5)}</span><span class="on" style="--w:${w}%">${STAR("var(--star)").repeat(5)}</span></div>
    <span><b>${n}</b> (${r.reviews.toLocaleString("es-ES")}${compact ? "" : " opiniones"})</span></div>`;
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
      <div class="head"><img class="thumb" src="${esc(c.image)}" alt="${esc(c.name)}" loading="lazy"><h2 class="name"><a href="#/p/${esc(c.product_id)}" class="plain">${esc(c.name)}</a></h2></div>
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

function goHome() { nav("#/"); }

// ---------- Navegación ----------
function nav(hash) {
  if (location.hash === hash) route();
  else location.hash = hash;
}

function tabbar(active) {
  const items = [
    ["pulso", "#/", "Pulso", "M2 12h4l3-7 4 14 3-7h6"],
    ["buscar", "#/buscar", "Buscar", I.search],
    ["ofertas", "#/ofertas", "Ofertas", "M20 12l-8 8-9-9V3h8zM7.5 7.5h.01"],
  ];
  return `<nav class="tabbar" aria-label="Secciones">${items.map(([id, href, label, d]) =>
    `<a href="${href}" class="tabbar-item" ${id === active ? 'aria-current="page"' : ""}>${ICON(d, 22)}<span>${label}</span></a>`).join("")}</nav>`;
}

function withTabbar(active) {
  document.getElementById("tabbar")?.remove();
  const wrap = document.createElement("div");
  wrap.id = "tabbar";
  wrap.innerHTML = tabbar(active);
  document.body.appendChild(wrap);
}

const SPEC_LABELS = {
  battery_h: "Batería (horas)", weight_g: "Peso (g)", sound: "Sonido (nota /10)", anc: "Cancelación de ruido",
  battery_mah: "Batería (mAh)", camera_score: "Cámara (nota /10)", storage_gb: "Almacenamiento (GB)", ram_gb: "RAM (GB)",
  cpu_score: "Procesador (nota /10)", weight_kg: "Peso (kg)", panel_score: "Imagen (nota /10)", screen_in: "Pantalla (pulgadas)",
  energy_kwh: "Consumo (kWh)", hdmi21: "HDMI 2.1", battery_days: "Batería (días)", sport_score: "Deporte (nota /10)", gps: "GPS",
  image_score: "Imagen (nota /10)", video_4k: "Vídeo 4K", megapixels: "Megapíxeles", suction_pa: "Succión (Pa)",
  battery_min: "Autonomía (min)", noise_db: "Ruido (dB)", mop: "Friega", coffee_score: "Café (nota /10)",
  cost_cup: "Coste por taza (€)", heat_s: "Calentado (s)", milk: "Espumador de leche", capacity_l: "Capacidad (L)",
  cook_score: "Cocinado (nota /10)", two_zones: "Dos cestas", capacity_kg: "Capacidad (kg)", rpm: "Centrifugado (rpm)",
  comfort: "Comodidad (nota /10)", durability: "Durabilidad (nota /10)", waterproof: "Impermeable", warmth: "Abrigo (nota /10)",
  packable: "Plegable",
};
const specValue = (v) => (v === true ? "Sí" : v === false ? "No" : String(v).replace(".", ","));

function resultRow(r, extra = "") {
  const ins = r.insight;
  return `<a class="result" href="#/p/${esc(r.id)}">
    <img class="thumb" src="${esc(r.image)}" alt="" loading="lazy">
    <div class="result-main">
      <span class="result-cat">${esc(r.category_label)}${r.condition === "refurbished" ? " · Reacondicionado" : ""}</span>
      <h3 class="result-name">${esc(r.name)}</h3>
      ${stars(r.rating, true)}
      <div class="result-tags">
        <span class="note ${ins.tone}">${esc(ins.label)}</span>
        ${r.coupons ? `<span class="tag cup">${r.coupons} cupón${r.coupons > 1 ? "es" : ""}</span>` : ""}
        ${ins.misleading ? `<span class="tag warn">Tachado inflado</span>` : ""}
        ${extra}
      </div>
    </div>
    <div class="result-price"><span class="price">${esc(r.final)}</span><span class="fine" style="text-align:right">${esc(r.store)}</span></div>
  </a>`;
}

// ---------- Buscar ----------
const EXAMPLES = ["cascos con cancelación de ruido menos de 150 €", "tele oled 55 pulgadas", "portátil ligero 16 GB",
  "zapatillas impermeables talla 42", "cafetera con leche", "lavadora silenciosa"];

async function renderFind(q = "") {
  withTabbar("buscar");
  $app.innerHTML = `<header class="page-head"><h1>Buscar</h1><p class="lead">Escribe como hablas: marca, rasgo, precio o talla.</p></header>
    <form class="search-wrap" id="find" role="search">
      <label class="search"><span style="color:var(--lime)">${ICON(I.search)}</span><span class="sr">Buscar productos</span>
        <input id="fq" type="search" value="${esc(q)}" placeholder="Ej.: auriculares sonda menos de 200 €" autocomplete="off" enterkeyhint="search"></label>
      <div class="suggest" id="sug" role="listbox" hidden></div>
    </form>
    <div id="results">${q ? `<div class="skeleton" style="height:96px"></div><div class="skeleton" style="height:96px"></div>` : examples()}</div>`;
  const input = $app.querySelector("#fq");
  const sug = $app.querySelector("#sug");
  $app.querySelector("#find").addEventListener("submit", (e) => { e.preventDefault(); sug.hidden = true; nav(`#/buscar?q=${encodeURIComponent(input.value)}`); });
  input.addEventListener("input", () => {
    clearTimeout(renderFind.t);
    renderFind.t = setTimeout(async () => {
      const items = input.value.trim().length >= 2 ? await api(`/api/suggest?q=${encodeURIComponent(input.value)}`).catch(() => []) : [];
      sug.hidden = !items.length;
      sug.innerHTML = items.map((it) => `<button type="button" class="sug" role="option" data-type="${it.type}" data-id="${esc(it.id)}" data-label="${esc(it.label)}">
        ${ICON(it.type === "category" ? (CAT_ICON[it.id] || I.search) : I.search, 16)}<span>${esc(it.label)}</span>${it.type === "category" ? '<em>categoría</em>' : ""}</button>`).join("");
      sug.querySelectorAll(".sug").forEach((b) => b.addEventListener("click", () => {
        sug.hidden = true;
        if (b.dataset.type === "product") nav(`#/p/${b.dataset.id}`);
        else nav(`#/buscar?q=${encodeURIComponent(b.dataset.label)}`);
      }));
    }, 180);
  });
  bindExamples();
  if (!q) { input.focus(); return; }
  try {
    const r = await api(`/api/search?q=${encodeURIComponent(q)}`);
    const box = $app.querySelector("#results");
    if (!box) return;
    const head = `<div class="found">
        ${r.did_you_mean ? `<p class="dym">¿Quisiste decir <a href="#/buscar?q=${encodeURIComponent(r.did_you_mean)}">${esc(r.did_you_mean)}</a>?</p>` : ""}
        <div class="chips">${r.category_label ? `<span class="chip static">En ${esc(r.category_label)}</span>` : ""}
          ${r.filters.map((f) => `<span class="chip static">${esc(f.label)}</span>`).join("")}</div>
        <span class="label">${r.total} resultado${r.total === 1 ? "" : "s"}</span></div>`;
    box.innerHTML = r.results.length
      ? head + `<div class="results">${r.results.map((x) => resultRow(x)).join("")}</div>`
        + (r.category ? `<button class="btn btn-primary" id="pulse-these" style="margin-top:4px">${PULSE.replace("<svg", '<svg width="18" height="18"')}Echar un pulso con estos</button>` : "")
      : `<div class="empty"><h2 style="margin:0">No encontramos nada</h2><p class="lead">Prueba con otras palabras o con un ejemplo:</p>${examples()}</div>`;
    bindExamples();
    $app.querySelector("#pulse-these")?.addEventListener("click", () => {
      selectCategory(r.category);
      const maxF = r.filters.find((f) => f.key === "max_price");
      if (maxF) state.form.budget = Number(maxF.label.replace(/\D/g, ""));
      state.form.query = q;
      start();
    });
  } catch (e) { toast(e.message); }
}

function examples() {
  return `<div class="examples"><span class="label">Prueba con</span><div class="chips">${EXAMPLES.map((e) =>
    `<button class="chip" data-ex="${esc(e)}">${esc(e)}</button>`).join("")}</div></div>`;
}
function bindExamples() {
  $app.querySelectorAll("[data-ex]").forEach((b) => b.addEventListener("click", () => nav(`#/buscar?q=${encodeURIComponent(b.dataset.ex)}`)));
}

// ---------- Ofertas y cupones ----------
async function renderDeals(tab = "chollos", group = "") {
  withTabbar("ofertas");
  const groups = [["", "Todo"], ...state.groups.map((g) => [g.id, g.label])];
  $app.innerHTML = `<header class="page-head"><h1>Ofertas</h1><p class="lead">Chollos medidos contra el precio de siempre y cupones que funcionan.</p></header>
    <div class="tabs" role="tablist">
      <button role="tab" class="tab" data-tab="chollos" aria-selected="${tab === "chollos"}">Chollos</button>
      <button role="tab" class="tab" data-tab="cupones" aria-selected="${tab === "cupones"}">Cupones</button>
    </div>
    <div class="chips">${groups.map(([id, l]) => `<button class="chip" data-g="${id}" aria-pressed="${id === group}">${esc(l)}</button>`).join("")}</div>
    <div id="list"><div class="skeleton" style="height:96px"></div><div class="skeleton" style="height:96px"></div></div>`;
  $app.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => nav(`#/ofertas?tab=${b.dataset.tab}&g=${group}`)));
  $app.querySelectorAll("[data-g]").forEach((b) => b.addEventListener("click", () => nav(`#/ofertas?tab=${tab}&g=${b.dataset.g}`)));
  const list = $app.querySelector("#list");
  try {
    if (tab === "chollos") {
      const ds = await api(`/api/deals${group ? `?group=${group}` : ""}`);
      list.innerHTML = ds.length ? `<div class="results">${ds.map((d) => resultRow(d,
        `<span class="tag good">−${Math.round(d.real_discount * 100)} % de lo habitual</span>`
        + d.badges.filter((b) => b !== "Con cupón" && b !== "Ojo: precio tachado inflado").map((b) => `<span class="tag">${esc(b)}</span>`).join(""))).join("")}</div>`
        : `<div class="empty"><p class="lead">Ahora mismo no hay chollos reales en esta sección.</p></div>`;
    } else {
      const cats = group ? state.categories.filter((c) => c.group === group).map((c) => c.id) : null;
      let cs = await api("/api/coupons");
      if (cats) cs = cs.filter((c) => c.applies_to === "Toda la tienda" || cats.some((id) => c.applies_to.includes(catById(id).label)));
      list.innerHTML = cs.length ? `<div class="coupon-list">${cs.map(couponCard).join("")}</div>`
        : `<div class="empty"><p class="lead">No hay cupones vigentes en esta sección.</p></div>`;
      bindCouponCards();
    }
  } catch (e) { toast(e.message); }
}

function couponCard(c) {
  const pct = Math.round(c.confidence * 100);
  const exp = c.expires_in == null ? "Sin caducidad" : c.expires_in === 0 ? "Caduca hoy" : `Caduca en ${c.expires_in} día${c.expires_in === 1 ? "" : "s"}`;
  return `<article class="ccard" data-cid="${esc(c.id)}">
    <div class="ccard-top">
      <div class="coupon big"><span class="off">${esc(c.label)}</span><span class="when">${esc(c.store)}</span></div>
      <div class="ccard-info">
        <button class="code" data-code="${esc(c.code)}" aria-label="Copiar código ${esc(c.code)}">${esc(c.code)} ${ICON("M8 8h12v12H8zM4 16V4h12", 14)}</button>
        <span class="fine" style="text-align:left">${esc(c.applies_to)} · ${esc(exp)}</span>
        <span class="fine" style="text-align:left">${esc(c.conditions)}</span>
      </div>
    </div>
    <div class="rel"><div class="relbar"><span style="width:${pct}%"></span></div><span class="rel-text">${esc(c.reliability)}</span></div>
    ${c.best_example ? `<a class="best-use" href="#/p/${esc(c.best_example.id)}">Mejor uso: ${esc(c.best_example.name)} · ahorras ${esc(c.best_example.saving)}</a>` : ""}
    <div class="two"><button class="btn" data-report="1">Me funcionó</button><button class="btn" data-report="0">No funcionó</button></div>
  </article>`;
}

function bindCouponCards() {
  bindCommon();
  $app.querySelectorAll(".ccard").forEach((card) => card.querySelectorAll("[data-report]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/api/coupons/${card.dataset.cid}/report`, { worked: b.dataset.report === "1" });
      card.querySelector(".relbar span").style.width = `${Math.round(r.confidence * 100)}%`;
      card.querySelector(".rel-text").textContent = r.reliability;
      card.querySelectorAll("[data-report]").forEach((x) => (x.disabled = true));
      toast("Gracias: tu aviso ayuda a todos");
    } catch (e) { toast(e.message); }
  })));
}

// ---------- Ficha de producto ----------
async function renderProduct(id) {
  withTabbar("buscar");
  $app.innerHTML = `<div class="skeleton" style="height:220px"></div><div class="skeleton" style="height:300px"></div>`;
  let p;
  try { p = await api(`/api/products/${encodeURIComponent(id)}`); }
  catch (e) { $app.innerHTML = `<div class="empty"><h1 style="font-size:24px">${esc(e.message)}</h1><a class="btn btn-primary" href="#/buscar">Volver a buscar</a></div>`; return; }
  const b = p.best;
  const warn = p.offers.find((o) => o.insight.misleading);
  $app.innerHTML = `
    <header class="top"><button class="icon-btn" id="back" aria-label="Volver">${ICON(I.back)}</button>
      <span class="pill">${esc(p.category_label)}</span></header>
    <section class="hero">
      <img class="thumb" src="${esc(p.image)}" alt="${esc(p.name)}">
      <div style="display:flex;flex-direction:column;gap:6px;min-width:0">
        <span class="result-cat">${esc(p.brand)} · ${p.year}${p.condition === "refurbished" ? " · Reacondicionado" : ""}</span>
        <h1 style="font-size:24px">${esc(p.name)}</h1>${stars(p.rating)}
      </div>
    </section>
    <section class="verdict-box">
      <div class="row" style="align-items:flex-end">
        <div style="display:flex;flex-direction:column;gap:4px"><span class="label" style="color:var(--ink-3)">Mejor precio final</span>
          <span class="price" style="font-size:38px">${esc(b.final)}</span>
          <span class="fine" style="text-align:left">en ${esc(b.store.name)}${b.best_coupon ? ` con el cupón ${esc(b.best_coupon.code)}` : ""}</span></div>
        <span class="verdict-pill ${b.insight.verdict}">${esc(b.insight.verdict_text)}</span>
      </div>
      <span class="note ${b.insight.tone}">${esc(b.insight.label)} · habitual ${esc(b.insight.median)}</span>
      ${historyChart({ history: b.history })}
      ${warn ? `<p class="alert-warn">${ICON("M12 3l10 18H2zM12 10v5M12 18h.01", 16)}<span>${esc(warn.store.name)}: ${esc(warn.insight.warning)}</span></p>` : ""}
      <a class="btn btn-primary btn-xl" href="${b.buy_url}" target="_blank" rel="noopener">Comprar en ${esc(b.store.name)} · ${esc(b.final)}</a>
      <div class="two"><button class="btn" id="pulse-seed">${PULSE.replace("<svg", '<svg width="18" height="18"')}Echar un pulso</button>
        <button class="btn" id="alert">Avísame si baja</button></div>
    </section>
    <section class="block"><h2>Dónde comprarlo</h2>
      <div class="stores">${p.offers.map((o, i) => `<div class="store-row ${i === 0 ? "best" : ""}">
        <div class="store-main"><span class="store-name">${ICON(I.shield, 14)} ${esc(o.store.name)}${i === 0 ? '<em>Mejor opción</em>' : ""}</span>
          <span class="fine" style="text-align:left">Precio ${esc(o.price)} · envío ${esc(o.shipping)} · llega en ${o.store.shipping_days} día${o.store.shipping_days === 1 ? "" : "s"} · devolución ${o.store.return_days} días</span>
          ${o.best_coupon ? `<button class="tag cup" data-code="${esc(o.best_coupon.code)}">${esc(o.best_coupon.label)} con ${esc(o.best_coupon.code)}</button>` : ""}
          ${o.list_price ? `<span class="fine" style="text-align:left">Precio tachado que anuncian: <s>${esc(o.list_price)}</s>${o.insight.misleading ? ' <b style="color:var(--warn)">(inflado)</b>' : ""}</span>` : ""}
        </div>
        <div class="store-buy"><span class="price" style="font-size:20px">${esc(o.final)}</span>
          <a class="btn ${i === 0 ? "btn-primary" : ""}" href="${o.buy_url}" target="_blank" rel="noopener">Comprar</a></div>
      </div>`).join("")}</div>
      ${p.hidden_offers ? `<p class="fine" style="text-align:left">${ICON(I.shield, 13)} Hemos ocultado ${p.hidden_offers} oferta${p.hidden_offers > 1 ? "s" : ""} de tiendas sin verificar, aunque fueran más baratas.</p>` : ""}
    </section>
    <section class="block"><h2>Ventajas e inconvenientes</h2>${prosCons(p, 3, 2)}<p class="fine" style="text-align:left">Comparado con el resto de ${esc(p.category_label.toLowerCase())} del catálogo.</p></section>
    ${(() => { const all = p.offers.flatMap((o) => o.coupons.map((c) => ({ ...c, store: o.store.name }))); return all.length ? `<section class="block"><h2>Cupones para este producto</h2>
      <div class="coupon-row">${all.map((c) => `<button class="coupon" data-code="${esc(c.code)}"><span class="off">${esc(c.label)}</span>
        <span class="fin">Queda <b>${esc(c.final)}</b></span><span class="when">${esc(c.store)} · ${esc(c.code)}</span>
        <span class="when">${esc(c.reliability)}</span></button>`).join("")}</div></section>` : ""; })()}
    <section class="block"><h2>Ficha técnica</h2><dl class="specs">${Object.entries(p.specs).map(([k, v]) =>
      `<div><dt>${esc(SPEC_LABELS[k] || k)}</dt><dd>${esc(specValue(v))}</dd></div>`).join("")}
      ${p.sizes.length ? `<div><dt>Tallas</dt><dd>${esc(p.sizes.join(", "))}</dd></div>` : ""}</dl></section>
    ${p.alternatives.length ? `<section class="block"><h2>También podrías mirar</h2><div class="results">${p.alternatives.map((a) =>
      resultRow(a, `<span class="tag">${esc(a.why)}</span>`)).join("")}</div></section>` : ""}`;
  bindCommon();
  $app.querySelector("#back").addEventListener("click", () => (history.length > 1 ? history.back() : nav("#/buscar")));
  $app.querySelector("#pulse-seed").addEventListener("click", () => {
    selectCategory(p.category);
    state.form.budget = Math.max(state.form.budget, Math.ceil(b.final_value * 1.25 / 10) * 10);
    state.form.query = "";
    start(p.id);
  });
  $app.querySelector("#alert").addEventListener("click", async () => {
    const target = Math.floor(b.final_value * 0.9);
    try { await api("/api/alerts", { offer_id: b.offer_id, target_price: target }); toast(`Te avisaremos si baja de ${eur(target)}`); }
    catch (e) { toast(e.message); }
  });
  window.scrollTo(0, 0);
}

// ---------- Rutas ----------
async function route() {
  const [path, qs] = location.hash.replace(/^#/, "").split("?");
  const params = new URLSearchParams(qs || "");
  const parts = (path || "/").split("/").filter(Boolean);
  if (parts[0] === "s" && parts[1]) {
    withTabbar("pulso");
    if (state.session?.id === parts[1]) return show(state.session);
    try { return show(await api(`/api/sessions/${parts[1]}`)); }
    catch { toast("Ese pulso ya no existe"); }
  }
  if (parts[0] === "buscar") return renderFind(params.get("q") || "");
  if (parts[0] === "ofertas") return renderDeals(params.get("tab") || "chollos", params.get("g") || "");
  if (parts[0] === "p" && parts[1]) return renderProduct(decodeURIComponent(parts[1]));
  withTabbar("pulso");
  renderSearch();
}

window.addEventListener("hashchange", route);
(async () => {
  try {
    const data = await api("/api/categories");
    state.categories = data.categories; state.groups = data.groups; state.demo = data.demo;
  }
  catch { $app.innerHTML = `<div class="empty"><h1>No se puede conectar con Pulso</h1><p class="lead">Comprueba que el servidor está en marcha.</p></div>`; return; }
  route();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
})();

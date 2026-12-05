"use strict";
/* Centro WILINK — panel sencillo: las emergencias llegan "sin ver" y se marcan "Visto" con un clic.
   Sin librerías, sin internet. */

const TARDE_SEG = 2 * 60;

const $ = (id) => document.getElementById(id);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let desfase = 0, datos = null, conocidos = null, sonido = false, audio = null;

const ahora = () => Date.now() / 1000 + desfase;
const horaDe = (t) => new Date(t * 1000).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit", hour12: false });
function duracion(seg) {
  seg = Math.max(0, Math.floor(seg));
  if (seg >= 3600) return `${Math.floor(seg / 3600)} h ${String(Math.floor(seg % 3600 / 60)).padStart(2, "0")}`;
  return `${String(Math.floor(seg / 60)).padStart(2, "0")}:${String(seg % 60).padStart(2, "0")}`;
}
function tardoTexto(seg) {
  seg = Math.max(0, Math.round(seg));
  if (seg < 60) return `${seg} s`;
  if (seg < 3600) return `${Math.floor(seg / 60)} min ${seg % 60 ? `${seg % 60} s` : ""}`.trim();
  return `${Math.floor(seg / 3600)} h ${Math.floor(seg % 3600 / 60)} min`;
}

/* ── Conexión con el centro ─────────────────────────────────── */
const pin = () => { try { return localStorage.getItem("wilink-pin") || ""; } catch (e) { return ""; } };
async function api(ruta, opciones = {}) {
  opciones.headers = Object.assign({ "X-PIN": pin() }, opciones.headers || {});
  const r = await fetch(ruta, opciones);
  if (r.status === 401) { pedirPin(); throw new Error("pin"); }
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}
function pedirPin() { const d = $("dlg-pin"); if (!d.open) d.showModal(); }
$("form-pin").addEventListener("submit", () => {
  try { localStorage.setItem("wilink-pin", $("pin-campo").value.trim()); } catch (e) { /* nada */ }
  conectarEventos(); cargar();
});

function marcarEnlace(estado) {
  const e = $("enlace");
  e.className = "enlace " + estado;
  e.textContent = { vivo: "En vivo", caido: "Sin conexión con el centro", "": "Conectando…" }[estado];
}

let fuente = null;
function conectarEventos() {
  if (fuente) fuente.close();
  fuente = new EventSource(`/api/eventos?pin=${encodeURIComponent(pin())}`);
  fuente.addEventListener("cambio", () => { marcarEnlace("vivo"); cargar(); });
  fuente.onopen = () => marcarEnlace("vivo");
  fuente.onerror = () => marcarEnlace("caido");   // EventSource reintenta solo
}

async function cargar() {
  try {
    const d = await api("/api/estado");
    desfase = d.ahora - Date.now() / 1000;
    const llegan = conocidos ? d.sin_ver.filter((r) => !conocidos.has(r.n)) : [];
    datos = d;
    pintarTodo(conocidos);
    if (llegan.length) pitar(llegan.some((r) => r.prioridad === 1));
    conocidos = new Set(d.sin_ver.map((r) => r.n));
  } catch (e) {
    if (e.message !== "pin") marcarEnlace("caido");
  }
}

/* ── Pintar ─────────────────────────────────────────────────── */
function pintarTodo(previos) {
  pintarSinVer(previos);
  pintarVistos();
  pintarSalvo();
  pintarLibres();
  const n = datos.sin_ver.length;
  document.title = n ? `(${n}) Sin ver · WILINK` : "WILINK · Centro";
}

function espera(r) {
  const seg = ahora() - r.recibido_en;
  const clase = seg >= datos.demora_seg ? "vencida" : seg >= TARDE_SEG ? "tarde" : "";
  return { texto: duracion(seg), clase };
}

function donde(r) {
  return r.sector
    ? `${esc(r.sector)}${r.referencia ? ` — ${esc(r.referencia)}` : ""}`
    : esc(r.ubicacion);
}

function tarjeta(r, esNueva) {
  const k = espera(r);
  const extra = [
    r.cantidad ? `${esc(r.cantidad)}` : "",
    `Reporta ${esc(r.nombre) || "sin nombre"}`,
    `Punto ${esc(r.punto)}, turno ${r.numero}`,
    r.recepciones > 1 ? `llegó ${r.recepciones} veces` : "",
  ].filter(Boolean).join(" · ");
  return `<article class="tarjeta p${r.prioridad}${esNueva ? " nueva" : ""}">
    <div class="espera ${k.clase}" data-reloj="${r.n}"><span class="t">${k.texto}</span><span class="que">esperando</span></div>
    <div class="cuerpo">
      <h3 class="situacion">${esc(r.situacion || r.nombre_tipo)}</h3>
      <p class="donde">${donde(r)}</p>
      ${r.detalle ? `<p class="cita">“${esc(r.detalle)}”</p>` : ""}
      <p class="extra">${extra}</p>
      ${r.aviso ? `<p class="aviso">${esc(r.aviso)}</p>` : ""}
    </div>
    <button class="boton-visto" type="button" data-visto="${r.n}" aria-label="Marcar como visto: ${esc(r.situacion || r.nombre_tipo)}">
      <span class="ojo" aria-hidden="true">✓</span>Visto
    </button>
  </article>`;
}

function pintarSinVer(previos) {
  const n = datos.sin_ver.length;
  $("n-sin-ver").textContent = n;
  $("n-sin-ver").classList.toggle("cero", n === 0);
  $("sin-ver").innerHTML = n
    ? datos.sin_ver.map((r) => tarjeta(r, previos && !previos.has(r.n))).join("")
    : `<div class="todo-visto"><span class="marca-ok" aria-hidden="true">✓</span>
        <div><b>Todo visto.</b><br>Las emergencias que lleguen por radio aparecen aquí.</div></div>`;

  const falt = Object.entries(datos.faltantes);
  $("aviso-faltantes").innerHTML = falt.length
    ? `<div class="faltantes"><b>Turnos que no llegaron:</b> ${falt.map(([p, n]) => `${esc(p)} ${n.join(", ")}`).join("; ")}
       <small>Se perdieron en la red o llegaron con error. Pide al punto que los reenvíe.</small></div>`
    : "";
}

function pintarVistos() {
  $("n-vistos").textContent = datos.vistos_24h ? `${datos.vistos_24h} en las últimas 24 h` : "";
  $("vistos").innerHTML = datos.vistos.map((r) => {
    const vistoEn = r.cambiado_en || r.recibido_en;
    return `<li>
      <span class="v-hora">${horaDe(r.recibido_en)}</span>
      <span class="v-que"><b>${esc(r.situacion || r.nombre_tipo)}</b> · ${donde(r)}
        <small>Punto ${esc(r.punto)}, turno ${r.numero} · visto a las ${horaDe(vistoEn)} (tardó ${tardoTexto(vistoEn - r.recibido_en)})</small></span>
      <button class="deshacer" type="button" data-deshacer="${r.n}" title="Volver a ponerla en 'sin ver'">Deshacer</button>
    </li>`;
  }).join("") || `<li class="vacio-chico">Todavía no hay emergencias vistas.</li>`;
}

function pintarSalvo() {
  $("n-salvo").textContent = datos.a_salvo.length;
  const q = $("buscar-salvo").value.trim().toLowerCase();
  const lista = datos.a_salvo.filter((r) => !q || `${r.nombre} ${r.ubicacion} ${r.punto}`.toLowerCase().includes(q));
  $("lista-salvo").innerHTML = lista.slice(0, 50).map((r) => `<li>
      <span class="nombre">${esc(r.nombre) || "Sin nombre"}</span><span class="cuando">${horaDe(r.recibido_en)}</span>
      <span class="detalle">${esc(r.ubicacion)}, punto ${esc(r.punto)}</span></li>`).join("")
    || `<li class="vacio-chico">${q ? "Nadie con ese nombre o lugar." : "Todavía nadie ha reportado que está a salvo."}</li>`;
}

function pintarLibres() {
  $("n-libres").textContent = datos.libres.length;
  $("libres").innerHTML = datos.libres.map((m) => `<li>
      <span class="v-hora">${horaDe(m.recibido_en)}</span>
      <span>${esc(m.texto)}<small>${m.nota ? esc(m.nota) : "Mensaje de prueba"} · radio …${esc(m.origen.split(":").pop())}</small></span></li>`).join("")
    || `<li class="vacio-chico">No hay mensajes.</li>`;
}

function actualizarRelojes() {
  $("reloj").textContent = new Date(ahora() * 1000).toLocaleTimeString("es-CO", { hour12: false });
  if (!datos) return;
  for (const r of datos.sin_ver) {
    const el = document.querySelector(`[data-reloj="${r.n}"]`);
    if (!el) continue;
    const k = espera(r);
    el.className = `espera ${k.clase}`;
    el.firstElementChild.textContent = k.texto;
  }
}

/* ── Radios de la red (se consulta cada minuto: cada consulta hace ping) ── */
async function cargarRed() {
  try {
    const d = await api("/api/red");
    if (d.error) { $("radios").innerHTML = `<li class="vacio-chico">No se pudo leer la red: ${esc(d.error)}</li>`; return; }
    const enLinea = d.radios.filter((r) => r.en_linea);
    $("radios").innerHTML = enLinea.map((r) => {
      const centro = r.papel === "Centro";
      const baja = !centro && r.senal != null && r.senal < -85;
      const senal = !centro && r.senal != null ? `<span class="${baja ? "calidad-baja" : ""}">${r.senal} dBm${baja ? ", débil" : ""}</span>` : "";
      return `<li class="${centro ? "centro" : "ok"}"><span class="punto-estado"></span>
        <span class="nombre">${esc(r.nombre)}</span><span class="valor">${senal}</span></li>`;
    }).join("");
    const ocultos = d.radios.length - enLinea.length;
    $("nota-radios").textContent = ocultos ? `${ocultos} radio(s) conocidos no responden ahora.` : "";
  } catch (e) { /* se reintenta en el próximo ciclo */ }
}

/* ── Marcar visto / deshacer ────────────────────────────────── */
async function cambiar(n, estado, boton) {
  boton.disabled = true;
  try {
    await api(`/api/reportes/${n}/estado`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estado }) });
  } catch (e) {
    boton.disabled = false;
    return;
  }
  cargar();
}
$("sin-ver").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-visto]");
  if (b) cambiar(+b.dataset.visto, "visto", b);
});
$("vistos").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-deshacer]");
  if (b) cambiar(+b.dataset.deshacer, "nuevo", b);
});

/* ── Sonido: suena cuando llega una emergencia nueva ────────── */
function pitar(critica) {
  if (!sonido) return;
  audio = audio || new AudioContext();
  (critica ? [0, 0.3, 0.6] : [0]).forEach((t) => {
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.value = 880; o.connect(g); g.connect(audio.destination);
    g.gain.setValueAtTime(0.22, audio.currentTime + t);
    g.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + t + 0.22);
    o.start(audio.currentTime + t); o.stop(audio.currentTime + t + 0.25);
  });
}
$("sonido").addEventListener("click", (e) => {
  sonido = !sonido;
  e.currentTarget.setAttribute("aria-pressed", String(sonido));
  e.currentTarget.textContent = sonido ? "Sonido activado" : "Activar sonido";
  if (sonido) pitar(false);
});
$("buscar-salvo").addEventListener("input", () => datos && pintarSalvo());

/* ── Arranque ───────────────────────────────────────────────── */
setInterval(actualizarRelojes, 1000);
setInterval(cargarRed, 60000);
conectarEventos();
cargar();
cargarRed();
actualizarRelojes();

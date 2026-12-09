"use strict";
/* Centro WILINK — panel sencillo: las emergencias llegan "sin ver" y se marcan "Visto" con un clic.
   Sin librerías, sin internet. */

const TARDE_SEG = 2 * 60;  // [T17] cronómetro en ámbar a los 2 min (rojo a los 5: DEMORA_SEG de centro.py)

const $ = (id) => document.getElementById(id);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) =>  // [T17] seguridad: escapa el texto del ciudadano (evita XSS)
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let desfase = 0, datos = null, conocidos = null, sonido = false, audio = null;
let caidoDesde = null;          // hora (local) en que se perdió la conexión con centro.py
let salud = null;               // {kit, cpcd, wsbrd, tun0} de /api/salud
const RECORDAR_CRITICA_SEG = 60, RECORDAR_OTRA_SEG = 180, RECORDAR_FALLA_SEG = 60;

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
  const antes = caidoDesde;
  if (estado === "caido" && !caidoDesde) caidoDesde = Date.now();
  if (estado === "vivo") caidoDesde = null;
  if (Boolean(antes) !== Boolean(caidoDesde)) {
    document.body.classList.toggle("desconectado", Boolean(caidoDesde));
    if (datos) pintarSinVer(conocidos);
  }
  pintarAlertas();
}

/* ── Fallas que impiden recibir emergencias: franja roja a todo lo ancho ── */
const horaSeg = (ms) => new Date(ms).toLocaleTimeString("es-CO", { hour12: false });
function fallas() {  // [T17] alertas: kit desconectado, red apagada, sin conexión con centro.py
  const f = [];
  if (caidoDesde) {
    f.push({ titulo: `Sin conexión con el centro desde las ${horaSeg(caidoDesde)}`,
      texto: "Esta pantalla no está recibiendo datos: lo que ves puede estar desactualizado y las emergencias nuevas no aparecerán. Revisa que <code>centro.py</code> siga corriendo en el PC." });
    return f;                                   // sin conexión no se sabe nada más
  }
  if (!salud) return f;
  if (!salud.kit) {
    f.push({ titulo: "El kit del centro está desconectado (USB)",
      texto: "Sin el kit no hay red Wi-SUN: <b>no pueden llegar reportes</b>. Revisa el cable USB del kit y luego enciende la red: <code>sudo systemctl start wisun-borderrouter</code>" });
  } else if (salud.wsbrd !== "active") {
    f.push({ titulo: "La red Wi-SUN está apagada",
      texto: `El router de borde ${{ failed: "falló", activating: "está intentando arrancar" }[salud.wsbrd] || "no está corriendo"}: <b>no pueden llegar reportes</b>. Enciéndela: <code>sudo systemctl start wisun-borderrouter</code>` });
  } else if (!salud.tun0) {
    f.push({ ambar: true, titulo: "La red Wi-SUN está arrancando",
      texto: "Todavía no hay red: los radios tardan unos minutos en volver a conectarse." });
  }
  return f;
}
let firmaFallas = "";
function pintarAlertas() {
  const f = fallas();
  $("alertas").innerHTML = f.map((a) => `<div class="alerta${a.ambar ? " ambar" : ""}">
      <span class="alerta-icono" aria-hidden="true">!</span>
      <div><strong class="alerta-titulo">${a.titulo}</strong>${a.texto}</div></div>`).join("");
  const graves = f.filter((a) => !a.ambar).map((a) => a.titulo.split(" desde")[0]).join("|");
  if (graves && graves !== firmaFallas) pitar("falla");          // suena al aparecer una falla nueva
  firmaFallas = graves;
}

async function cargarSalud() {
  try {
    salud = await api("/api/salud");  // [T18] estado de kit, cpcd, wsbrd y tun0
    if (caidoDesde && fuente && fuente.readyState === EventSource.OPEN) marcarEnlace("vivo");
    else pintarAlertas();
  } catch (e) {
    // Solo un error de red es "sin conexión"; un HTTP 404 (centro.py viejo sin /api/salud) no lo es.
    if (e instanceof TypeError) marcarEnlace("caido");
  }
}

let fuente = null;
function conectarEventos() {
  if (fuente) fuente.close();
  fuente = new EventSource(`/api/eventos?pin=${encodeURIComponent(pin())}`);  // [T16] abre la conexión SSE con centro.py
  fuente.addEventListener("cambio", () => { marcarEnlace("vivo"); cargar(); });  // [T16] llegó algo nuevo → vuelve a pedir los datos
  fuente.onopen = () => marcarEnlace("vivo");
  // EventSource reintenta solo: un corte de un par de segundos no se anuncia como falla.
  fuente.onerror = () => setTimeout(() => {  // [T16] EventSource reconecta solo; tras 4 s se marca «caído»
    if (fuente.readyState !== EventSource.OPEN) marcarEnlace("caido");
  }, 4000);
}

async function cargar() {
  try {
    const d = await api("/api/estado");  // [T16] pide todos los datos del panel
    desfase = d.ahora - Date.now() / 1000;
    const llegan = conocidos ? d.sin_ver.filter((r) => !conocidos.has(r.n)) : [];
    datos = d;
    pintarTodo(conocidos);
    if (llegan.length) pitar(llegan.some((r) => r.prioridad === 1) ? "critica" : "normal");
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
  pintarPruebas();
  pintarLibres();
  const n = datos.sin_ver.length;
  document.title = n ? `(${n}) Sin ver · WILINK` : "WILINK · Centro";
}

function espera(r) {
  const seg = ahora() - r.recibido_en;  // [T17] cuánto lleva esperando el reporte
  const clase = seg >= datos.demora_seg ? "vencida" : seg >= TARDE_SEG ? "tarde" : "";
  return { texto: duracion(seg), clase };
}

function donde(r) {
  return r.sector
    ? `${esc(r.sector)}${r.referencia ? ` — ${esc(r.referencia)}` : ""}`
    : esc(r.ubicacion);
}

// La prioridad se dice con texto además del color (no depender solo del color).
const NIVEL = { 1: "Crítica", 2: "Alta", 3: "Media", 4: "Baja" };  // [T17] prioridad escrita, no solo con color
const MUCHAS = new Set(["6 a 15 personas", "Más de 15 personas"]);   // C3 y C4 (formato.CANTIDADES)

function tarjeta(r, esNueva) {  // [T17] dibuja la tarjeta de cada emergencia
  const k = espera(r);
  const que = esc(r.situacion || r.nombre_tipo);
  const personas = r.cantidad
    ? `<span class="personas${MUCHAS.has(r.cantidad) ? " muchas" : ""}">${esc(r.cantidad)}</span>` : "";
  const extra = [
    `Reporta ${esc(r.nombre) || "sin nombre"}`,
    `${esc(r.punto)} · turno ${r.numero}`,
    r.recepciones > 1 ? `llegó ${r.recepciones} veces` : "",
  ].filter(Boolean).join(" · ");
  return `<article class="tarjeta p${r.prioridad}${esNueva ? " nueva" : ""}" data-n="${r.n}">
    <div class="espera ${k.clase}" data-reloj="${r.n}"><span class="t">${k.texto}</span><span class="que">esperando</span></div>
    <div class="cuerpo">
      <div class="linea-1">
        <span class="nivel">${NIVEL[r.prioridad] || "—"}</span>
        <h3 class="situacion">${que}</h3>
        ${personas}
      </div>
      <p class="donde">${donde(r)}</p>
      ${r.detalle ? `<p class="cita" title="${esc(r.detalle)}">“${esc(r.detalle)}”</p>` : ""}
      <p class="extra">${extra}</p>
      ${r.aviso ? `<p class="aviso">${esc(r.aviso)}</p>` : ""}
    </div>
    <button class="boton-visto" type="button" data-visto="${r.n}" aria-label="Marcar como visto: ${que}">
      <span class="ojo" aria-hidden="true">✓</span>Visto
    </button>
  </article>`;
}

/* ── "Hay más abajo": que nada quede fuera de la vista sin avisar ── */
function revisarAbajo() {
  const aviso = $("mas-abajo");
  if (!datos || caidoDesde) { aviso.hidden = true; return; }
  const abajo = [...document.querySelectorAll("#sin-ver .tarjeta")]
    .filter((t) => t.getBoundingClientRect().top > innerHeight - 40);
  if (!abajo.length) { aviso.hidden = true; return; }
  const criticas = abajo.filter((t) => t.classList.contains("p1")).length;
  aviso.innerHTML = `↓ ${abajo.length} ${abajo.length === 1 ? "emergencia más" : "emergencias más"} abajo` +
    (criticas ? ` <b>(${criticas} ${criticas === 1 ? "crítica" : "críticas"})</b>` : "");
  aviso.classList.toggle("con-criticas", criticas > 0);
  aviso.dataset.ir = abajo[0].dataset.n;
  aviso.hidden = false;
}
addEventListener("scroll", revisarAbajo, { passive: true });
addEventListener("resize", revisarAbajo);

function pintarSinVer(previos) {
  const n = datos.sin_ver.length;
  $("n-sin-ver").textContent = n;
  $("n-sin-ver").classList.toggle("cero", n === 0);
  $("sin-ver").innerHTML = n
    ? datos.sin_ver.map((r) => tarjeta(r, previos && !previos.has(r.n))).join("")
    : caidoDesde
      ? `<div class="todo-visto desconocido"><span class="marca-ok" aria-hidden="true">?</span>
          <div><b>No se sabe si hay emergencias.</b><br>Esta pantalla perdió la conexión con el centro.</div></div>`
      : `<div class="todo-visto"><span class="marca-ok" aria-hidden="true">✓</span>
          <div><b>Todo visto.</b><br>Las emergencias que lleguen por radio aparecen aquí.</div></div>`;

  revisarAbajo();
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

function pintarPruebas() {
  const p = datos.pruebas || [];
  $("n-pruebas").textContent = p.length;
  $("pruebas").innerHTML = p.map((r) => `<li>
      <span class="v-hora">${horaDe(r.recibido_en)}</span>
      <span><b>${esc(r.situacion || r.nombre_tipo)}</b> · ${donde(r)}
        <small>${esc(r.punto)} · turno ${r.numero} · ${esc(r.radicado)}${r.detalle ? ` · “${esc(r.detalle)}”` : ""}</small></span></li>`).join("")
    || `<li class="vacio-chico">No han llegado reportes de prueba.</li>`;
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
    await api(`/api/reportes/${n}/estado`, { method: "POST", headers: { "Content-Type": "application/json" },  // [T16] botón «Visto» → POST a la API
      body: JSON.stringify({ estado }) });
  } catch (e) {
    boton.disabled = false;
    return;
  }
  cargar();
}
const marcadas = [];            // las que se marcaron en ESTA pantalla, para deshacer con Z
function marcarVisto(b) {
  marcadas.push(+b.dataset.visto);
  cambiar(+b.dataset.visto, "visto", b);
}
$("sin-ver").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-visto]");
  if (b) marcarVisto(b);
});

/* ── Teclado: V = marcar vista la primera (la más urgente) · Z = deshacer la última que marqué ── */
document.addEventListener("keydown", (ev) => {  // [T17] atajos: V = visto, Z = deshacer
  if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.repeat) return;
  if (ev.target.closest("input, textarea, select, dialog") || caidoDesde || !datos) return;
  const k = ev.key.toLowerCase();
  if (k === "v") {
    const b = document.querySelector("#sin-ver button[data-visto]:not(:disabled)");
    if (b) { ev.preventDefault(); marcarVisto(b); }
  } else if (k === "z") {
    const vistos = new Set(datos.vistos.map((r) => r.n));
    while (marcadas.length && !vistos.has(marcadas[marcadas.length - 1])) marcadas.pop();
    const n = marcadas.pop();
    const b = n && document.querySelector(`#vistos button[data-deshacer="${n}"]`);
    if (b) { ev.preventDefault(); cambiar(n, "nuevo", b); }
  }
});
$("mas-abajo").addEventListener("click", (ev) => {
  const t = document.querySelector(`#sin-ver .tarjeta[data-n="${ev.currentTarget.dataset.ir}"]`);
  if (t) t.scrollIntoView({ behavior: "smooth", block: "center" });
});
$("vistos").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-deshacer]");
  if (b) cambiar(+b.dataset.deshacer, "nuevo", b);
});

/* ── Sonido ─────────────────────────────────────────────────────
   critica: 3 pitidos agudos · normal: 1 pitido · falla: 2 tonos graves que bajan.
   Mientras haya algo sin ver, se repite un recordatorio (las alarmas no se apagan solas). */
const SONIDOS = {  // [T17] crítica (3 pitidos), normal (1), falla de red (2 tonos)
  critica: [[0, 880], [0.3, 880], [0.6, 880]],
  normal: [[0, 880]],
  falla: [[0, 660], [0.35, 440], [0.9, 660], [1.25, 440]],
};
let ultimoSonido = 0;
function pitar(tipo) {
  if (!sonido) return;
  audio = audio || new AudioContext();  // [T17] el pitido lo genera el navegador (sin archivos de audio)
  ultimoSonido = Date.now();
  for (const [t, f] of SONIDOS[tipo] || SONIDOS.normal) {
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.value = f; o.connect(g); g.connect(audio.destination);
    g.gain.setValueAtTime(0.22, audio.currentTime + t);
    g.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + t + 0.26);
    o.start(audio.currentTime + t); o.stop(audio.currentTime + t + 0.3);
  }
}
function recordar() {  // [T17] repite el aviso mientras haya críticas sin ver
  if (!sonido || !datos) return;
  const pasado = (Date.now() - ultimoSonido) / 1000;
  if (fallas().some((a) => !a.ambar)) { if (pasado >= RECORDAR_FALLA_SEG) pitar("falla"); return; }
  if (caidoDesde) return;
  if (datos.sin_ver.some((r) => r.prioridad === 1)) { if (pasado >= RECORDAR_CRITICA_SEG) pitar("critica"); }
  else if (datos.sin_ver.length && pasado >= RECORDAR_OTRA_SEG) pitar("normal");
}
function ponerSonido(activo) {
  sonido = activo;
  const b = $("sonido");
  b.setAttribute("aria-pressed", String(sonido));
  b.textContent = sonido ? "Sonido activado" : "Activar sonido";
  $("aviso-sonido").hidden = sonido;
  if (sonido) pitar("normal");
}
$("sonido").addEventListener("click", () => ponerSonido(!sonido));
$("activar-sonido").addEventListener("click", () => ponerSonido(true));
$("buscar-salvo").addEventListener("input", () => datos && pintarSalvo());

/* ── Arranque ───────────────────────────────────────────────── */
setInterval(actualizarRelojes, 1000);  // [T17] cronómetros cada 1 s
setInterval(cargarRed, 60000);  // [T18] radios de la malla cada 60 s
setInterval(cargarSalud, 10000);  // [T18] salud del centro cada 10 s
setInterval(recordar, 5000);
conectarEventos();
cargar();
cargarRed();
cargarSalud();
actualizarRelojes();

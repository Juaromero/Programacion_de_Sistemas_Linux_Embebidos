/* GT - Portal del Punto de Encuentro
 * Formulario con menus desplegables + panel por organismo.
 */
(() => {
  "use strict";

  const state = {
    token: localStorage.getItem("gt_token") || "",
    user: null,
    orgs: [],
    poll: null,
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  async function api(path, options = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
    if (state.token) headers.Authorization = `Bearer ${state.token}`;
    const response = await fetch(path, Object.assign({}, options, { headers }));
    let body = null;
    try { body = await response.json(); } catch (_) { body = null; }
    if (!response.ok) {
      const detail = body && body.detail ? body.detail : `Error ${response.status}`;
      const error = new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      error.status = response.status;
      throw error;
    }
    return body;
  }

  function escapeHtml(text) {
    return String(text == null ? "" : text).replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }

  function chip(value, cls) {
    const safe = String(value || "").replace(/[^A-Za-z_]/g, "");
    const label = String(value || "").replace(/_/g, " ");
    return `<span class="chip chip--${cls || safe}">${escapeHtml(label)}</span>`;
  }

  function fmtDate(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return iso;
    return date.toLocaleString("es-CO", { dateStyle: "short", timeStyle: "short" });
  }

  /* ---------------- Pestañas ---------------- */

  function selectTab(name) {
    $$(".tab").forEach((tab) => {
      const active = tab.dataset.tab === name;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    $$(".panel").forEach((panel) => panel.classList.add("hidden"));
    $(`#panel-${name}`).classList.remove("hidden");
    if (name === "staff" && state.token) showStaff();
  }

  $$(".tab").forEach((tab) =>
    tab.addEventListener("click", () => selectTab(tab.dataset.tab))
  );

  /* ---------------- Catálogo de organismos ---------------- */

  async function loadOrgs() {
    const select = $("#org");
    try {
      const data = await api("/api/orgs");
      state.orgs = data.orgs || [];
      select.innerHTML =
        '<option value="">Elegí el organismo…</option>' +
        state.orgs
          .map((o) => `<option value="${escapeHtml(o.id)}">${escapeHtml(o.nombre)}</option>`)
          .join("");
    } catch (error) {
      select.innerHTML = '<option value="">No se pudo cargar el catálogo</option>';
      $("#form-msg").textContent = error.message;
      $("#form-msg").className = "msg err";
    }
  }

  function orgActual() {
    return state.orgs.find((o) => o.id === $("#org").value) || null;
  }

  $("#org").addEventListener("change", () => {
    const org = orgActual();
    const situacion = $("#situacion");

    if (!org) {
      situacion.innerHTML = '<option value="">Primero elegí el organismo</option>';
      situacion.disabled = true;
      $("#org-help").textContent = "Bomberos, salud o policía.";
      return;
    }

    situacion.innerHTML =
      '<option value="">Elegí la situación…</option>' +
      org.situaciones
        .map((s) => `<option value="${escapeHtml(s.id)}">${escapeHtml(s.nombre)}</option>`)
        .join("");
    situacion.disabled = false;
    situacion.focus();
    $("#org-help").textContent = org.nombre;
  });

  /* ---------------- Sector libre ---------------- */

  $("#sector").addEventListener("change", () => {
    const otro = $("#sector").value === "otro";
    $("#sector-otro-field").classList.toggle("hidden", !otro);
    if (otro) $("#sector_otro").focus();
  });

  $("#descripcion").addEventListener("input", () => {
    $("#contador").textContent = String($("#descripcion").value.length);
  });

  /* ---------------- Estado del gateway ---------------- */

  async function loadHealth() {
    const pill = $("#gw-status");
    try {
      const health = await api("/api/health");
      $("#gw-name").textContent = health.point || health.gateway_name || "La Nubia";

      const mesh = health.mesh || {};
      if (mesh.link === "up") {
        pill.textContent = "Malla activa";
        pill.className = "pill pill--ok";
      } else if (mesh.link === "joining") {
        pill.textContent = "Buscando malla";
        pill.className = "pill pill--warn";
      } else {
        pill.textContent = "Modo local";
        pill.className = "pill pill--off";
      }

      const clients = health.ap && health.ap.clients != null
        ? `${health.ap.clients} equipos`
        : "AP activo";
      const pending = health.reports ? health.reports.pending_delivery : 0;
      $("#footer-status").textContent =
        `Operación local · ${clients} · ${pending} reporte(s) sin confirmar`;
    } catch (error) {
      pill.textContent = "Sin respuesta";
      pill.className = "pill pill--off";
    }
  }

  function updateNetBanner() {
    const banner = $("#net-banner");
    const online = navigator.onLine;
    banner.classList.toggle("hidden", online);
    if (!online) {
      banner.textContent =
        "Sin enlace externo. El portal y los reportes funcionan igual en este punto de encuentro.";
    }
  }

  window.addEventListener("online", updateNetBanner);
  window.addEventListener("offline", updateNetBanner);

  /* ---------------- Envío ---------------- */

  const DELIVERY = {
    en_cola: { cls: "is-wait", text: "Guardado en este punto. En cola para la malla…" },
    enviado: { cls: "is-sent", text: "Enviado por la malla. Esperando confirmación del centro…" },
    recibido: { cls: "is-done", text: "Recibido por el centro." },
    rechazado: { cls: "is-wait", text: "El centro rechazó el reporte." },
  };

  function paintDelivery(delivery) {
    const view = DELIVERY[delivery] || DELIVERY.en_cola;
    $("#delivery").className = `delivery ${view.cls}`;
    $("#delivery-text").textContent = view.text;
  }

  function stopPolling() {
    if (state.poll) { clearInterval(state.poll); state.poll = null; }
  }

  async function pollDelivery(reportId, attempt = 0) {
    try {
      const report = await api(`/api/reports/${encodeURIComponent(reportId)}`);
      paintDelivery(report.delivery);
      if (report.delivery === "recibido") {
        stopPolling();
        $("#delivery-note").textContent =
          "El centro de recepción ya tiene tu reporte.";
        return;
      }
      if (attempt > 60) {
        stopPolling();
        $("#delivery-note").textContent =
          "Sigue guardado en este punto. Se enviará solo cuando la malla tenga ruta.";
      }
    } catch (_) { /* reintenta */ }
  }

  $("#report-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = $("#submit-btn");
    const message = $("#form-msg");

    const org = $("#org").value;
    const situacion = $("#situacion").value;
    const sectorSel = $("#sector").value;
    const sector = sectorSel === "otro" ? $("#sector_otro").value.trim() : sectorSel;
    const nombre = $("#nombre").value.trim();
    const descripcion = $("#descripcion").value.trim();

    if (!org) return fail("Elegí a quién va dirigido el reporte.");
    if (!situacion) return fail("Elegí qué está pasando.");
    if (!sector) return fail("Indicá dónde estás.");
    if (nombre.length < 2) return fail("Escribí tu nombre.");
    if (descripcion.length < 5) return fail("Describí la situación con al menos 5 caracteres.");

    function fail(text) {
      message.textContent = text;
      message.className = "msg err";
      return undefined;
    }

    button.disabled = true;
    message.textContent = "Guardando en el punto de encuentro…";
    message.className = "msg";

    try {
      const report = await api("/api/reports", {
        method: "POST",
        body: JSON.stringify({
          org,
          situacion,
          sector,
          reporter_name: nombre,
          descripcion,
        }),
      });

      message.textContent = "";
      $("#report-form").reset();
      $("#situacion").innerHTML = '<option value="">Primero elegí el organismo</option>';
      $("#situacion").disabled = true;
      $("#sector-otro-field").classList.add("hidden");
      $("#contador").textContent = "0";

      $("#sent-title").textContent = "Reporte enviado a " + (report.organismo || "el organismo");
      $("#sent-id").textContent = `Identificador ${report.id} · ${report.situacion_nombre || ""}`;
      $("#delivery-note").textContent =
        "No hace falta quedarse en esta pantalla: el reporte ya está guardado.";
      paintDelivery(report.delivery);
      $("#form-card").classList.add("hidden");
      $("#sent-card").classList.remove("hidden");

      stopPolling();
      state.poll = setInterval(() => pollDelivery(report.id), 2000);
      pollDelivery(report.id);
      loadHealth();
    } catch (error) {
      // 429 puede venir de nginx (sin JSON) o del backend: mismo mensaje.
      message.textContent = error.status === 429
        ? "Ya enviaste varios reportes. Espera unos minutos; los anteriores siguen en camino."
        : error.message;
      message.className = "msg err";
    } finally {
      button.disabled = false;
    }
  });

  $("#new-report").addEventListener("click", () => {
    stopPolling();
    $("#sent-card").classList.add("hidden");
    $("#form-card").classList.remove("hidden");
    $("#form-msg").textContent = "";
    $("#org").value = "";
    $("#org").focus();
  });

  /* ---------------- Organismos ---------------- */

  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const message = $("#login-msg");
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      const session = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ username: data.username, password: data.password }),
      });
      state.token = session.token;
      state.user = session;
      localStorage.setItem("gt_token", session.token);
      form.reset();
      message.textContent = "";
      showStaff();
    } catch (error) {
      message.textContent = error.message;
      message.className = "msg err";
    }
  });

  $("#logout").addEventListener("click", async () => {
    try { await api("/api/auth/logout", { method: "POST" }); } catch (_) { /* sesión vencida */ }
    state.token = "";
    state.user = null;
    localStorage.removeItem("gt_token");
    $("#staff-card").classList.add("hidden");
    $("#login-card").classList.remove("hidden");
    $("#staff-list").innerHTML = "";
  });

  function orgLabel(orgId) {
    const found = state.orgs.find((o) => o.id === orgId);
    return found ? found.corto : "Sin asignar";
  }

  async function showStaff() {
    try {
      state.user = await api("/api/me");
    } catch (_) {
      state.token = "";
      localStorage.removeItem("gt_token");
      return;
    }
    $("#login-card").classList.add("hidden");
    $("#staff-card").classList.remove("hidden");

    const esAdmin = state.user.role === "admin";
    $("#staff-title").textContent = esAdmin ? "Todos los organismos" : "Reportes recibidos";
    $("#staff-user").textContent = esAdmin
      ? `Sesión: ${state.user.username} · administrador`
      : `${orgLabel(state.user.org)} · sesión ${state.user.username}`;

    refreshStaff();
  }

  async function refreshStaff() {
    const container = $("#staff-list");
    const status = $("#filtro-estado").value;
    const query = status ? `?status=${encodeURIComponent(status)}&limit=200` : "?limit=200";
    try {
      const reports = await api(`/api/reports${query}`);
      if (!reports.length) {
        container.innerHTML = '<p class="empty">Sin reportes por ahora.</p>';
        return;
      }
      container.innerHTML = reports.map((report) => `
        <article class="report" data-id="${escapeHtml(report.id)}"
                 data-org="${escapeHtml(report.org || "")}">
          <div class="report__top">
            <span class="report__id">${escapeHtml(report.id)}</span>
            <span>
              ${chip(report.org || "sin asignar", "org")}
              ${chip(report.delivery, report.delivery)}
            </span>
          </div>
          <p class="report__desc">${escapeHtml(report.descripcion)}</p>
          <div class="report__meta">
            <span class="report__name">${escapeHtml(report.reporter_name || "Sin nombre")}</span>
            ${report.situacion_nombre ? `<span>· ${escapeHtml(report.situacion_nombre)}</span>` : ""}
            ${report.sector ? `<span>· ${escapeHtml(report.sector)}</span>` : ""}
            <span>· ${fmtDate(report.created_at)}</span>
          </div>
          <div class="staff-row">
            <div class="staff-actions">
              <select class="status-select">
                ${["nuevo", "en_revision", "en_atencion", "resuelto", "cerrado"]
                  .map((s) => `<option value="${s}" ${s === report.status ? "selected" : ""}>${s.replace(/_/g, " ")}</option>`)
                  .join("")}
              </select>
              <button class="btn btn--ghost save-status" type="button">Guardar</button>
            </div>
          </div>
        </article>
      `).join("");

      $$(".save-status", container).forEach((button) => {
        button.addEventListener("click", async () => {
          const article = button.closest(".report");
          const status = $(".status-select", article).value;
          button.disabled = true;
          try {
            await api(`/api/reports/${encodeURIComponent(article.dataset.id)}`, {
              method: "PATCH",
              body: JSON.stringify({ status }),
            });
            button.textContent = "Guardado";
            setTimeout(() => { button.textContent = "Guardar"; button.disabled = false; }, 1400);
            refreshStaff();
          } catch (error) {
            alert(error.message);
            button.disabled = false;
          }
        });
      });
    } catch (error) {
      container.innerHTML = `<p class="empty">${escapeHtml(error.message)}</p>`;
    }
  }

  $("#refresh").addEventListener("click", refreshStaff);
  $("#filtro-estado").addEventListener("change", refreshStaff);

  /* ---------------- Arranque ---------------- */

  updateNetBanner();
  loadOrgs();
  loadHealth();
  setInterval(loadHealth, 30000);
  if (state.token) showStaff();
})();

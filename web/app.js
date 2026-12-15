"use strict";
/* Requiere utiles.js (se carga antes). */
/* Control de gastos con IA: app web instalable (PWA). JavaScript sin dependencias.
   Todo el texto que viene del servidor o del usuario se escapa con h() antes de mostrarse. */

const $ = (s, r = document) => r.querySelector(s);

function guardado(k) { try { return localStorage.getItem(k); } catch { return null; } }
function guardar(k, v) { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* sin almacenamiento */ } }

const estado = {
  token: guardado("token"), moneda: "USD", correo: "", vista: "inicio", sub: null,
  cuentas: [], categorias: [], q: "", meses: {}, periodo: "mes", ref: null, chat: [], modo: "entrar",
};

// ---------------------------------------------------------------- utilidades
function mesActual(clave) { return estado.meses[clave] || mesDe(hoyISO()); }
function hoyISO() { const d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }


function fmt(c) {
  const n = (c ?? 0) / 100;
  try { return new Intl.NumberFormat("es", { style: "currency", currency: estado.moneda }).format(n); }
  catch { return n.toFixed(2) + " " + estado.moneda; }
}

function aviso(texto, error = false) {
  const el = $("#aviso"); el.textContent = texto; el.className = "aviso" + (error ? " error" : ""); el.hidden = false;
  clearTimeout(aviso.t); aviso.t = setTimeout(() => { el.hidden = true; }, error ? 4500 : 2200);
}

async function api(ruta, { metodo = "GET", cuerpo, form, params } = {}) {
  let url = ruta;
  if (params) {
    const p = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ""));
    if ([...p].length) url += "?" + p;
  }
  const opts = { method: metodo, headers: {} };
  if (estado.token) opts.headers.Authorization = "Bearer " + estado.token;
  if (cuerpo !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(cuerpo); }
  if (form) opts.body = form;
  let r;
  try { r = await fetch(url, opts); } catch { throw new Error("No hay conexión con el servidor"); }
  let datos = null; try { datos = await r.json(); } catch { /* sin cuerpo */ }
  if (r.status === 401 && estado.token) { cerrarSesion(); throw new Error("Tu sesión venció; entra de nuevo"); }
  if (!r.ok) throw new Error(datos?.detalle || "Error " + r.status);
  return datos;
}

function cerrarSesion() { guardar("token", null); estado.token = null; estado.cuentas = []; estado.categorias = []; pintar(); }

let foco = null;
function abrirModal(html) {
  const m = $("#modal"); foco = document.activeElement;
  m.innerHTML = `<div class="hoja" role="dialog" aria-modal="true" tabindex="-1">${html}</div>`; m.hidden = false;
  const primero = m.querySelector("input, select, button.peligro, button"); (primero || m.firstElementChild).focus();
}
function cerrarModal() {
  const m = $("#modal"); m.hidden = true; m.innerHTML = "";
  if (foco && foco.isConnected) foco.focus();
  foco = null;
}

// ---------------------------------------------------------------- carga base
async function cargarBase() {
  const [yo, cuentas, categorias] = await Promise.all([api("/yo"), api("/cuentas"), api("/categorias")]);
  estado.moneda = yo.moneda; estado.correo = yo.correo; estado.cuentas = cuentas; estado.categorias = categorias;
}

function opcionesCuentas(sel) {
  return estado.cuentas.map((c) => `<option value="${c.id}" ${String(sel) === String(c.id) ? "selected" : ""}>${h(c.nombre)}</option>`).join("");
}
function datalistCategorias() {
  const nombres = [...new Set(estado.categorias.map((c) => c.nombre))];
  return `<datalist id="cats">${nombres.map((n) => `<option value="${h(n)}">`).join("")}</datalist>`;
}

// ---------------------------------------------------------------- estructura
const TABS = [["inicio", "🏠", "Inicio"], ["movs", "🧾", "Movimientos"], ["cuentas", "💳", "Cuentas"], ["panel", "📊", "Panel"], ["mas", "⋯", "Más"]];

function marco(contenido) {
  return `${contenido}<nav class="tabs" aria-label="Secciones">${TABS.map(([id, ic, t]) =>
    `<button data-accion="vista" data-id="${id}" class="${estado.vista === id ? "activa" : ""}" aria-label="${t}"><span class="ic">${ic}</span>${t}</button>`).join("")}</nav>`;
}

let pintado = 0;
async function pintar() {
  const app = $("#app");
  const mio = ++pintado;  // solo el último render puede escribir en la pantalla
  if (!estado.token) { app.innerHTML = pantallaAcceso(); return; }
  try {
    if (!estado.correo) await cargarBase();
    const vistas = { inicio: vistaInicio, movs: vistaMovs, cuentas: vistaCuentas, panel: vistaPanel, mas: vistaMas };
    app.innerHTML = marco('<p class="suave">Cargando…</p>');
    const html = await vistas[estado.vista]();
    if (mio !== pintado) return;
    app.innerHTML = marco(html);
  } catch (e) {
    if (mio !== pintado) return;
    app.innerHTML = marco(`<div class="tarjeta mal">${h(e.message)}</div><button data-accion="reintentar">Reintentar</button>`);
  }
}

function pantallaAcceso() {
  const entrar = estado.modo === "entrar";
  return `<div class="centrado"><h1>Control de gastos con IA</h1>
    <form data-form="acceso" class="tarjeta campos">
      <label for="correo">Correo</label><input id="correo" name="correo" type="email" autocomplete="username" required>
      <label for="contrasena">Contraseña (mínimo 8 caracteres)</label>
      <input id="contrasena" name="contrasena" type="password" minlength="8" autocomplete="${entrar ? "current-password" : "new-password"}" required>
      <p></p><button type="submit">${entrar ? "Entrar" : "Crear cuenta"}</button>
      <button type="button" class="sec" data-accion="modo">${entrar ? "No tengo cuenta" : "Ya tengo cuenta"}</button>
    </form></div>`;
}

// ---------------------------------------------------------------- inicio
async function vistaInicio() {
  const hoy = hoyISO(), mes = mesDe(hoy);
  const [res, pres, al, cobrar] = await Promise.all([
    api("/panel/resumen", { params: { periodo: "mes", fecha: hoy } }), api("/presupuestos", { params: { mes } }),
    api("/alertas", { params: { estado: "nueva", limite: 50 } }), api("/por-cobrar")]);
  const ultima = guardado("cuenta_rapida") || (estado.cuentas[0] && estado.cuentas[0].id);
  const rapido = estado.cuentas.length ? `<form data-form="rapido" class="tarjeta">
      <label for="frase">Registro rápido</label>
      <div class="rapido"><input id="frase" name="frase" placeholder="almuerzo 8.50" autocomplete="off" required><button type="submit">Agregar</button></div>
      <label for="cuenta_rapida">Cuenta</label><select id="cuenta_rapida" name="cuenta_id">${opcionesCuentas(ultima)}</select>
      <p class="suave">Ejemplos: «taxi 3,50», «cobré freelance 120»</p></form>`
    : `<div class="tarjeta"><strong>Primero crea una cuenta</strong><p class="suave">Efectivo, débito, ahorro o tarjeta de crédito.</p>
       <button data-accion="vista" data-id="cuentas">Crear cuenta</button></div>`;
  const top = pres.presupuestos.slice(0, 3).map(barraPresupuesto).join("") || `<p class="suave">Sin presupuestos para este mes.</p>`;
  return `<h1>${h(nombreMes(mes))}</h1>${rapido}
    <div class="rejilla">
      <div class="tarjeta"><div class="suave">Balance</div><div class="grande ${res.balance < 0 ? "mal" : "ok"}">${fmt(res.balance)}</div></div>
      <div class="tarjeta"><div class="suave">Gastos propios</div><div class="grande">${fmt(res.gastos_propios)}</div></div>
      <div class="tarjeta"><div class="suave">Ingresos</div><div class="monto ingreso">${fmt(res.ingresos)}</div></div>
      <div class="tarjeta"><div class="suave">Por cobrar</div><div class="monto">${fmt(cobrar.total)}</div></div>
    </div>
    ${al.length ? `<button class="sec" style="width:100%;margin-top:10px" data-accion="ir-sub" data-id="alertas">⚠️ ${al.length} alerta(s) por revisar</button>` : ""}
    <h2>Presupuestos</h2><div class="tarjeta">${top}</div>`;
}

function barraPresupuesto(p) {
  const pct = Math.min(p.porcentaje, 100);
  const etiqueta = p.estado === "superado" ? "superado" : p.estado === "cerca" ? "cerca del límite" : "en orden";
  return `<div style="margin:8px 0"><div class="barra"><strong>${h(p.categoria)}</strong><span class="suave">${fmt(p.gastado)} de ${fmt(p.limite)}</span></div>
    <div class="progreso" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"><span class="${p.estado}" style="width:${pct}%"></span></div>
    <div class="suave">${p.porcentaje} % · ${etiqueta}</div></div>`;
}

// ---------------------------------------------------------------- movimientos
async function vistaMovs() {
  const mes = mesActual("movs");
  const lista = await api("/movimientos", { params: { desde: mes + "-01", hasta: finDeMes(mes), q: estado.q, limite: 300 } });
  const cuentas = Object.fromEntries(estado.cuentas.map((c) => [c.id, c.nombre]));
  const filas = lista.map((m) => {
    const signo = m.tipo === "gasto" ? -1 : m.tipo === "ingreso" || m.tipo === "transferencia_entrada" ? 1 : -1;
    const clase = m.tipo === "ingreso" ? "ingreso" : m.tipo.startsWith("transferencia") ? "suave" : "gasto";
    const chips = [m.requiere_revision ? '<span class="chip rev">revisar</span>' : "", m.origen_categoria === "ia" ? '<span class="chip ia">IA</span>' : "",
      m.tipo === "gasto" && m.mi_parte_pct < 100 ? `<span class="chip">mi parte ${m.mi_parte_pct}%</span>` : "",
      m.por_cobrar > 0 ? `<span class="chip rev">por cobrar ${dec(m.por_cobrar)}</span>` : ""].join(" ");
    const cat = m.categoria ? m.categoria + (m.subcategoria ? " › " + m.subcategoria : "") : m.tipo.startsWith("transferencia") ? "Transferencia" : "";
    return `<div class="fila" data-accion="editar" data-id="${m.id}" role="button" tabindex="0">
      <div class="izq"><div class="titulo">${h(m.descripcion)}</div><div class="suave">${h(m.fecha)} · ${h(cat)} · ${h(cuentas[m.cuenta_id] || "")}</div><div>${chips}</div></div>
      <div class="monto ${clase}">${signo < 0 ? "−" : "+"}${dec(m.monto)}</div></div>`;
  }).join("") || `<p class="vacio">Sin movimientos en ${h(nombreMes(mes))}.</p>`;
  return `<div class="barra"><h1>Movimientos</h1><button class="mini" data-accion="nuevo">+ Nuevo</button></div>
    <div class="sel-mes"><button class="sec mini" data-accion="mes" data-clave="movs" data-n="-1" aria-label="Mes anterior">‹</button><strong>${h(nombreMes(mes))}</strong>
      <button class="sec mini" data-accion="mes" data-clave="movs" data-n="1" aria-label="Mes siguiente">›</button></div>
    <form data-form="buscar"><label for="q">Buscar</label><input id="q" name="q" value="${h(estado.q)}" placeholder="descripción o nota" type="search"></form>
    <div class="tarjeta">${filas}</div>`;
}

function formMovimiento(m) {
  const nuevo = !m;
  m = m || { tipo: "gasto", fecha: hoyISO(), mi_parte_pct: 100, reembolsable: false, descripcion: "", monto: 0, nota: "", categoria: "" };
  const cat = m.categoria ? (m.subcategoria || m.categoria) : "";
  return `<h1>${nuevo ? "Nuevo movimiento" : "Editar movimiento"}</h1>${datalistCategorias()}
    <form data-form="movimiento" data-id="${nuevo ? "" : m.id}" data-cat="${h(cat)}" data-padre="${h(m.categoria || "")}" class="campos">
      ${nuevo ? `<label for="tipo">Tipo</label><select id="tipo" name="tipo"><option value="gasto">Gasto</option><option value="ingreso">Ingreso</option></select>
        <label for="cuenta_id">Cuenta</label><select id="cuenta_id" name="cuenta_id">${opcionesCuentas(guardado("cuenta_rapida"))}</select>` : ""}
      <label for="descripcion">Descripción</label><input id="descripcion" name="descripcion" value="${h(m.descripcion)}" required>
      <div class="dos"><div><label for="monto">Monto</label><input id="monto" name="monto" inputmode="decimal" value="${nuevo ? "" : dec(m.monto)}" required></div>
      <div><label for="fecha">Fecha</label><input id="fecha" name="fecha" type="date" value="${h(m.fecha)}" required></div></div>
      <label for="categoria">Categoría ${nuevo ? "(vacía = automática)" : ""}</label><input id="categoria" name="categoria" list="cats" value="${h(cat)}" autocomplete="off">
      ${nuevo || m.tipo === "gasto" ? `<div class="dos"><div><label for="mi_parte_pct">Mi parte (%)</label><input id="mi_parte_pct" name="mi_parte_pct" type="number" min="0" max="100" value="${m.mi_parte_pct}"></div>
      <div><label for="reembolsable">¿Me lo reembolsan?</label><select id="reembolsable" name="reembolsable"><option value="0">No</option><option value="1" ${m.reembolsable ? "selected" : ""}>Sí</option></select></div></div>` : ""}
      <label for="nota">Nota</label><input id="nota" name="nota" value="${h(m.nota)}">
      <p></p><button type="submit">Guardar</button>
      ${!nuevo && m.reembolsable && m.por_cobrar > 0 ? `<button type="button" class="sec" data-accion="reembolso" data-id="${m.id}" data-pendiente="${m.por_cobrar}">Registrar reembolso (faltan ${dec(m.por_cobrar)})</button>` : ""}
      ${!nuevo ? `<button type="button" class="peligro" data-accion="eliminar" data-id="${m.id}">Eliminar</button>` : ""}
      <button type="button" class="sec" data-accion="cerrar">Cancelar</button>
    </form>`;
}

// ---------------------------------------------------------------- cuentas
async function vistaCuentas() {
  estado.cuentas = await api("/cuentas");
  const filas = estado.cuentas.map((c) => {
    const credito = c.tipo === "credito"; const valor = credito ? c.deuda : c.saldo;
    return `<div class="fila"><div class="izq"><div class="titulo">${h(c.nombre)}</div><div class="suave">${h(c.tipo)}${credito ? " · deuda" : ""}</div></div>
      <div class="monto ${credito ? (valor > 0 ? "mal" : "") : valor < 0 ? "mal" : ""}">${fmt(valor)}</div></div>`;
  }).join("") || `<p class="vacio">Aún no tienes cuentas.</p>`;
  return `<div class="barra"><h1>Cuentas</h1><button class="mini" data-accion="nueva-cuenta">+ Cuenta</button></div>
    <div class="tarjeta">${filas}</div>
    ${estado.cuentas.length > 1 ? `<button class="sec" style="width:100%" data-accion="transferir">↔ Transferir o pagar tarjeta</button>` : ""}`;
}

// ---------------------------------------------------------------- panel
async function vistaPanel() {
  const ref = estado.ref || hoyISO(); estado.ref = ref;
  const [r, ev] = await Promise.all([api("/panel/resumen", { params: { periodo: estado.periodo, fecha: ref } }),
    api("/panel/evolucion", { params: { meses: 6, hasta: mesDe(ref) } })]);
  const max = Math.max(1, ...r.por_categoria.map((c) => c.total));
  const barras = r.por_categoria.map((c) => `<div class="b"><div class="nom"><span>${h(c.nombre)}</span><span>${fmt(c.total)}</span></div>
    <div class="rel"><span style="width:${Math.round((c.total * 100) / max)}%"></span></div></div>`).join("") || `<p class="vacio">Sin gastos en este periodo.</p>`;
  const ritmo = r.ritmo ? `<div class="tarjeta"><strong>Ritmo del mes</strong>
    <p class="suave">${r.ritmo.estado === "sin_presupuesto" ? "Fija presupuestos para ver tu ritmo." :
      `Llevas ${fmt(r.ritmo.gastado_en_presupuestos)} de ${fmt(r.ritmo.limite_total)} presupuestados. Al ritmo actual terminarías en ${fmt(r.ritmo.proyeccion)} (${r.ritmo.estado === "se_pasaria" ? "te pasarías" : "en ritmo"}).`}</p></div>` : "";
  const titulo = estado.periodo === "mes" ? nombreMes(mesDe(r.desde)) : `${r.desde} al ${r.hasta}`;
  return `<h1>Panel</h1>
    <div class="dos"><button class="${estado.periodo === "semana" ? "" : "sec"}" data-accion="periodo" data-id="semana">Semana</button>
      <button class="${estado.periodo === "mes" ? "" : "sec"}" data-accion="periodo" data-id="mes">Mes</button></div>
    <div class="sel-mes" style="margin-top:10px"><button class="sec mini" data-accion="ref" data-n="-1" aria-label="Anterior">‹</button><strong>${h(titulo)}</strong>
      <button class="sec mini" data-accion="ref" data-n="1" aria-label="Siguiente">›</button></div>
    <div class="rejilla" style="margin-top:10px"><div class="tarjeta"><div class="suave">Ingresos</div><div class="monto ingreso">${fmt(r.ingresos)}</div></div>
      <div class="tarjeta"><div class="suave">Gastos propios</div><div class="monto">${fmt(r.gastos_propios)}</div></div>
      <div class="tarjeta"><div class="suave">Balance</div><div class="monto ${r.balance < 0 ? "mal" : "ok"}">${fmt(r.balance)}</div></div>
      <div class="tarjeta"><div class="suave">Promedio diario</div><div class="monto">${fmt(r.promedio_diario)}</div></div></div>
    ${ritmo}<h2>Por categoría</h2><div class="tarjeta barras">${barras}</div>
    <h2>Por día</h2><div class="tarjeta">${graficoDias(r)}</div>
    <h2>Últimos 6 meses</h2><div class="tarjeta">${graficoEvolucion(ev)}</div>`;
}

function graficoDias(r) {
  if (!r.por_dia.length) return `<p class="vacio">Sin gastos.</p>`;
  const max = Math.max(1, ...r.por_dia.map((d) => d.total)), n = r.por_dia.length, w = 300 / n;
  return `<svg class="grafico" viewBox="0 0 300 100" preserveAspectRatio="none" role="img" aria-label="Gasto por día">${r.por_dia.map((d, i) => {
    const alto = Math.max(2, (d.total / max) * 90);
    return `<rect x="${i * w + w * 0.15}" y="${100 - alto}" width="${w * 0.7}" height="${alto}" rx="2" fill="var(--marca)"><title>${h(d.fecha)}: ${dec(d.total)}</title></rect>`;
  }).join("")}</svg>`;
}

function graficoEvolucion(ev) {
  const max = Math.max(1, ...ev.flatMap((m) => [m.ingresos, m.gastos_propios])), w = 300 / ev.length;
  const barras = ev.map((m, i) => {
    const a = (m.ingresos / max) * 80, b = (m.gastos_propios / max) * 80, x = i * w;
    return `<rect x="${x + w * 0.08}" y="${90 - a}" width="${w * 0.38}" height="${Math.max(a, 1)}" fill="var(--ok)"><title>${h(m.mes)} ingresos ${dec(m.ingresos)}</title></rect>
      <rect x="${x + w * 0.5}" y="${90 - b}" width="${w * 0.38}" height="${Math.max(b, 1)}" fill="var(--marca)"><title>${h(m.mes)} gastos ${dec(m.gastos_propios)}</title></rect>
      <text x="${x + w / 2}" y="100" font-size="8" text-anchor="middle" fill="var(--suave)">${h(m.mes.slice(5))}</text>`;
  }).join("");
  return `<svg class="grafico" viewBox="0 0 300 104" role="img" aria-label="Ingresos y gastos por mes">${barras}</svg>
    <p class="suave"><span class="ok">■</span> ingresos &nbsp; <span style="color:var(--marca)">■</span> gastos propios</p>`;
}

// ---------------------------------------------------------------- más
const MENU = [["presupuestos", "🎯", "Presupuestos"], ["alertas", "⚠️", "Alertas"], ["cobrar", "🤝", "Por cobrar"], ["asistente", "💬", "Asistente"],
  ["resumen", "📝", "Resumen y consejos"], ["importar", "⬆️", "Importar archivo"], ["ajustes", "⚙️", "Ajustes"]];

async function vistaMas() {
  if (!estado.sub) {
    return `<h1>Más</h1><div class="tarjeta">${MENU.map(([id, ic, t]) =>
      `<div class="fila" data-accion="ir-sub" data-id="${id}" role="button" tabindex="0"><div class="izq titulo">${ic} ${t}</div><span class="suave">›</span></div>`).join("")}</div>`;
  }
  const volver = `<button class="sec mini" data-accion="ir-sub" data-id="">‹ Más</button>`;
  const subs = { presupuestos: subPresupuestos, alertas: subAlertas, cobrar: subCobrar, asistente: subAsistente, resumen: subResumen, importar: subImportar, ajustes: subAjustes };
  return `${volver}${await subs[estado.sub]()}`;
}

async function subPresupuestos() {
  const mes = mesActual("pres");
  const d = await api("/presupuestos", { params: { mes } });
  return `<div class="barra"><h1>Presupuestos</h1><button class="mini" data-accion="nuevo-presupuesto">+ Fijar</button></div>
    <div class="sel-mes"><button class="sec mini" data-accion="mes" data-clave="pres" data-n="-1" aria-label="Mes anterior">‹</button><strong>${h(nombreMes(mes))}</strong>
      <button class="sec mini" data-accion="mes" data-clave="pres" data-n="1" aria-label="Mes siguiente">›</button></div>
    <div class="tarjeta">${d.presupuestos.map(barraPresupuesto).join("") || `<p class="vacio">Sin presupuestos este mes.</p>`}</div>
    <p class="suave">Solo cuenta tu parte de los gastos compartidos; las transferencias y pagos de tarjeta no cuentan.</p>`;
}

async function subAlertas() {
  const lista = await api("/alertas", { params: { limite: 100 } });
  const filas = lista.map((a) => `<div class="fila"><div class="izq"><div class="titulo">${a.tipo === "duplicado" ? "Posible duplicado" : "Gasto inusual"}: ${h(a.descripcion)}</div>
    <div class="suave">${h(a.fecha)} · ${dec(a.monto)} · ${h(a.estado)}${a.prioridad != null ? ` · prioridad ${Math.round(a.prioridad * 100)}%` : ""}</div>
    <div class="suave">${h(a.motivo)}</div></div>
    ${a.estado === "nueva" ? `<div><button class="mini sec" data-accion="alerta" data-id="${a.id}" data-estado="vista">Vista</button>
    <button class="mini sec" data-accion="alerta" data-id="${a.id}" data-estado="descartada">Descartar</button></div>` : ""}</div>`).join("");
  return `<h1>Alertas</h1><div class="tarjeta">${filas || `<p class="vacio">No hay alertas.</p>`}</div>`;
}

async function subCobrar() {
  const d = await api("/por-cobrar");
  const filas = d.movimientos.map((m) => `<div class="fila"><div class="izq"><div class="titulo">${h(m.descripcion)}</div>
    <div class="suave">${h(m.fecha)} · ${h(m.estado_reembolso)} · total ${dec(m.monto)}</div></div>
    <div><div class="monto">${fmt(m.por_cobrar)}</div><button class="mini sec" data-accion="reembolso" data-id="${m.id}" data-pendiente="${m.por_cobrar}">Cobrado</button></div></div>`).join("");
  return `<h1>Por cobrar</h1><div class="tarjeta"><div class="suave">Total pendiente</div><div class="grande">${fmt(d.total)}</div></div>
    <div class="tarjeta">${filas || `<p class="vacio">No te deben nada.</p>`}</div>`;
}

async function subAsistente() {
  const burbujas = estado.chat.map((m) => `<div class="burbuja ${m.yo ? "yo" : "bot"}">${h(m.texto)}${m.items ? `<ul>${m.items.map((i) => `<li>${h(i.fecha)} · ${h(i.descripcion)} · ${dec(i.monto)}</li>`).join("")}</ul>` : ""}</div>`).join("");
  return `<h1>Asistente</h1><div class="chat">${burbujas || `<p class="vacio">Pregunta, por ejemplo: «¿cuánto gasté en transporte el mes pasado?»</p>`}</div>
    <form data-form="pregunta" class="rapido"><input name="pregunta" placeholder="Escribe tu pregunta" autocomplete="off" required aria-label="Pregunta"><button type="submit">Enviar</button></form>`;
}

async function subResumen() {
  const mes = mesActual("resumen");
  const d = await api("/resumen", { params: { mes } });
  return `<h1>Resumen</h1><div class="sel-mes"><button class="sec mini" data-accion="mes" data-clave="resumen" data-n="-1" aria-label="Mes anterior">‹</button><strong>${h(nombreMes(mes))}</strong>
    <button class="sec mini" data-accion="mes" data-clave="resumen" data-n="1" aria-label="Mes siguiente">›</button></div>
    <div class="tarjeta"><strong>Consejos</strong><ul>${d.consejos.map((c) => `<li>${h(c)}</li>`).join("")}</ul></div>
    <div class="tarjeta" id="texto-resumen"><p>${h(d.texto)}</p><p class="suave">Redacción: ${d.redaccion === "llm" ? "IA local" : "reglas"}</p></div>
    <button class="sec" data-accion="reescribir">Reescribir con IA local</button>`;
}

async function subImportar() {
  return `<h1>Importar archivo</h1><div class="tarjeta"><p class="suave">Acepta .tsv o .csv con las columnas Date, Account, Category, Subcategory, Note, Amount, Income/Expense y Description.
    No se duplican movimientos ya importados.</p>
    <form data-form="importar" class="campos"><label for="archivo">Archivo</label><input id="archivo" name="archivo" type="file" accept=".tsv,.csv,.txt" required>
    <p></p><button type="submit">Importar</button></form><div id="resultado-importar"></div></div>`;
}

async function subAjustes() {
  return `<h1>Ajustes</h1><div class="tarjeta"><p class="suave">Sesión: ${h(estado.correo)}</p>
    <form data-form="moneda" class="campos"><label for="moneda">Moneda (3 letras, por ejemplo USD)</label><input id="moneda" name="moneda" value="${h(estado.moneda)}" maxlength="3" required>
    <p></p><button type="submit">Guardar moneda</button></form></div>
    <p class="suave">En el celular, abre el menú del navegador y elige «Agregar a la pantalla de inicio».</p>
    <button class="peligro" data-accion="salir">Cerrar sesión</button>`;
}

// ---------------------------------------------------------------- acciones (clics)
const acciones = {
  vista(el) { estado.vista = el.dataset.id; estado.sub = null; pintar(); },
  "ir-sub"(el) { estado.vista = "mas"; estado.sub = el.dataset.id || null; pintar(); },
  reintentar() { estado.correo = ""; pintar(); },
  modo() { estado.modo = estado.modo === "entrar" ? "registro" : "entrar"; pintar(); },
  cerrar() { cerrarModal(); },
  salir() { cerrarSesion(); },
  mes(el) { const k = el.dataset.clave; estado.meses[k] = sumarMeses(mesActual(k), Number(el.dataset.n)); pintar(); },
  periodo(el) { estado.periodo = el.dataset.id; pintar(); },
  ref(el) {
    const n = Number(el.dataset.n), ref = estado.ref || hoyISO();
    estado.ref = estado.periodo === "semana" ? sumarDias(ref, 7 * n) : (() => { const m = sumarMeses(mesDe(ref), n); return m === mesDe(hoyISO()) ? hoyISO() : finDeMes(m); })();
    pintar();
  },
  nuevo() { abrirModal(formMovimiento(null)); },
  async editar(el) {
    try {
      const mes = mesActual("movs");
      const lista = await api("/movimientos", { params: { desde: mes + "-01", hasta: finDeMes(mes), limite: 300 } });
      const m = lista.find((x) => String(x.id) === el.dataset.id);
      if (!m) return;
      if (m.tipo.startsWith("transferencia")) {
        abrirModal(`<h1>Transferencia</h1><p>${h(m.descripcion)} · ${dec(m.monto)}</p><p class="suave">Las transferencias no se editan; puedes eliminarlas (se elimina el par).</p>
          <button class="peligro" data-accion="eliminar" data-id="${m.id}">Eliminar</button><button class="sec" data-accion="cerrar">Cancelar</button>`);
      } else abrirModal(formMovimiento(m));
    } catch (e) { aviso(e.message, true); }
  },
  async eliminar(el) {
    if (!confirm("¿Eliminar este movimiento?")) return;
    try { await api("/movimientos/" + el.dataset.id, { metodo: "DELETE" }); cerrarModal(); aviso("Eliminado"); await recargar(); } catch (e) { aviso(e.message, true); }
  },
  "nueva-cuenta"() {
    abrirModal(`<h1>Nueva cuenta</h1><form data-form="cuenta" class="campos"><label for="nombre">Nombre</label><input id="nombre" name="nombre" required>
      <label for="tipo">Tipo</label><select id="tipo" name="tipo"><option value="debito">Débito</option><option value="efectivo">Efectivo</option><option value="ahorro">Ahorro</option><option value="credito">Tarjeta de crédito</option></select>
      <label for="saldo_inicial">Saldo inicial (en tarjetas, deuda inicial)</label><input id="saldo_inicial" name="saldo_inicial" inputmode="decimal" value="0">
      <p></p><button type="submit">Crear</button><button type="button" class="sec" data-accion="cerrar">Cancelar</button></form>`);
  },
  transferir() {
    abrirModal(`<h1>Transferir</h1><form data-form="transferencia" class="campos">
      <label for="origen_id">Desde</label><select id="origen_id" name="origen_id">${opcionesCuentas(null)}</select>
      <label for="destino_id">Hacia (si es una tarjeta, es un pago)</label><select id="destino_id" name="destino_id">${opcionesCuentas(estado.cuentas[1] && estado.cuentas[1].id)}</select>
      <div class="dos"><div><label for="monto">Monto</label><input id="monto" name="monto" inputmode="decimal" required></div>
      <div><label for="fecha">Fecha</label><input id="fecha" name="fecha" type="date" value="${hoyISO()}" required></div></div>
      <label for="nota">Nota</label><input id="nota" name="nota"><p></p><button type="submit">Transferir</button><button type="button" class="sec" data-accion="cerrar">Cancelar</button></form>`);
  },
  "nuevo-presupuesto"() {
    abrirModal(`<h1>Fijar presupuesto</h1>${datalistCategorias()}<form data-form="presupuesto" class="campos">
      <label for="categoria">Categoría (debe existir)</label><input id="categoria" name="categoria" list="cats" required autocomplete="off">
      <label for="limite">Límite mensual</label><input id="limite" name="limite" inputmode="decimal" required>
      <p class="suave">Para ${h(nombreMes(mesActual("pres")))}.</p><button type="submit">Guardar</button><button type="button" class="sec" data-accion="cerrar">Cancelar</button></form>`);
  },
  reembolso(el) {
    abrirModal(`<h1>Registrar reembolso</h1><form data-form="reembolso" data-id="${el.dataset.id}" class="campos">
      <label for="cuenta_id">Cuenta donde entró el dinero</label><select id="cuenta_id" name="cuenta_id">${opcionesCuentas(null)}</select>
      <label for="monto">Monto (faltan ${dec(Number(el.dataset.pendiente))})</label><input id="monto" name="monto" inputmode="decimal" value="${dec(Number(el.dataset.pendiente))}" required>
      <label for="fecha">Fecha</label><input id="fecha" name="fecha" type="date" value="${hoyISO()}" required><p></p>
      <button type="submit">Guardar</button><button type="button" class="sec" data-accion="cerrar">Cancelar</button></form>`);
  },
  async alerta(el) {
    try { await api("/alertas/" + el.dataset.id, { metodo: "PATCH", cuerpo: { estado: el.dataset.estado } }); await recargar(); } catch (e) { aviso(e.message, true); }
  },
  async reescribir() {
    aviso("Reescribiendo con la IA local…");
    try {
      const d = await api("/resumen", { params: { mes: mesActual("resumen"), redactar: "true" } });
      $("#texto-resumen").innerHTML = `<p>${h(d.texto)}</p><p class="suave">Redacción: ${d.redaccion === "llm" ? "IA local" : "reglas (la IA local no estaba disponible o cambió una cifra)"}</p>`;
    } catch (e) { aviso(e.message, true); }
  },
};

async function recargar() { await pintar(); }

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-accion]");
  if (el && acciones[el.dataset.accion]) acciones[el.dataset.accion](el);
  else if (e.target.id === "modal") cerrarModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") cerrarModal();
  if ((e.key === "Enter" || e.key === " ") && e.target.matches('[role="button"][data-accion]')) { e.preventDefault(); e.target.click(); }
});

// ---------------------------------------------------------------- formularios
const formularios = {
  async acceso(f) {
    const cuerpo = { correo: f.correo.value, contrasena: f.contrasena.value };
    if (estado.modo === "registro") await api("/auth/registro", { metodo: "POST", cuerpo });
    const t = await api("/auth/login", { metodo: "POST", cuerpo });
    estado.token = t.token; guardar("token", t.token); estado.correo = "";
    await pintar();
  },
  async rapido(f) {
    guardar("cuenta_rapida", f.cuenta_id.value);
    const m = await api("/movimientos/frase", { metodo: "POST", cuerpo: { frase: f.frase.value, cuenta_id: Number(f.cuenta_id.value) } });
    aviso(`Guardado: ${m.descripcion} · ${dec(m.monto)}${m.categoria ? " · " + m.categoria : ""}${m.requiere_revision ? " (revisar categoría)" : ""}`);
    estado.categorias = await api("/categorias"); await pintar();
  },
  async buscar(f) { estado.q = f.q.value.trim(); await pintar(); },
  async movimiento(f) {
    const id = f.dataset.id, base = {
      descripcion: f.descripcion.value, monto: f.monto.value, fecha: f.fecha.value, nota: f.nota.value,
      mi_parte_pct: f.mi_parte_pct ? Number(f.mi_parte_pct.value) : 100, reembolsable: f.reembolsable ? f.reembolsable.value === "1" : false,
    };
    const cat = f.categoria.value.trim();
    if (id) {
      // solo se envía la categoría si la persona la cambió; una subcategoría conserva su categoría padre
      if (cat && cat !== f.dataset.cat) base.categoria = cat;
      if (!f.mi_parte_pct) { delete base.mi_parte_pct; delete base.reembolsable; }
      await api("/movimientos/" + id, { metodo: "PATCH", cuerpo: base });
    } else {
      guardar("cuenta_rapida", f.cuenta_id.value);
      await api("/movimientos", { metodo: "POST", cuerpo: { ...base, tipo: f.tipo.value, cuenta_id: Number(f.cuenta_id.value), categoria: cat || undefined } });
    }
    cerrarModal(); aviso("Guardado"); estado.categorias = await api("/categorias"); await pintar();
  },
  async cuenta(f) {
    await api("/cuentas", { metodo: "POST", cuerpo: { nombre: f.nombre.value, tipo: f.tipo.value, saldo_inicial: f.saldo_inicial.value || "0" } });
    cerrarModal(); aviso("Cuenta creada"); await pintar();
  },
  async transferencia(f) {
    await api("/transferencias", { metodo: "POST", cuerpo: { origen_id: Number(f.origen_id.value), destino_id: Number(f.destino_id.value), monto: f.monto.value, fecha: f.fecha.value, nota: f.nota.value } });
    cerrarModal(); aviso("Transferencia registrada"); await pintar();
  },
  async presupuesto(f) {
    await api("/presupuestos", { metodo: "PUT", cuerpo: { categoria: f.categoria.value, mes: mesActual("pres"), limite: f.limite.value } });
    cerrarModal(); aviso("Presupuesto guardado"); await pintar();
  },
  async reembolso(f) {
    await api(`/movimientos/${f.dataset.id}/reembolsos`, { metodo: "POST", cuerpo: { cuenta_id: Number(f.cuenta_id.value), monto: f.monto.value, fecha: f.fecha.value } });
    cerrarModal(); aviso("Reembolso registrado"); await pintar();
  },
  async pregunta(f) {
    const texto = f.pregunta.value.trim(); estado.chat.push({ yo: true, texto });
    estado.chat.push({ yo: false, texto: "Pensando… (con el modelo local puede tardar hasta un minuto)" });
    const espera = estado.chat.length - 1;
    await pintar();  // muestra la pregunta y la burbuja de espera mientras llega la respuesta
    try {
      const d = await api("/asistente/preguntar", { metodo: "POST", cuerpo: { pregunta: texto, fecha: hoyISO() } });
      estado.chat[espera] = { yo: false, texto: d.respuesta, items: d.movimientos };
    } catch (e) { estado.chat[espera] = { yo: false, texto: e.message }; }
    await pintar();
  },
  async importar(f) {
    const fd = new FormData(); fd.append("archivo", f.archivo.files[0]);
    const d = await api("/importar", { metodo: "POST", form: fd });
    const malos = d.invalidos.map((x) => `<li>Línea ${x.linea}: ${h(x.motivo)}</li>`).join("");
    $("#resultado-importar").innerHTML = `<p><strong>${d.importados}</strong> importados · <strong>${d.duplicados}</strong> duplicados omitidos · <strong>${d.invalidos.length}</strong> inválidos
      ${d.cuentas_creadas.length ? `<br><span class="suave">Cuentas creadas: ${h(d.cuentas_creadas.join(", "))}</span>` : ""}</p>${malos ? `<ul>${malos}</ul>` : ""}`;
    estado.cuentas = await api("/cuentas"); estado.categorias = await api("/categorias");
  },
  async moneda(f) {
    const r = await api("/yo", { metodo: "PATCH", cuerpo: { moneda: f.moneda.value } });
    estado.moneda = r.moneda; aviso("Moneda guardada"); await pintar();
  },
};

document.addEventListener("submit", async (e) => {
  const f = e.target.closest("form[data-form]");
  if (!f) return;
  e.preventDefault();
  const boton = f.querySelector('button[type="submit"]'); if (boton) boton.disabled = true;
  try { await formularios[f.dataset.form](f); } catch (err) { aviso(err.message, true); }
  finally { if (boton && boton.isConnected) boton.disabled = false; }
});

// ---------------------------------------------------------------- inicio de la app
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
  navigator.serviceWorker.register("/sw.js").catch(() => { /* la app funciona sin el servicio sin conexión */ });
}
pintar();

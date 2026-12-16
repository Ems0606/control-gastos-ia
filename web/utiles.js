"use strict";
/* Funciones puras (sin DOM ni estado) para poder probarlas con node. */

const h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function mesDe(iso) { return iso.slice(0, 7); }
function sumarMeses(mes, n) { const [a, m] = mes.split("-").map(Number); const d = new Date(a, m - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`; }
function sumarDias(iso, n) {  // con las partes locales de la fecha: pasar por UTC corre el día en zonas muy adelantadas
  const d = new Date(iso + "T12:00:00"); d.setDate(d.getDate() + n);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function finDeMes(mes) { const [a, m] = mes.split("-").map(Number); return `${mes}-${String(new Date(a, m, 0).getDate()).padStart(2, "0")}`; }
const NOMBRES_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
function nombreMes(mes) { const [a, m] = mes.split("-").map(Number); return `${NOMBRES_MES[m - 1]} ${a}`; }
function dec(c) { return ((c ?? 0) / 100).toFixed(2); }

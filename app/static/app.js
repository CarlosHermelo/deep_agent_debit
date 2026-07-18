"use strict";

const $ = (id) => document.getElementById(id);
let currentExecutionId = null;

async function api(path, opts) {
  const res = await fetch(path, opts);
  const text = await res.text();
  let data;
  try { data = JSON.parse(text); } catch { data = { raw: text }; }
  return { ok: res.ok, status: res.status, data };
}

function setStatus(msg, kind) {
  const el = $("status-line");
  el.innerHTML = msg || "";
  el.className = "status-line" + (kind ? " " + kind : "");
}

function badge(text, kind) {
  return `<span class="badge ${kind}">${text}</span>`;
}

async function send() {
  const message = $("query").value.trim();
  if (!message) return;
  $("btn-send").disabled = true;
  $("answer").textContent = "";
  $("hitl").innerHTML = "";
  setStatus("Ejecutando…");

  const body = JSON.stringify({
    message,
    thread_id: null,
    memory_mode: $("memory-mode").value,
  });
  const { ok, status, data } = await api("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
  });
  $("btn-send").disabled = false;

  if (status === 503) {
    setStatus("Modelo no configurado: falta GOOGLE_API_KEY en .env.", "error");
    $("answer").innerHTML = '<span class="muted">No se puede consultar al agente sin clave del modelo.</span>';
    return;
  }
  if (!ok && !data.execution_id) {
    setStatus("Error de conectividad o del servidor.", "error");
    return;
  }

  currentExecutionId = data.execution_id;
  renderAnswer(data);
  if (currentExecutionId) await loadTechnical(currentExecutionId);
}

function renderAnswer(data) {
  const st = data.status;
  if (st === "completed") setStatus("Completada " + badge("OK", "ok"), "ok");
  else if (st === "pending_review") setStatus("Pendiente de revisión humana", "warn");
  else if (st === "limit_exceeded") setStatus("Límite excedido: " + (data.reason || ""), "warn");
  else if (st === "error") setStatus("Error: " + (data.error_code || ""), "error");
  $("answer").textContent = data.answer || "(sin texto)";

  if (data.requires_human_review || st === "pending_review") renderReviewCard(data);
}

function renderReviewCard(data) {
  const html = `
    <div class="card review">
      <h3>${badge("Pendiente de revisión", "warn")} Conclusión provisional</h3>
      <div>${(data.answer || "").replace(/</g, "&lt;")}</div>
      <div class="actions">
        <button onclick="resume('approve')">Confirmar</button>
        <button class="btn-edit" onclick="resume('edit')">Corregir</button>
        <button class="btn-reject" onclick="resume('reject')">Rechazar</button>
      </div>
    </div>`;
  $("hitl").innerHTML = html;
}

async function resume(decision) {
  if (!currentExecutionId) return;
  setStatus("Reanudando…");
  const { data } = await api(`/api/executions/${currentExecutionId}/resume`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision, edited_payload: null }),
  });
  $("hitl").innerHTML = "";
  renderAnswer(data);
  await loadTechnical(currentExecutionId);
}

async function loadTechnical(id) {
  const { data } = await api(`/api/executions/${id}`);
  if (!data.execution) return;
  const e = data.execution;
  $("exec-meta").innerHTML = `
    <div><b>ID:</b> ${e.id_execution}</div>
    <div><b>Thread:</b> ${e.thread_id}</div>
    <div><b>Cliente:</b> ${e.id_client ?? "—"}</div>
    <div><b>Estado:</b> ${e.status}</div>
    <div><b>Modo memoria:</b> ${e.memory_mode}</div>`;

  const t = data.totals || {};
  const cached = t.cached_input_tokens == null ? "no_reportado" : t.cached_input_tokens;
  $("metrics").innerHTML = `
    <div><b>Llamadas al modelo:</b> ${t.model_calls ?? 0}</div>
    <div><b>Tokens in/out/total:</b> ${t.input_tokens ?? 0} / ${t.output_tokens ?? 0} / ${t.total_tokens ?? 0}</div>
    <div><b>Tokens cache:</b> ${cached}</div>
    <div><b>Latencia total:</b> ${t.total_latency_ms ?? 0} ms</div>`;

  const ev = data.events || [];
  const mem = ev.filter((x) => x.event_type === "memory_retrieved");
  $("memories").innerHTML = mem.length
    ? mem.map((m) => `<div>• ${JSON.parse(m.payload_json).id || ""}</div>`).join("")
    : '<span class="muted">Ninguna recuperada.</span>';

  const comps = ev.filter((x) =>
    ["skill_loaded", "subagent_started", "subagent_completed", "tool_started", "tool_completed"].includes(x.event_type)
  );
  $("components").innerHTML = comps.length
    ? comps.map((c) => `<div>${c.event_type} — <b>${c.component || ""}</b></div>`).join("")
    : '<span class="muted">Sin componentes registrados.</span>';

  $("events").innerHTML = ev.length
    ? ev.map((x) => `${x.created_at?.slice(11, 19) || ""} ${x.event_type} ${x.component || ""}`).join("<br/>")
    : '<span class="muted">Sin eventos.</span>';
}

async function openHistory() {
  const { data } = await api("/api/executions?limit=30");
  const items = data.items || [];
  $("history-list").innerHTML = items.length
    ? items.map((x) =>
        `<div style="padding:6px 0;border-bottom:1px solid #eee;cursor:pointer" onclick="pick('${x.id_execution}')">
           <b>${x.id_execution.slice(0, 8)}</b> — cliente ${x.id_client ?? "—"} — ${x.status} — ${x.total_tokens} tok
         </div>`).join("")
    : "<span>Sin ejecuciones aún.</span>";
  $("history-dialog").showModal();
}

async function pick(id) {
  currentExecutionId = id;
  $("history-dialog").close();
  await loadTechnical(id);
}

window.resume = resume;
window.pick = pick;
$("btn-send").addEventListener("click", send);
$("btn-history").addEventListener("click", openHistory);
$("close-history").addEventListener("click", () => $("history-dialog").close());

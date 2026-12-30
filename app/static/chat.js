import {formatAnswer} from "./answer-format.js";
import {textBuffer} from "./text-buffer.js";

const select = selector => document.querySelector(selector);
const formatOption = select("#enhanced-format");
const form = select("form"), input = select("textarea"), status = select("#status");
const reset = select("#reset"), send = select("#send"), main = select("main");
let id, controller, showAll;

async function request(path, options) {
  const response = await fetch(path, options);
  if (response.status === 404) {
    id = null;
    throw Error("La conversación caducó. Reinicia el chat para empezar otra.");
  }
  if (!response.ok) {
    const {detail} = await response.json();
    throw Error(typeof detail === "string" ? detail : "Revisa la pregunta e inténtalo de nuevo.");
  }
  return response;
}

async function* readEvents(body) {
  let buffer = "";
  for await (const chunk of body.pipeThrough(new TextDecoderStream())) {
    const lines = (buffer + chunk).split("\n");
    buffer = lines.pop();
    for (const line of lines) yield JSON.parse(line);
  }
  throw Error("La conexión se cerró antes de confirmar la respuesta.");
}

function bubble(text, style = "") {
  const item = document.createElement("article");
  item.className = style;
  item.textContent = text;
  select("#messages").append(item);
  main.scrollTop = main.scrollHeight;
  return item;
}

function finish(item, result, enhanced) {
  if (enhanced) item.innerHTML = formatAnswer(result.answer);
  else item.textContent = result.answer;
  const pages = new Set(result.sources.map(source => source.page));
  if (pages.size) item.append(document.createElement("br"));
  for (const page of pages) {
    const link = document.createElement("a");
    link.href = "/guide#page=" + page;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "Guía · pág. " + page + " ↗";
    item.append(link);
  }
  status.textContent = result.evidence_sufficient ? "" : "La información disponible es limitada.";
}

async function ask(question) {
  if (!question || controller) return;
  const enhanced = formatOption.checked;
  formatOption.disabled = true;
  controller = new AbortController();
  const {signal} = controller;
  reset.disabled = input.disabled = true;
  send.textContent = "Detener";
  select("section").hidden = true;
  input.value = "";
  bubble(question, "question");
  const reply = bubble("", enhanced ? "" : "plain-answer");
  const nearBottom = () => main.scrollHeight - main.clientHeight - main.scrollTop < 80;
  let shown = "";
  const buffer = textBuffer(part => {
    const follow = nearBottom();
    shown += part;
    if (enhanced) reply.innerHTML = formatAnswer(shown);
    else reply.textContent = shown;
    if (follow) main.scrollTop = main.scrollHeight;
  });
  status.textContent = "Conectando…";
  try {
    if (!id) {
      const start = await request("/conversations", {method:"POST", signal});
      id = (await start.json()).conversation_id;
    }
    const response = await request('/conversations/' + id + '/messages/stream', {
      method:"POST", signal, headers:{"Content-Type":"application/json"},
      body:JSON.stringify({question, enhanced_format: enhanced})
    });
    for await (const {type, data} of readEvents(response.body)) {
      if (type === "error") throw Error(data);
      if (type === "status") status.textContent = data;
      if (type === "delta") {
        status.textContent = "Respuesta provisional · Generando…";
        reply.classList.add("writing");
        buffer.push(data);
      }
      if (type === "done") {
        // El servidor ya ha guardado el turno. Aquí solo queda mostrarlo.
        showAll = buffer.flush;
        send.textContent = "Ver todo";
        status.textContent = "Respuesta validada";
        await buffer.complete();
        const follow = nearBottom();
        finish(reply, data, enhanced);
        if (follow) main.scrollTop = main.scrollHeight;
        return;
      }
    }
  } catch (error) {
    reply.className = "error";
    reply.textContent = signal.aborted ? "Respuesta detenida." :
      error instanceof TypeError ? "No se pudo mantener la conexión. Vuelve a intentarlo." : error.message;
    input.value = question;
    status.textContent = "";
  } finally {
    buffer.dispose();
    reply.classList.remove("writing");
    showAll = null;
    controller = null;
    reset.disabled = input.disabled = formatOption.disabled = false;
    send.textContent = "Enviar ↑";
    input.focus();
  }
}

form.onsubmit = event => {
  event.preventDefault();
  if (showAll) showAll();
  else if (controller) controller.abort();
  else ask(input.value.trim());
};
input.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
};
for (const button of document.querySelectorAll("section button")) {
  button.onclick = () => ask(button.textContent);
}
reset.onclick = async () => {
  reset.disabled = send.disabled = input.disabled = true;
  try {
    if (id) await request('/conversations/' + id + '/messages', {method:"DELETE"});
    select("#messages").replaceChildren();
    select("section").hidden = false;
    status.textContent = input.value = "";
  } catch {
    status.textContent = "No se pudo reiniciar. Inténtalo otra vez.";
  } finally {
    reset.disabled = send.disabled = input.disabled = false;
  }
};

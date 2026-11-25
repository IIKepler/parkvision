(() => {
  "use strict";
  const root = document.querySelector("#operational-visits");
  if (!root) return;
  const cards = document.querySelector("#visit-cards");
  const status = document.querySelector("#visit-status");
  const csrf = document.querySelector('[name="csrfmiddlewaretoken"]').value;
  const dialog = document.querySelector("#visit-exit-dialog");
  const historyButton = document.querySelector("#visit-history");
  let history = false, page = 1, pages = 1, controller, activeExit, trigger;
  let serverBase = Date.now(), clientBase = Date.now(), received = performance.now(), administrator = false;
  const now = () => serverBase + Math.max(Date.now() - clientBase, performance.now() - received);
  function text(tag, value, parent, className) {
    const el = document.createElement(tag);
    el.textContent = value;
    if (className) el.className = className;
    parent.append(el);
    return el;
  }
  function conceal() {
    for (const card of cards.children) {
      const due = Number(card.dataset.due);
      const expired = now() >= due;
      if (expired && !administrator) card.querySelector(".visit-contact")?.remove();
      const timer = card.querySelector(".visit-timer");
      if (!timer) continue;
      const total = Math.max(0, Math.ceil((due - now()) / 1000));
      timer.textContent = expired ? "Plazo alcanzado" : `${Math.floor(total / 3600).toString().padStart(2, "0")}:${Math.floor(total / 60 % 60).toString().padStart(2, "0")}:${(total % 60).toString().padStart(2, "0")}`;
      card.querySelector(".visit-condition").textContent = expired ? "Sin salida confirmada" : "Vigente";
    }
  }
  function render(data) {
    serverBase = Date.parse(data.now); clientBase = Date.now(); received = performance.now();
    administrator = data.administrator;
    cards.replaceChildren();
    for (const item of data.items) {
      const card = text("article", "", cards, "operational-visit-card");
      card.dataset.visit = item.id;
      card.dataset.due = Date.parse(item.due_at);
      text("h3", `Visita #${item.id}`, card);
      text("p", item.status, card, "visit-condition");
      if (!item.closed_at) text("p", "", card, "visit-timer");
      if (item.contact && (administrator || now() < Date.parse(item.due_at))) {
        const contact = text("dl", "", card, "visit-contact");
        for (const [label, value] of [["Nombre declarado", item.contact.declared_name], ["Celular", item.contact.phone], ["Matrícula", item.contact.plate]]) {
          text("dt", label, contact); text("dd", value, contact);
        }
      }
      text("p", `Ingreso: ${new Date(item.started_at).toLocaleString("es-CL")}`, card);
      if (item.closed_at) text("p", `Salida: ${new Date(item.closed_at).toLocaleString("es-CL")}`, card);
      else {
        const button = text("button", "Registrar salida", card, "secondary");
        button.type = "button";
        button.addEventListener("click", () => {
          activeExit = item.id; trigger = button;
          document.querySelector("#visit-exit-reference").textContent = `Visita #${item.id}`;
          dialog.showModal();
        });
      }
    }
    conceal();
    page = data.page; pages = data.pages;
    document.querySelector("#visits-page").textContent = `${page} / ${pages}`;
    document.querySelector("#visits-previous").disabled = page <= 1;
    document.querySelector("#visits-next").disabled = page >= pages;
    document.querySelector(".visit-pages").hidden = pages <= 1;
    status.textContent = data.items.length ? "" : history ? "Sin visitas en el historial." : "Sin visitas en curso.";
  }
  async function load() {
    controller?.abort(); controller = new AbortController();
    try {
      const res = await fetch(`${root.dataset.stateUrl}?history=${history ? 1 : 0}&page=${page}`, {cache: "no-store", signal: controller.signal});
      if (!res.ok || res.redirected) throw new Error();
      const data = await res.json();
      const permitted = new Set(data.items.filter(item => item.contact).map(item => String(item.id)));
      for (const card of cards.children) {
        if (!permitted.has(card.dataset.visit)) card.querySelector(".visit-contact")?.remove();
      }
      // Do not replace focused actions or an open confirmation while polling.
      if (!dialog.open && !cards.contains(document.activeElement)) render(data);
      else if (!data.administrator) administrator = false;
    } catch (error) {
      if (error.name !== "AbortError") {
        cards.querySelectorAll(".visit-contact").forEach(el => el.remove());
        status.textContent = "Sin conexión. Reintentando…";
      }
    }
    conceal();
  }
  historyButton?.addEventListener("click", () => {
    history = !history; page = 1;
    historyButton.setAttribute("aria-pressed", String(history));
    historyButton.textContent = history ? "Ver en curso" : "Ver historial";
    root.querySelector("h2").textContent = history ? "Historial" : "En curso";
    cards.replaceChildren(); load();
  });
  document.querySelector("#visits-previous").onclick = () => {page--; load();};
  document.querySelector("#visits-next").onclick = () => {page++; load();};
  dialog.addEventListener("close", () => trigger?.isConnected && trigger.focus());
  document.querySelector("#visit-exit-cancel").onclick = () => dialog.close();
  document.querySelector("#visit-exit-confirm").onclick = async (event) => {
    const button = event.currentTarget; button.disabled = true;
    try {
      const res = await fetch(root.dataset.exitTemplate.replace("/0/", `/${activeExit}/`), {
        method: "POST", headers: {"X-CSRFToken": csrf, "Content-Type": "application/x-www-form-urlencoded"}, body: "confirm=yes",
      });
      if (!res.ok || res.redirected) throw new Error();
      dialog.close(); cards.replaceChildren(); await load();
    } catch { status.textContent = "No se registró la salida. Inténtalo de nuevo."; }
    finally {button.disabled = false;}
  };
  document.querySelector("#visit-registration").addEventListener("submit", event => {
    event.currentTarget.querySelector('[type="submit"]').disabled = true;
  });
  window.addEventListener("pagehide", () => cards.replaceChildren());
  window.addEventListener("pageshow", () => {conceal(); load();});
  document.addEventListener("visibilitychange", () => {conceal(); if (!document.hidden) load();});
  setInterval(conceal, 200);
  setInterval(() => {if (!document.hidden) load();}, 5000);
  load();
})();

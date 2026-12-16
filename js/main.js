import { $, el } from "./dom.js";
import { entityOf, extendColors, resetUi, state } from "./state.js";
import { buildFilters } from "./filters.js";
import { renderDynamic } from "./render.js";

async function init() {
  try {
    const res = await fetch("output/runs.json", { cache: "no-store" });
    if (!res.ok) throw new Error(res.status);
    state.runs = await res.json();
    if (!state.runs.length) throw new Error("empty");
    const sel = $("#run-select");
    sel.replaceChildren(
      ...state.runs.map((r) => el("option", { value: r, text: r })),
    );
    sel.addEventListener("change", () => loadRun(sel.value));
    await loadRun(state.runs[0]);
  } catch (e) {
    showFallback();
  }
}

async function loadRun(dir) {
  $("#app").style.opacity = state.data ? ".5" : "1";
  try {
    const res = await fetch(
      `output/${encodeURIComponent(dir)}/biometrics.json`,
      { cache: "no-store" },
    );
    if (!res.ok) throw new Error(res.status);
    setData(await res.json(), dir);
  } catch (e) {
    showFallback();
  }
  $("#app").style.opacity = "1";
}

function setData(data, dir) {
  state.data = data;
  state.runDir = dir;
  state.colorMap = new Map();
  resetUi();
  extendColors(data.faces.map(entityOf));
  $("#app").hidden = false;
  document.querySelector(".filters").hidden = false;
  buildFilters();
  renderDynamic();
}

function showFallback() {
  if (!state.data) {
    $("#app").hidden = true;
    document.querySelector(".filters").hidden = true;
  }
}

matchMedia("(prefers-color-scheme: dark)").addEventListener(
  "change",
  () => state.data && renderDynamic(),
);

init();
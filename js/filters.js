import { $, el } from "./dom.js";
import { entityOf, state, thr } from "./state.js";
import { fmt } from "./format.js";
import { renderDynamic } from "./render.js";

export function buildFilters() {
  const d = state.data;
  const wrap = $("#extra-filters");
  wrap.replaceChildren();
  const entities = [...new Set(d.faces.map(entityOf))];
  if (entities.length > 1) {
    const sel = el("select", {}, [
      el("option", { value: "all", text: "all people" }),
      ...entities.map((n) => el("option", { value: n, text: n })),
    ]);
    sel.value = state.ui.person;
    sel.addEventListener("change", () => {
      state.ui.person = sel.value;
      renderDynamic();
    });
    wrap.append(
      el("label", { class: "ctl" }, [el("span", { text: "Person" }), sel]),
    );
  }
  const chk = el("input", { type: "checkbox" });
  chk.checked = state.ui.matchedOnly;
  chk.addEventListener("change", () => {
    state.ui.matchedOnly = chk.checked;
    renderDynamic();
  });
  wrap.append(
    el("label", { class: "ctl" }, [chk, el("span", { text: "Matched Only" })]),
  );
  const slider = el("input", {
    type: "range",
    min: "0",
    max: "1",
    step: "0.005",
  });
  slider.value = String(thr());
  const val = el("span", { class: "thr-value", text: fmt(thr()) });
  slider.addEventListener("input", () => {
    state.ui.threshold = parseFloat(slider.value);
    val.textContent = fmt(thr());
    renderDynamic();
  });
  const reset = el("button", { text: "Reset" });
  reset.addEventListener("click", () => {
    state.ui.threshold = null;
    slider.value = String(thr());
    val.textContent = fmt(thr());
    renderDynamic();
  });
  wrap.append(
    el("label", { class: "ctl" }, [
      el("span", { text: "Threshold" }),
      slider,
      val,
    ]),
    reset,
  );
}
import { el } from "./dom.js";
import { fmt, label } from "./format.js";
import { color, dispName, entityOf, state, visibleFaces } from "./state.js";
import { faceTag } from "./faces.js";
import { barRows, legend, note, setPanel, tableTwin } from "./widgets.js";

export function renderExplorer() {
  const vis = visibleFaces();
  if (!vis.length) {
    setPanel("explorer", [], [note("No faces match the current filters.")]);
    return;
  }
  const metricKeys = Object.keys(vis[0].f.metrics);
  if (!state.ui.metric || !metricKeys.includes(state.ui.metric))
    state.ui.metric = metricKeys[0];
  const sel = el(
    "select",
    {},
    metricKeys.map((k) => el("option", { value: k, text: label(k) })),
  );
  sel.value = state.ui.metric;
  sel.addEventListener("change", () => {
    state.ui.metric = sel.value;
    renderExplorer();
  });
  const chk = el("input", { type: "checkbox" });
  chk.checked = state.ui.normalize;
  chk.addEventListener("change", () => {
    state.ui.normalize = chk.checked;
    renderExplorer();
  });
  const names = [...new Set(vis.map(({ f }) => entityOf(f)))];
  const k = state.ui.metric;
  const raw = vis.map(({ f }) => f.metrics[k]);
  const maxAbs = Math.max(...raw.map(Math.abs)) || 1;
  const view = (v) => (state.ui.normalize ? v / maxAbs : v);
  setPanel(
    "explorer",
    [
      el("label", { class: "ctl" }, [el("span", { text: "Metric" }), sel]),
      el("label", { class: "ctl" }, [chk, el("span", { text: "Relative" })]),
    ],
    [
      legend(names),
      barRows(
        vis.map(({ f, i }) => ({
          label: faceTag(f, i),
          sub: f.image,
          value: view(f.metrics[k]),
          color: color(entityOf(f)),
          tip: [
            { v: fmt(f.metrics[k]), l: label(k) },
            ...(state.ui.normalize
              ? [{ v: fmt(view(f.metrics[k])), l: "Relative To Max" }]
              : []),
            { v: f.image, l: "Image" },
          ],
        })),
        {
          lo: Math.min(...raw.map(view)),
          hi: Math.max(...raw.map(view)),
        },
      ),
      tableTwin(
        ["#", "Name", "Image", label(k)],
        vis.map(({ f, i }) => [i + 1, dispName(f), f.image, f.metrics[k]]),
      ),
    ],
  );
}
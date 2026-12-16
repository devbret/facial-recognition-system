import { el } from "./dom.js";
import { fmt, label } from "./format.js";
import {
  color,
  dispName,
  entityOf,
  state,
  statValue,
  visibleFaces,
} from "./state.js";
import { faceTag } from "./faces.js";
import { dotPlot } from "./plot.js";
import { legend, note, setPanel, tableTwin } from "./widgets.js";

export function renderScatter() {
  const vis = visibleFaces();
  if (!vis.length) {
    setPanel("scatter", [], [note("No faces match the current filters.")]);
    return;
  }
  const metricKeys = Object.keys(vis[0].f.metrics);
  const axisKeys = ["similarity", "detector_confidence", ...metricKeys];
  if (!state.ui.x || !axisKeys.includes(state.ui.x))
    state.ui.x = axisKeys.includes("roll_degrees")
      ? "roll_degrees"
      : axisKeys[0];
  if (!state.ui.y || !axisKeys.includes(state.ui.y)) state.ui.y = "similarity";
  const mkSel = (key, val) => {
    const s = el(
      "select",
      {},
      axisKeys.map((k) => el("option", { value: k, text: label(k) })),
    );
    s.value = val;
    s.addEventListener("change", () => {
      state.ui[key] = s.value;
      renderScatter();
    });
    return s;
  };
  const names = [...new Set(vis.map(({ f }) => entityOf(f)))];
  const kx = state.ui.x,
    ky = state.ui.y;
  setPanel(
    "scatter",
    [
      el("label", { class: "ctl" }, [
        el("span", { text: "X" }),
        mkSel("x", kx),
      ]),
      el("label", { class: "ctl" }, [
        el("span", { text: "Y" }),
        mkSel("y", ky),
      ]),
    ],
    [
      legend(names),
      dotPlot(
        vis.map(({ f, i }) => ({
          x: statValue(f, kx),
          y: statValue(f, ky),
          color: color(entityOf(f)),
          tip: [
            { v: fmt(statValue(f, kx)), l: label(kx) },
            { v: fmt(statValue(f, ky)), l: label(ky) },
            { v: faceTag(f, i), l: f.image },
          ],
        })),
        label(kx),
        label(ky),
      ),
      tableTwin(
        ["#", "Name", "Image", label(kx), label(ky)],
        vis.map(({ f, i }) => [
          i + 1,
          dispName(f),
          f.image,
          statValue(f, kx),
          statValue(f, ky),
        ]),
      ),
    ],
  );
}
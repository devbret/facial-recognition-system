import { el } from "./dom.js";
import { fmt, label } from "./format.js";
import { bestName, isMatched, thr, visibleFaces } from "./state.js";
import { faceTag } from "./faces.js";
import { setPanel } from "./widgets.js";

function anomaliesFor(vis) {
  const t = thr();
  const out = [];
  const add = (i, f, sev, text) => out.push({ i, f, sev, text });
  for (const { f, i } of vis) {
    if (!isMatched(f) && bestName(f))
      add(
        i,
        f,
        "crit",
        `below threshold, but closest to ${bestName(f)} (${fmt(f.similarity)})`,
      );
    if (Math.abs(f.similarity - t) <= 0.05)
      add(
        i,
        f,
        "warn",
        `borderline similarity: ${fmt(f.similarity)} vs threshold ${fmt(t)}`,
      );
    if (f.detector_confidence < 0.8)
      add(
        i,
        f,
        "warn",
        `low detector confidence (${fmt(f.detector_confidence)})`,
      );
    if (Math.abs(f.metrics.roll_degrees) > 15)
      add(
        i,
        f,
        "warn",
        `strong head tilt (${fmt(f.metrics.roll_degrees)} deg)`,
      );
    if (f.metrics.bilateral_symmetry < 0.9)
      add(
        i,
        f,
        "warn",
        `asymmetric landmark geometry (${fmt(f.metrics.bilateral_symmetry)}), possible off-angle pose`,
      );
    if (f.metrics.sharpness < 50)
      add(
        i,
        f,
        "warn",
        `blurry face crop (sharpness ${fmt(f.metrics.sharpness)})`,
      );
    if (f.metrics.brightness < 40 || f.metrics.brightness > 215)
      add(
        i,
        f,
        "warn",
        `poor exposure (brightness ${fmt(f.metrics.brightness)})`,
      );
  }
  if (vis.length >= 4) {
    const keys = Object.keys(vis[0].f.metrics);
    for (const k of keys) {
      const vals = vis.map(({ f }) => f.metrics[k]);
      const mean = vals.reduce((s, v) => s + v, 0) / vals.length;
      const sd = Math.sqrt(
        vals.reduce((s, v) => s + (v - mean) ** 2, 0) / vals.length,
      );
      if (!sd) continue;
      vis.forEach(({ f, i }, idx) => {
        const z = (vals[idx] - mean) / sd;
        if (Math.abs(z) >= 2.5)
          add(i, f, "warn", `${label(k)} is an outlier (z = ${fmt(z)})`);
      });
    }
  }
  return out;
}

export function renderAnomalies() {
  const items = anomaliesFor(visibleFaces());
  document.getElementById("p-anomalies").hidden = !items.length;
  document.getElementById("board").classList.toggle("no-anoms", !items.length);
  if (!items.length) return;
  setPanel(
    "anomalies",
    [],
    items.map((it) =>
      el("div", { class: "anom-row" }, [
        el("span", {
          class: `anom-ic ${it.sev}`,
          text: it.sev === "crit" ? "!!" : "!",
        }),
        el("span", {
          class: "anom-face",
          text: `${faceTag(it.f, it.i)} | ${it.f.image}`,
        }),
        el("span", { class: "anom-text", text: it.text }),
      ]),
    ),
  );
}
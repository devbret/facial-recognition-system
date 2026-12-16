import { el } from "./dom.js";
import { divScale } from "./color.js";
import { fmt } from "./format.js";
import { visibleFaces } from "./state.js";
import { faceTag } from "./faces.js";
import { tipHide, tipShow } from "./tooltip.js";
import { note, rampBar, setPanel, tableTwin } from "./widgets.js";

export function renderFingerprints() {
  const vis = visibleFaces();
  if (!vis.length) {
    setPanel("fingerprints", [], [note("No faces match the current filters.")]);
    return;
  }
  const scale = divScale();
  const maxAbs =
    Math.max(...vis.flatMap(({ f }) => f.embedding.map(Math.abs))) || 1;
  const nodes = [];
  for (const { f, i } of vis) {
    const row = el("div", { class: "fp-row" });
    row.append(
      el("span", {
        class: "fp-label",
        text: faceTag(f, i),
        title: f.image,
      }),
    );
    const strip = el("div", { class: "strip" });
    f.embedding.forEach((v) => {
      const c = el("span");
      c.style.background = scale(v / maxAbs);
      strip.append(c);
    });
    strip.tabIndex = 0;
    strip.addEventListener("pointermove", (e) => {
      const r = strip.getBoundingClientRect();
      const idx = Math.max(
        0,
        Math.min(
          f.embedding.length - 1,
          Math.floor(((e.clientX - r.left) / r.width) * f.embedding.length),
        ),
      );
      tipShow(
        [
          { v: fmt(f.embedding[idx]), l: `Dimension ${idx}` },
          { v: faceTag(f, i), l: f.image },
        ],
        e.clientX,
        e.clientY,
      );
    });
    strip.addEventListener("pointerleave", tipHide);
    row.append(strip);
    nodes.push(row);
  }
  nodes.push(
    el("div", { class: "ramp-row" }, [
      el("span", { text: `-${fmt(maxAbs)}` }),
      rampBar(scale(-1), scale(0), scale(1)),
      el("span", { text: `+${fmt(maxAbs)}` }),
    ]),
  );
  const dims = vis[0].f.embedding.length;
  const rows = [];
  for (let k = 0; k < dims; k++)
    rows.push([k, ...vis.map(({ f }) => f.embedding[k])]);
  nodes.push(tableTwin(["Dim", ...vis.map(({ f, i }) => faceTag(f, i))], rows));
  setPanel("fingerprints", [], nodes);
}
import { el } from "./dom.js";
import { divScale, inkFor } from "./color.js";
import { fmt } from "./format.js";
import { dispName, visibleFaces } from "./state.js";
import { faceTag } from "./faces.js";
import { attachTip } from "./tooltip.js";
import { note, rampBar, setPanel, tableTwin } from "./widgets.js";

export function renderMatrix() {
  const vis = visibleFaces();
  if (vis.length < 2) {
    setPanel("matrix", [], [note("Needs at least two visible faces.")]);
    return;
  }
  const n = vis.length,
    scale = divScale();
  const grid = el("div", { class: "matrix" });
  grid.style.gridTemplateColumns = `auto repeat(${n},minmax(24px,56px))`;
  grid.append(el("div"));
  const hdr = ({ f, i }) =>
    el("div", {
      class: "mx-h",
      text: `F${i + 1}`,
      title: `${faceTag(f, i)} | ${f.image}`,
    });
  for (const v of vis) grid.append(hdr(v));
  for (const a of vis) {
    grid.append(hdr(a));
    for (const b of vis) {
      const sim = a.f.embedding.reduce(
        (s, v, k) => s + v * b.f.embedding[k],
        0,
      );
      const bg = scale(Math.max(-1, Math.min(1, sim)));
      const cell = el("div", { class: "mx-cell" });
      cell.style.background = bg;
      if (n <= 10) {
        cell.textContent = sim.toFixed(2);
        cell.style.color = inkFor(bg);
      }
      attachTip(cell, () => [
        { v: fmt(sim), l: "Cosine Similarity" },
        { v: faceTag(a.f, a.i), l: a.f.image },
        { v: faceTag(b.f, b.i), l: b.f.image },
      ]);
      grid.append(cell);
    }
  }
  const rows = [];
  for (let i = 0; i < n; i++)
    for (let j = i; j < n; j++)
      rows.push([
        `F${vis[i].i + 1} ${dispName(vis[i].f)}`,
        `F${vis[j].i + 1} ${dispName(vis[j].f)}`,
        vis[i].f.embedding.reduce(
          (s, v, k) => s + v * vis[j].f.embedding[k],
          0,
        ),
      ]);
  setPanel(
    "matrix",
    [],
    [
      grid,
      el("div", { class: "ramp-row" }, [
        el("span", { text: "-1" }),
        rampBar(scale(-1), scale(0), scale(1)),
        el("span", { text: "+1" }),
      ]),
      tableTwin(["Face A", "Face B", "Cosine Similarity"], rows),
    ],
  );
}
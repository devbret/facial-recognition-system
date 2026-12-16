import { cssVar, el, svgEl } from "./dom.js";
import { fmt } from "./format.js";
import { inkFor } from "./color.js";
import { dispName, entityOf, isMatched, state, thr, visibleFaces } from "./state.js";
import { attachTip } from "./tooltip.js";
import { note, setPanel } from "./widgets.js";

export function faceTag(f, i) {
  return `${i + 1}. ${dispName(f)}`;
}

function faceMedia(f) {
  const media = el("div", { class: "face-media" });
  const img = el("img", { alt: `input ${f.image}`, loading: "lazy" });
  img.addEventListener("error", () => {
    if (!img.dataset.alt && state.runDir) {
      img.dataset.alt = "1";
      img.src = `output/${encodeURIComponent(state.runDir)}/annotated/${encodeURIComponent(f.image)}`;
    } else media.remove();
  });
  img.src = `input/${encodeURIComponent(f.image)}`;
  media.append(img);
  const { width: W, height: H } = f.image_size;
  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    preserveAspectRatio: "xMidYMid meet",
  });
  const varName = isMatched(f)
    ? state.colorMap.get(entityOf(f)) || "--muted"
    : "--muted";
  const hex = cssVar(varName);
  svg.append(
    svgEl("rect", {
      x: f.box.x,
      y: f.box.y,
      width: f.box.width,
      height: f.box.height,
      fill: "none",
      stroke: hex,
      "stroke-width": 2,
      "vector-effect": "non-scaling-stroke",
    }),
  );
  const r = Math.max(W, H) * 0.008;
  for (const [px, py] of Object.values(f.landmarks))
    svg.append(
      svgEl("circle", {
        cx: px,
        cy: py,
        r,
        fill: hex,
        stroke: "var(--surface)",
        "stroke-width": 2,
        "vector-effect": "non-scaling-stroke",
      }),
    );
  const name = dispName(f);
  const fs = Math.max(W, H) * 0.032;
  const tw = name.length * fs * 0.6 + fs * 0.8;
  let bx = f.box.x + f.box.width / 2;
  bx = Math.max(tw / 2, Math.min(W - tw / 2, bx));
  let by = f.box.y + f.box.height + fs * 1.35;
  if (by > H - fs * 0.3) by = Math.max(fs * 1.1, f.box.y - fs * 0.55);
  svg.append(
    svgEl("rect", {
      x: bx - tw / 2,
      y: by - fs * 1.05,
      width: tw,
      height: fs * 1.45,
      rx: fs * 0.3,
      fill: hex,
    }),
  );
  svg.append(
    svgEl("text", {
      x: bx,
      y: by,
      "text-anchor": "middle",
      fill: inkFor(hex),
      "font-size": fs,
      "font-weight": "600",
      text: name,
    }),
  );
  media.append(svg);
  return media;
}

function meter(sim) {
  const t = thr();
  const track = el("div", { class: "meter-track" });
  const fill = el("div", { class: "meter-fill" });
  fill.style.width = Math.max(0, Math.min(1, sim)) * 100 + "%";
  const tick = el("div", { class: "meter-tick" });
  tick.style.left = Math.max(0, Math.min(1, t)) * 100 + "%";
  track.append(fill, tick);
  attachTip(track, () => [
    { v: fmt(sim), l: "Similarity" },
    { v: fmt(t), l: "Threshold" },
  ]);
  return el("div", { class: "meter-row" }, [
    el("span", { class: "meter-label", text: "Similarity" }),
    track,
    el("span", { class: "meter-value", text: fmt(sim) }),
  ]);
}

export function renderFaces() {
  const vis = visibleFaces();
  if (!vis.length) {
    setPanel("faces", [], [note("No faces match the current filters.")]);
    return;
  }
  state.ui.faceIdx = Math.max(
    0,
    Math.min(vis.length - 1, state.ui.faceIdx || 0),
  );
  const idx = state.ui.faceIdx;
  const prev = el("button", {
    class: "nav-btn",
    text: "<",
    "aria-label": "previous face",
  });
  const next = el("button", {
    class: "nav-btn",
    text: ">",
    "aria-label": "next face",
  });
  prev.disabled = idx === 0;
  next.disabled = idx === vis.length - 1;
  prev.addEventListener("click", () => {
    state.ui.faceIdx--;
    renderFaces();
  });
  next.addEventListener("click", () => {
    state.ui.faceIdx++;
    renderFaces();
  });
  const counter = el("span", {
    class: "ctl",
    text: `${idx + 1} / ${vis.length}`,
  });
  const { f, i } = vis[idx];
  const card = el("div", { class: "face-card" });
  card.append(faceMedia(f));
  const body = el("div", { class: "face-body" });
  body.append(
    el("div", { class: "face-head" }, [
      el("span", { class: "face-name", text: faceTag(f, i) }),
      isMatched(f)
        ? el("span", { class: "badge good", text: "+ Matched" })
        : el("span", { class: "badge", text: "? Unknown" }),
    ]),
  );
  body.append(
    el("div", {
      class: "face-sub",
      text: `${f.image} | face ${f.face} | ${f.image_size.width}x${f.image_size.height}px`,
    }),
  );
  body.append(meter(f.similarity));
  const mini = el("div", { class: "mini" });
  const rows = [
    ["Roll", fmt(f.metrics.roll_degrees) + " deg"],
    ["Symmetry", fmt(f.metrics.bilateral_symmetry)],
    ["Sharpness", fmt(f.metrics.sharpness)],
    ["Face Area", (f.metrics.face_area_ratio * 100).toFixed(1) + "%"],
  ];
  for (const [k, v] of rows)
    mini.append(
      el("span", { class: "k", text: k }),
      el("span", { class: "v", text: v }),
    );
  body.append(mini);
  card.append(body);
  setPanel("faces", [prev, counter, next], [card]);
}
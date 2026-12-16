import { el, svgEl } from "./dom.js";
import { fmt, label, runShort } from "./format.js";
import { color, extendColors, statValue, state } from "./state.js";
import { niceTicks } from "./plot.js";
import { tipHide, tipShow } from "./tooltip.js";
import { legend, note, setPanel, tableTwin } from "./widgets.js";

let trendToken = 0;

async function ensureAllRuns() {
  if (state.allRuns) return state.allRuns;
  const entries = await Promise.all(
    state.runs.map(async (r) => {
      try {
        const res = await fetch(
          `output/${encodeURIComponent(r)}/biometrics.json`,
          { cache: "no-store" },
        );
        return [r, res.ok ? await res.json() : null];
      } catch (e) {
        return [r, null];
      }
    }),
  );
  state.allRuns = entries.filter((e) => e[1]);
  return state.allRuns;
}

export function renderTrends() {
  const tok = ++trendToken;
  const single = state.runs.length < 2;
  document.getElementById("p-trends").hidden = single;
  document.getElementById("board").classList.toggle("no-trends", single);
  if (single) return;
  setPanel("trends", [], [note("Loading runs...")]);
  ensureAllRuns().then(() => {
    if (tok === trendToken) fillTrends();
  });
}

function fillTrends() {
  const runs = [...state.allRuns].reverse();
  const d = state.data;
  const metricKeys = d.faces.length ? Object.keys(d.faces[0].metrics) : [];
  const statKeys = ["similarity", "detector_confidence", ...metricKeys];
  if (!statKeys.includes(state.ui.trendStat)) state.ui.trendStat = "similarity";
  const sel = el(
    "select",
    {},
    statKeys.map((k) => el("option", { value: k, text: label(k) })),
  );
  sel.value = state.ui.trendStat;
  sel.addEventListener("change", () => {
    state.ui.trendStat = sel.value;
    renderTrends();
  });
  const controls = [
    el("label", { class: "ctl" }, [el("span", { text: "Mean Of" }), sel]),
  ];
  const key = state.ui.trendStat;
  const ent = (f) =>
    f.best_match !== undefined ? f.best_match || "Unknown" : f.name;
  const persons = [...new Set(runs.flatMap(([, data]) => data.faces.map(ent)))];
  const shown =
    state.ui.person === "all"
      ? persons
      : persons.filter((p) => p === state.ui.person);
  extendColors(shown);
  const series = shown.map((p) => ({
    name: p,
    pts: runs
      .map(([dir, data], xi) => {
        const vals = data.faces
          .filter((f) => ent(f) === p)
          .map((f) => statValue(f, key));
        return vals.length
          ? { xi, y: vals.reduce((s, v) => s + v, 0) / vals.length }
          : null;
      })
      .filter(Boolean),
  }));
  const allY = series.flatMap((s) => s.pts.map((p) => p.y));
  if (!allY.length) {
    setPanel("trends", controls, [note("No data for the current filters.")]);
    return;
  }
  const padF = (a, b) => {
    const p = (b - a) * 0.12 || Math.abs(b) * 0.1 || 1;
    return [a - p, b + p];
  };
  const [ylo, yhi] = padF(Math.min(...allY), Math.max(...allY));
  const W = 1180,
    H = 340,
    m = { l: 64, r: 20, t: 14, b: 46 };
  const n = runs.length;
  const X = (xi) => m.l + (n === 1 ? 0.5 : xi / (n - 1)) * (W - m.l - m.r);
  const Y = (v) => H - m.b - ((v - ylo) / (yhi - ylo)) * (H - m.t - m.b);
  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    class: "plot",
    role: "img",
    "aria-label": `${label(key)} across runs`,
  });
  for (const t of niceTicks(ylo, yhi, 5)) {
    svg.append(
      svgEl("line", {
        x1: m.l,
        x2: W - m.r,
        y1: Y(t),
        y2: Y(t),
        stroke: "var(--grid)",
        "stroke-width": 1,
      }),
    );
    svg.append(
      svgEl("text", {
        x: m.l - 8,
        y: Y(t) + 3.5,
        "text-anchor": "end",
        class: "axis-text",
        text: fmt(t),
      }),
    );
  }
  svg.append(
    svgEl("line", {
      x1: m.l,
      x2: W - m.r,
      y1: H - m.b,
      y2: H - m.b,
      stroke: "var(--baseline)",
      "stroke-width": 1,
    }),
  );
  const every = Math.ceil(n / 8);
  runs.forEach(([dir], xi) => {
    if (xi % every) return;
    svg.append(
      svgEl("text", {
        x: X(xi),
        y: H - m.b + 18,
        "text-anchor": "middle",
        class: "axis-text",
        text: runShort(dir),
      }),
    );
  });
  const hair = svgEl("line", {
    y1: m.t,
    y2: H - m.b,
    stroke: "var(--baseline)",
    "stroke-width": 1,
    visibility: "hidden",
  });
  svg.append(hair);
  for (const s of series) {
    const pathD = s.pts
      .map((p, idx) => `${idx ? "L" : "M"}${X(p.xi)},${Y(p.y)}`)
      .join("");
    if (s.pts.length > 1)
      svg.append(
        svgEl("path", {
          d: pathD,
          fill: "none",
          stroke: color(s.name),
          "stroke-width": 2,
          "stroke-linejoin": "round",
          "stroke-linecap": "round",
        }),
      );
    for (const p of s.pts)
      svg.append(
        svgEl("circle", {
          cx: X(p.xi),
          cy: Y(p.y),
          r: 4,
          fill: color(s.name),
          stroke: "var(--surface)",
          "stroke-width": 2,
        }),
      );
  }
  const overlay = svgEl("rect", {
    x: m.l,
    y: m.t,
    width: W - m.l - m.r,
    height: H - m.t - m.b,
    fill: "transparent",
  });
  overlay.addEventListener("pointermove", (e) => {
    const r = overlay.getBoundingClientRect();
    const frac = (e.clientX - r.left) / r.width;
    const xi = Math.max(0, Math.min(n - 1, Math.round(frac * (n - 1))));
    hair.setAttribute("x1", X(xi));
    hair.setAttribute("x2", X(xi));
    hair.setAttribute("visibility", "visible");
    const rows = [{ v: runShort(runs[xi][0]), l: "Run" }];
    for (const s of series) {
      const p = s.pts.find((q) => q.xi === xi);
      if (p) rows.push({ v: fmt(p.y), l: s.name });
    }
    tipShow(rows, e.clientX, e.clientY);
  });
  overlay.addEventListener("pointerleave", () => {
    hair.setAttribute("visibility", "hidden");
    tipHide();
  });
  svg.append(overlay);
  setPanel("trends", controls, [
    legend(series.map((s) => s.name)),
    svg,
    tableTwin(
      ["Run", ...series.map((s) => s.name)],
      runs.map(([dir], xi) => [
        runShort(dir),
        ...series.map((s) => s.pts.find((q) => q.xi === xi)?.y ?? "-"),
      ]),
    ),
  ]);
}
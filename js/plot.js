import { svgEl } from "./dom.js";
import { fmt } from "./format.js";
import { attachTip } from "./tooltip.js";

export function niceTicks(lo, hi, n) {
  if (lo === hi) {
    lo -= 1;
    hi += 1;
  }
  const step0 = (hi - lo) / Math.max(1, n);
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const norm = step0 / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-6; v += step)
    out.push(+v.toFixed(10));
  return out;
}

export function pca2(vectors) {
  const n = vectors.length,
    d = vectors[0].length;
  const mean = new Array(d).fill(0);
  vectors.forEach((v) => v.forEach((x, j) => (mean[j] += x / n)));
  const X = vectors.map((v) => v.map((x, j) => x - mean[j]));
  const mul = (w) => {
    const t = X.map((row) => row.reduce((s, x, j) => s + x * w[j], 0));
    const out = new Array(d).fill(0);
    X.forEach((row, i) => row.forEach((x, j) => (out[j] += x * t[i])));
    return out;
  };
  const norm = (v) => Math.sqrt(v.reduce((s, x) => s + x * x, 0));
  const comps = [],
    evs = [];
  for (let c = 0; c < 2; c++) {
    let w = new Array(d).fill(0).map(() => Math.random() - 0.5);
    for (let it = 0; it < 80; it++) {
      let v = mul(w);
      for (const p of comps) {
        const dp = v.reduce((s, x, j) => s + x * p[j], 0);
        v = v.map((x, j) => x - dp * p[j]);
      }
      const nv = norm(v) || 1;
      w = v.map((x) => x / nv);
    }
    const Cw = mul(w);
    evs.push(
      Math.max(
        0,
        w.reduce((s, x, j) => s + x * Cw[j], 0),
      ),
    );
    comps.push(w);
  }
  const total =
    X.reduce((s, row) => s + row.reduce((q, x) => q + x * x, 0), 0) || 1;
  return {
    scores: X.map((row) =>
      comps.map((p) => row.reduce((s, x, j) => s + x * p[j], 0)),
    ),
    varFrac: evs.map((e) => e / total),
  };
}

export function dotPlot(points, xLabel, yLabel) {
  const xs = points.map((p) => p.x),
    ys = points.map((p) => p.y);
  const pad = (a, b) => {
    const p = (b - a) * 0.1 || Math.abs(b) * 0.1 || 1;
    return [a - p, b + p];
  };
  const [xlo, xhi] = pad(Math.min(...xs), Math.max(...xs));
  const [ylo, yhi] = pad(Math.min(...ys), Math.max(...ys));
  const W = 720,
    H = 400,
    m = { l: 64, r: 16, t: 14, b: 52 };
  const X = (v) => m.l + ((v - xlo) / (xhi - xlo)) * (W - m.l - m.r);
  const Y = (v) => H - m.b - ((v - ylo) / (yhi - ylo)) * (H - m.t - m.b);
  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    class: "plot",
    role: "img",
    "aria-label": `${xLabel} vs ${yLabel}`,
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
  for (const t of niceTicks(xlo, xhi, 6)) {
    svg.append(
      svgEl("line", {
        x1: X(t),
        x2: X(t),
        y1: m.t,
        y2: H - m.b,
        stroke: "var(--grid)",
        "stroke-width": 1,
      }),
    );
    svg.append(
      svgEl("text", {
        x: X(t),
        y: H - m.b + 18,
        "text-anchor": "middle",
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
  svg.append(
    svgEl("line", {
      x1: m.l,
      x2: m.l,
      y1: m.t,
      y2: H - m.b,
      stroke: "var(--baseline)",
      "stroke-width": 1,
    }),
  );
  svg.append(
    svgEl("text", {
      x: m.l + (W - m.l - m.r) / 2,
      y: H - 10,
      "text-anchor": "middle",
      class: "axis-title",
      text: xLabel,
    }),
  );
  const yc = m.t + (H - m.t - m.b) / 2;
  svg.append(
    svgEl("text", {
      x: 14,
      y: yc,
      "text-anchor": "middle",
      class: "axis-title",
      transform: `rotate(-90 14 ${yc})`,
      text: yLabel,
    }),
  );
  for (const p of points) {
    svg.append(
      svgEl("circle", {
        cx: X(p.x),
        cy: Y(p.y),
        r: 5,
        fill: p.color,
        stroke: "var(--surface)",
        "stroke-width": 2,
      }),
    );
    const hit = svgEl("circle", {
      cx: X(p.x),
      cy: Y(p.y),
      r: 16,
      fill: "transparent",
    });
    attachTip(hit, () => p.tip);
    svg.append(hit);
  }
  return svg;
}
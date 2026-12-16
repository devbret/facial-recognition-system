import { el } from "./dom.js";
import { fmt } from "./format.js";
import { color } from "./state.js";
import { attachTip } from "./tooltip.js";

export function note(text) {
  return el("p", { class: "empty-note", text });
}

export function setPanel(id, controls, nodes) {
  const p = document.getElementById("p-" + id);
  p.querySelector(".panel-controls").replaceChildren(
    ...(controls || []).filter(Boolean),
  );
  const body = p.querySelector(".panel-body");
  body.replaceChildren(...[].concat(nodes).filter(Boolean));
  return body;
}

export function statTile(lbl, value) {
  return el("div", { class: "tile" }, [
    el("span", { class: "tile-label", text: lbl }),
    el("span", { class: "tile-value", text: String(value) }),
  ]);
}

export function legend(names) {
  if (names.length < 2) return null;
  return el(
    "div",
    { class: "legend" },
    names.map((n) => {
      const sw = el("span", { class: "swatch" });
      sw.style.background = color(n);
      return el("span", { class: "legend-chip" }, [
        sw,
        el("span", { text: n }),
      ]);
    }),
  );
}

export function tableTwin(headers, rows) {
  const t = el("table", {}, [
    el(
      "thead",
      {},
      el(
        "tr",
        {},
        headers.map((h) => el("th", { text: h })),
      ),
    ),
    el(
      "tbody",
      {},
      rows.map((r) =>
        el(
          "tr",
          {},
          r.map((c) =>
            el("td", {
              text: typeof c === "number" ? fmt(c) : String(c),
            }),
          ),
        ),
      ),
    ),
  ]);
  return el("details", { class: "table-view", open: "" }, [
    el("summary", { text: "Table" }),
    el("div", { class: "scroll-y" }, t),
  ]);
}

export function rampBar(...stops) {
  const bar = el("div", { class: "ramp" });
  bar.style.background = `linear-gradient(to right, ${stops.join(", ")})`;
  return bar;
}

export function barRows(items, domain) {
  const lo = Math.min(0, domain.lo),
    hi = Math.max(0, domain.hi);
  const span = hi - lo || 1;
  const zero = (-lo / span) * 100;
  const wrap = el("div", { class: "bars" });
  for (const it of items) {
    const row = el("div", { class: "bar-row" });
    row.append(
      el("span", {
        class: "bar-label",
        text: it.label,
        title: it.sub || "",
      }),
    );
    const track = el("div", { class: "bar-track" });
    const fill = el("div", { class: "bar-fill" });
    const frac = (Math.abs(it.value) / span) * 100;
    if (it.value >= 0) {
      fill.style.left = zero + "%";
      fill.style.width = frac + "%";
      fill.style.borderRadius = "0 4px 4px 0";
    } else {
      fill.style.left = zero - frac + "%";
      fill.style.width = frac + "%";
      fill.style.borderRadius = "4px 0 0 4px";
    }
    fill.style.background = it.color;
    track.append(fill);
    if (lo < 0) {
      const z = el("div", { class: "bar-zero" });
      z.style.left = zero + "%";
      track.append(z);
    }
    if (it.tick != null) {
      const tk = el("div", { class: "bar-thresh" });
      tk.style.left = ((it.tick - lo) / span) * 100 + "%";
      track.append(tk);
    }
    row.append(track, el("span", { class: "bar-value", text: fmt(it.value) }));
    attachTip(row, () => it.tip);
    wrap.append(row);
  }
  return wrap;
}
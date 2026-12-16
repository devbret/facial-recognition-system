import { el } from "./dom.js";
import { fmt, label } from "./format.js";
import { bestName, dispName, isMatched, state, visibleFaces } from "./state.js";
import { note, setPanel } from "./widgets.js";

export function renderTable() {
  const vis = visibleFaces();
  if (!vis.length) {
    setPanel("table", [], [note("No faces match the current filters.")]);
    return;
  }
  const metricKeys = Object.keys(vis[0].f.metrics);
  const cols = [
    { key: "#", get: ({ i }) => i + 1 },
    { key: "Image", get: ({ f }) => f.image },
    { key: "Face", get: ({ f }) => f.face },
    { key: "Name", get: ({ f }) => dispName(f) },
    { key: "Best Match", get: ({ f }) => bestName(f) || "-" },
    { key: "Matched", get: ({ f }) => (isMatched(f) ? "yes" : "no") },
    { key: "Similarity", get: ({ f }) => f.similarity },
    { key: "Detector Confidence", get: ({ f }) => f.detector_confidence },
    ...metricKeys.map((k) => ({
      key: label(k),
      get: ({ f }) => f.metrics[k],
    })),
  ];
  const sort = state.ui.sort;
  const rows = [...vis];
  if (sort) {
    const col = cols.find((c) => c.key === sort.key);
    if (col)
      rows.sort((a, b) => {
        const va = col.get(a),
          vb = col.get(b);
        const cmp =
          typeof va === "number" && typeof vb === "number"
            ? va - vb
            : String(va).localeCompare(String(vb));
        return cmp * sort.dir;
      });
  }
  const t = el("table", {}, [
    el(
      "thead",
      {},
      el(
        "tr",
        {},
        cols.map((c) => {
          const th = el("th", {
            class: "sortable",
            text:
              c.key +
              (sort && sort.key === c.key ? (sort.dir > 0 ? " ^" : " v") : ""),
          });
          th.addEventListener("click", () => {
            state.ui.sort =
              sort && sort.key === c.key
                ? { key: c.key, dir: -sort.dir }
                : { key: c.key, dir: 1 };
            renderTable();
          });
          return th;
        }),
      ),
    ),
    el(
      "tbody",
      {},
      rows.map((r) =>
        el(
          "tr",
          {},
          cols.map((c) =>
            el("td", {
              text:
                typeof c.get(r) === "number" ? fmt(c.get(r)) : String(c.get(r)),
            }),
          ),
        ),
      ),
    ),
  ]);
  setPanel("table", [], [t]);
}
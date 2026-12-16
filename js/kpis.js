import { $ } from "./dom.js";
import { statTile } from "./widgets.js";
import { isMatched, state, visibleFaces } from "./state.js";
import { fmt } from "./format.js";

export function renderKpis() {
  const d = state.data;
  const vis = visibleFaces();
  const matched = vis.filter(({ f }) => isMatched(f)).length;
  const avg = (fn) =>
    vis.length ? fmt(vis.reduce((s, { f }) => s + fn(f), 0) / vis.length) : "-";
  $("#kpis").replaceChildren(
    statTile("Images", d.images_analyzed),
    statTile("Faces", vis.length),
    statTile("Matched", matched),
    statTile("Unknown", vis.length - matched),
    statTile(
      "Avg Similarity",
      avg((f) => f.similarity),
    ),
    statTile(
      "Avg Confidence",
      avg((f) => f.detector_confidence),
    ),
  );
}
import { fmt } from "./format.js";
import { color, dispName, entityOf, isMatched, thr, visibleFaces } from "./state.js";
import { faceTag } from "./faces.js";
import { barRows, legend, note, setPanel, tableTwin } from "./widgets.js";

export function renderSimilarity() {
  const vis = visibleFaces();
  if (!vis.length) {
    setPanel("similarity", [], [note("No faces match the current filters.")]);
    return;
  }
  const names = [...new Set(vis.map(({ f }) => entityOf(f)))];
  setPanel(
    "similarity",
    [],
    [
      legend(names),
      barRows(
        vis.map(({ f, i }) => ({
          label: faceTag(f, i),
          sub: f.image,
          value: f.similarity,
          color: color(entityOf(f)),
          tick: thr(),
          tip: [
            { v: fmt(f.similarity), l: "Similarity" },
            { v: fmt(f.detector_confidence), l: "Detector Confidence" },
            { v: isMatched(f) ? "Matched" : "Unknown", l: f.image },
          ],
        })),
        { lo: 0, hi: 1 },
      ),
      tableTwin(
        ["#", "Name", "Image", "Similarity", "Detector Confidence", "Matched"],
        vis.map(({ f, i }) => [
          i + 1,
          dispName(f),
          f.image,
          f.similarity,
          f.detector_confidence,
          isMatched(f) ? "yes" : "no",
        ]),
      ),
    ],
  );
}
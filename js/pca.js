import { fmt } from "./format.js";
import { color, dispName, entityOf, visibleFaces } from "./state.js";
import { faceTag } from "./faces.js";
import { dotPlot, pca2 } from "./plot.js";
import { legend, note, setPanel, tableTwin } from "./widgets.js";

export function renderEmbeddingMap() {
  const vis = visibleFaces();
  if (vis.length < 2) {
    setPanel("pca", [], [note("Needs at least two visible faces.")]);
    return;
  }
  const names = [...new Set(vis.map(({ f }) => entityOf(f)))];
  const { scores, varFrac } = pca2(vis.map(({ f }) => f.embedding));
  setPanel(
    "pca",
    [],
    [
      legend(names),
      dotPlot(
        vis.map(({ f, i }, idx) => ({
          x: scores[idx][0],
          y: scores[idx][1],
          color: color(entityOf(f)),
          tip: [
            { v: faceTag(f, i), l: f.image },
            { v: fmt(f.similarity), l: "Similarity" },
            {
              v: `${fmt(scores[idx][0])}, ${fmt(scores[idx][1])}`,
              l: "PC1, PC2",
            },
          ],
        })),
        `PC1 (${(varFrac[0] * 100).toFixed(0)}% of variance)`,
        `PC2 (${(varFrac[1] * 100).toFixed(0)}% of variance)`,
      ),
      tableTwin(
        ["#", "Name", "Image", "PC1", "PC2"],
        vis.map(({ f, i }, idx) => [
          i + 1,
          dispName(f),
          f.image,
          scores[idx][0],
          scores[idx][1],
        ]),
      ),
    ],
  );
}
import { renderKpis } from "./kpis.js";
import { renderFaces } from "./faces.js";
import { renderAnomalies } from "./anomalies.js";
import { renderSimilarity } from "./similarity.js";
import { renderExplorer } from "./explorer.js";
import { renderScatter } from "./scatter.js";
import { renderEmbeddingMap } from "./pca.js";
import { renderMatrix } from "./matrix.js";
import { renderFingerprints } from "./fingerprints.js";
import { renderTrends } from "./trends.js";
import { renderTable } from "./table.js";

export function renderDynamic() {
  renderKpis();
  renderFaces();
  renderAnomalies();
  renderSimilarity();
  renderExplorer();
  renderScatter();
  renderEmbeddingMap();
  renderMatrix();
  renderFingerprints();
  renderTrends();
  renderTable();
}
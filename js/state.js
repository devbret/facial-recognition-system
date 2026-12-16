export const SLOTS = ["--s1", "--s2", "--s3", "--s4", "--s5", "--s6", "--s7", "--s8"];

export const state = {
  runs: [],
  runDir: null,
  data: null,
  allRuns: null,
  colorMap: new Map(),
  ui: {},
};

export function resetUi() {
  state.ui = {
    threshold: null,
    person: "all",
    matchedOnly: false,
    faceIdx: 0,
    metric: null,
    normalize: false,
    x: null,
    y: null,
    trendStat: "similarity",
    sort: null,
  };
}

export function thr() {
  return state.ui.threshold ?? state.data.threshold;
}

export function bestName(f) {
  if (f.best_match !== undefined) return f.best_match;
  return f.name !== "Unknown" ? f.name : null;
}

export function dispName(f) {
  const b = bestName(f);
  return b && f.similarity >= thr() ? b : "Unknown";
}

export function isMatched(f) {
  return dispName(f) !== "Unknown";
}

export function entityOf(f) {
  return bestName(f) || "Unknown";
}

export function color(name) {
  return state.colorMap.has(name)
    ? `var(${state.colorMap.get(name)})`
    : "var(--muted)";
}

export function extendColors(names) {
  for (const n of names) {
    if (n === "Unknown" || state.colorMap.has(n)) continue;
    if (state.colorMap.size < 8)
      state.colorMap.set(n, SLOTS[state.colorMap.size]);
  }
}

export function statValue(f, key) {
  if (key === "similarity") return f.similarity;
  if (key === "detector_confidence") return f.detector_confidence;
  return f.metrics[key];
}

export function visibleFaces() {
  return state.data.faces
    .map((f, i) => ({ f, i }))
    .filter(({ f }) => {
      if (state.ui.person !== "all" && entityOf(f) !== state.ui.person)
        return false;
      if (state.ui.matchedOnly && !isMatched(f)) return false;
      return true;
    });
}
import { $, el } from "./dom.js";

const tip = $("#tooltip");

export function tipShow(rows, x, y) {
  tip.replaceChildren(
    ...rows.map((r) =>
      el("div", { class: "tip-row" }, [
        el("span", { class: "tip-v", text: String(r.v) }),
        el("span", { class: "tip-l", text: r.l }),
      ]),
    ),
  );
  tip.hidden = false;
  const pad = 12,
    w = tip.offsetWidth,
    h = tip.offsetHeight;
  let L = x + pad,
    T = y + pad;
  if (L + w > innerWidth - 8) L = x - w - pad;
  if (T + h > innerHeight - 8) T = y - h - pad;
  tip.style.left = Math.max(4, L) + "px";
  tip.style.top = Math.max(4, T) + "px";
}

export function tipHide() {
  tip.hidden = true;
}

export function attachTip(node, rowsFn) {
  node.addEventListener("pointermove", (e) =>
    tipShow(rowsFn(), e.clientX, e.clientY),
  );
  node.addEventListener("pointerleave", tipHide);
  node.tabIndex = 0;
  node.addEventListener("focus", () => {
    const r = node.getBoundingClientRect();
    tipShow(rowsFn(), r.left + r.width / 2, r.top + r.height / 2);
  });
  node.addEventListener("blur", tipHide);
}
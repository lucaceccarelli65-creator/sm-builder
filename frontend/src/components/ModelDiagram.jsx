import { useMemo } from "react";

/* ── Constants ─────────────────────────────────────────── */
const TW       = 210;
const HEADER_H = 34;
const COL_H    = 22;

const COLOR = {
  fact:      { fill: "#1e3a5f", text: "#fff", border: "#0d2137", sep: "#2a5080" },
  dimension: { fill: "#2e7d32", text: "#fff", border: "#1b5e20", sep: "#3a9940" },
  bridge:    { fill: "#e65100", text: "#fff", border: "#bf360c", sep: "#ff6d00" },
};
const DEF_COLOR = COLOR.dimension;

function tableH(t) {
  return HEADER_H + Math.max(1, (t.columns || []).length) * COL_H + 10;
}

/* ── Deduplicate relationships ──────────────────────────── */
function dedupeRels(rels) {
  const seen = new Set();
  return rels.filter((r) => {
    const key = `${r.from_table}|${r.from_column}|${r.to_table}|${r.to_column}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

/* ── Star layout ────────────────────────────────────────── */
function computeLayout(tables, rels) {
  if (tables.length === 0) return [];

  const facts  = tables.filter((t) => t.type === "fact");
  const dims   = tables.filter((t) => t.type === "dimension");
  const bridges = tables.filter((t) => t.type === "bridge");
  const others = [...dims, ...bridges];

  // Canvas center
  const CX = 600, CY = 500;
  const placed = {};

  // Stack fact tables vertically at center
  const factSpacing = 220;
  facts.forEach((t, i) => {
    const offsetY = (i - (facts.length - 1) / 2) * factSpacing;
    placed[t.name] = { x: CX - TW / 2, y: CY + offsetY - tableH(t) / 2 };
  });

  // Place others radially — large enough radius to avoid overlaps
  const n = others.length;
  const R = Math.max(380, n * 55 + 100);

  others.forEach((t, i) => {
    // spread evenly, start from top (−π/2), skip the ±30° behind fact (left side)
    const ratio = n === 1 ? 0.5 : i / n;
    const angle = ratio * 2 * Math.PI - Math.PI / 2;
    placed[t.name] = {
      x: CX + R * Math.cos(angle) - TW / 2,
      y: CY + R * Math.sin(angle) - tableH(t) / 2,
    };
  });

  // ── Collision resolution (push apart iteratively) ────────
  const allNames = tables.map((t) => t.name);
  const PAD = 20; // minimum gap between boxes
  for (let iter = 0; iter < 40; iter++) {
    let moved = false;
    for (let a = 0; a < allNames.length; a++) {
      for (let b = a + 1; b < allNames.length; b++) {
        const na = allNames[a], nb = allNames[b];
        const pa = placed[na], pb = placed[nb];
        const ta = tables.find((t) => t.name === na);
        const tb = tables.find((t) => t.name === nb);
        if (!pa || !pb || !ta || !tb) continue;

        const haW = TW / 2 + PAD / 2, haH = tableH(ta) / 2 + PAD / 2;
        const hbW = TW / 2 + PAD / 2, hbH = tableH(tb) / 2 + PAD / 2;

        const acx = pa.x + TW / 2, acy = pa.y + tableH(ta) / 2;
        const bcx = pb.x + TW / 2, bcy = pb.y + tableH(tb) / 2;

        const overlapX = (haW + hbW) - Math.abs(acx - bcx);
        const overlapY = (haH + hbH) - Math.abs(acy - bcy);

        if (overlapX > 0 && overlapY > 0) {
          // push along the smaller overlap axis
          const pushX = overlapX / 2 + 1;
          const pushY = overlapY / 2 + 1;
          if (overlapX < overlapY) {
            const sx = acx < bcx ? -1 : 1;
            pa.x += sx * pushX; pb.x -= sx * pushX;
          } else {
            const sy = acy < bcy ? -1 : 1;
            pa.y += sy * pushY; pb.y -= sy * pushY;
          }
          moved = true;
        }
      }
    }
    if (!moved) break;
  }

  // normalize to positive coords with margin
  const minX = Math.min(...Object.values(placed).map((p) => p.x)) - 50;
  const minY = Math.min(...Object.values(placed).map((p) => p.y)) - 50;
  if (minX < 0 || minY < 0) {
    Object.values(placed).forEach((p) => {
      p.x -= Math.min(minX, 0);
      p.y -= Math.min(minY, 0);
    });
  }

  return tables.map((t) => ({
    ...t,
    x: placed[t.name]?.x ?? 20,
    y: placed[t.name]?.y ?? 20,
    w: TW,
    h: tableH(t),
  }));
}

/* ── Border connection point ────────────────────────────── */
function borderPt(node, towardX, towardY) {
  const cx = node.x + node.w / 2;
  const cy = node.y + node.h / 2;
  const dx = towardX - cx, dy = towardY - cy;
  if (dx === 0 && dy === 0) return { x: cx, y: node.y };
  const hw = node.w / 2, hh = node.h / 2;
  const absDx = Math.abs(dx), absDy = Math.abs(dy);
  if (absDx * hh >= absDy * hw) {
    const sx = dx > 0 ? 1 : -1;
    return { x: cx + sx * hw, y: cy + (dy / absDx) * hw };
  } else {
    const sy = dy > 0 ? 1 : -1;
    return { x: cx + (dx / absDy) * hh, y: cy + sy * hh };
  }
}

/* ── Canvas size ─────────────────────────────────────────── */
function canvasSize(laid) {
  if (!laid.length) return { w: 600, h: 400 };
  const r = Math.max(...laid.map((t) => t.x + t.w)) + 60;
  const b = Math.max(...laid.map((t) => t.y + t.h)) + 60;
  return { w: r, h: b };
}

/* ── Component ───────────────────────────────────────────── */
export default function ModelDiagram({ model, onClose }) {
  const tables = model.tables || [];
  const rels   = useMemo(() => dedupeRels(model.relationships || []), [model.relationships]);

  const laid   = useMemo(() => computeLayout(tables, rels), [tables, rels]);
  const { w: svgW, h: svgH } = useMemo(() => canvasSize(laid), [laid]);
  const nodeMap = useMemo(() => Object.fromEntries(laid.map((t) => [t.name, t])), [laid]);

  return (
    <div className="diagram-overlay" onClick={onClose}>
      <div className="diagram-modal" onClick={(e) => e.stopPropagation()}>

        <div className="diagram-header">
          <h2>Diagramma del modello</h2>
          <div className="diagram-legend">
            <span className="legend-item fact">Fatto</span>
            <span className="legend-item dimension">Dimensione</span>
            <span className="legend-item bridge">Bridge</span>
          </div>
          <button className="diagram-close" onClick={onClose}>✕</button>
        </div>

        <div className="diagram-body">
          {tables.length === 0 ? (
            <p className="diagram-empty">Nessuna tabella nel modello.</p>
          ) : (
            <svg viewBox={`0 0 ${svgW} ${svgH}`} width={svgW} height={svgH}
              style={{ maxWidth: "100%", height: "auto" }}>
              <defs>
                <marker id="arr1" markerWidth="9" markerHeight="7" refX="9" refY="3.5" orient="auto">
                  <polygon points="0 0, 9 3.5, 0 7" fill="#6b8cba" />
                </marker>
                <marker id="arrN" markerWidth="10" markerHeight="8" refX="1" refY="4" orient="auto">
                  <path d="M9,1 L1,4 L9,7" stroke="#6b8cba" strokeWidth="1.8" fill="none" />
                </marker>
                <filter id="shadow">
                  <feDropShadow dx="0" dy="2" stdDeviation="4" floodOpacity="0.13" />
                </filter>
              </defs>

              {/* ── Connections (drawn first, below tables) ── */}
              {rels.map((r, i) => {
                const fn = nodeMap[r.from_table];
                const tn = nodeMap[r.to_table];
                if (!fn || !tn) return null;

                const fcx = fn.x + fn.w / 2, fcy = fn.y + fn.h / 2;
                const tcx = tn.x + tn.w / 2, tcy = tn.y + tn.h / 2;

                const p1 = borderPt(fn, tcx, tcy);
                const p2 = borderPt(tn, fcx, fcy);

                // offset control point perpendicular to line so label is clear
                const mx = (p1.x + p2.x) / 2;
                const my = (p1.y + p2.y) / 2;
                const len = Math.hypot(p2.x - p1.x, p2.y - p1.y) || 1;
                // small perpendicular nudge
                const perp = 30;
                const cpx = mx + (-(p2.y - p1.y) / len) * perp;
                const cpy = my + ((p2.x - p1.x) / len) * perp;

                const d = `M${p1.x},${p1.y} Q${cpx},${cpy} ${p2.x},${p2.y}`;

                // midpoint along curve (approx t=0.5)
                const lx = 0.25 * p1.x + 0.5 * cpx + 0.25 * p2.x;
                const ly = 0.25 * p1.y + 0.5 * cpy + 0.25 * p2.y;

                const label = `${r.from_column} → ${r.to_column}`;
                const lw = label.length * 5.5 + 14;

                return (
                  <g key={i}>
                    <path d={d} fill="none" stroke="#6b8cba" strokeWidth="2"
                      strokeDasharray={r.cross_filter === "Both" ? "6,3" : undefined}
                      markerEnd="url(#arr1)" markerStart="url(#arrN)" />

                    {/* label */}
                    <rect x={lx - lw / 2} y={ly - 10} width={lw} height={18}
                      rx="4" fill="white" stroke="#c5d0e0" strokeWidth="1" />
                    <text x={lx} y={ly + 4} textAnchor="middle" fontSize="10" fill="#444">
                      {label}
                    </text>

                    {/* N / 1 badges */}
                    <text x={p1.x + (cpx - p1.x) * 0.25}
                      y={p1.y + (cpy - p1.y) * 0.25 - 8}
                      textAnchor="middle" fontSize="12" fill="#6b8cba" fontWeight="bold">N</text>
                    <text x={p2.x + (cpx - p2.x) * 0.25}
                      y={p2.y + (cpy - p2.y) * 0.25 - 8}
                      textAnchor="middle" fontSize="12" fill="#6b8cba" fontWeight="bold">1</text>
                  </g>
                );
              })}

              {/* ── Tables (drawn on top) ── */}
              {laid.map((t) => {
                const c    = COLOR[t.type] || DEF_COLOR;
                const cols = t.columns || [];
                return (
                  <g key={t.name} filter="url(#shadow)">
                    <rect x={t.x} y={t.y} width={t.w} height={t.h}
                      rx="7" fill="white" stroke={c.border} strokeWidth="1.5" />
                    <rect x={t.x} y={t.y} width={t.w} height={HEADER_H} rx="7" fill={c.fill} />
                    <rect x={t.x} y={t.y + HEADER_H - 8} width={t.w} height={8} fill={c.fill} />
                    <text x={t.x + t.w / 2} y={t.y + 22}
                      textAnchor="middle" fontSize="13" fontWeight="700" fill={c.text}>
                      {t.name}
                    </text>
                    {cols.map((col, ci) => {
                      const ry = t.y + HEADER_H + ci * COL_H;
                      return (
                        <g key={col.name}>
                          <line x1={t.x + 1} y1={ry} x2={t.x + t.w - 1} y2={ry}
                            stroke={c.sep} strokeWidth="0.5" opacity="0.35" />
                          {col.isKey && (
                            <text x={t.x + 9} y={ry + 15} fontSize="10">🔑</text>
                          )}
                          <text x={t.x + (col.isKey ? 24 : 9)} y={ry + 15}
                            fontSize="11" fill={col.isKey ? c.fill : "#222"}
                            fontWeight={col.isKey ? "700" : "400"}>
                            {col.name}
                          </text>
                          <text x={t.x + t.w - 7} y={ry + 15}
                            textAnchor="end" fontSize="9" fill="#aaa">
                            {col.dataType || ""}
                          </text>
                        </g>
                      );
                    })}
                  </g>
                );
              })}
            </svg>
          )}
        </div>
      </div>
    </div>
  );
}

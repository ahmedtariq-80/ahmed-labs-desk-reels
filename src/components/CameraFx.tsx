import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";

/** One camera move per beat, produced by story_plan.py (public/assets/camera.json). */
export interface CameraSegment {
  t0: number;
  t1: number;
  peak: number;
  ease_in: number;
  ease_out: number;
  ox: number;
  oy: number;
}

const easeOutCubic = (x: number) => 1 - Math.pow(1 - x, 3);

/** Slow push-in on every beat, hard punch-in on claim/twist/resolution beats. The strongest active move wins. */
export const punchAt = (segments: CameraSegment[], t: number) => {
  let best = { scale: 1, ox: 540, oy: 960 };
  for (const s of segments) {
    if (t < s.t0 || t > s.t1) continue;
    const up = easeOutCubic(
      Math.min(1, (t - s.t0) / Math.max(0.01, s.ease_in)),
    );
    const down = Math.min(1, (s.t1 - t) / Math.max(0.01, s.ease_out));
    const scale = 1 + (s.peak - 1) * Math.min(up, down);
    if (scale > best.scale) best = { scale, ox: s.ox, oy: s.oy };
  }
  return best;
};

/** Handheld feel from the style spec: ~8 px drift, a hair of rotation, ~0.6 % exposure wobble. Deterministic. */
export const driftAt = (t: number) => ({
  dx: 6 * Math.sin(t * 0.71) + 2.5 * Math.sin(t * 1.93 + 1),
  dy: 7 * Math.sin(t * 0.53 + 0.6) + 2.5 * Math.sin(t * 2.31),
  rot: 0.12 * Math.sin(t * 0.41 + 2),
  expo: 1 + 0.006 * Math.sin(t * 0.9),
});

/** Film grain: six pre-made noise tiles cycled at 12 fps (tools/printcut/make_fx.py). */
export const Grain: React.FC<{ frame: number }> = ({ frame }) => (
  <Img
    src={staticFile(`assets/fx/grain_${Math.floor(frame / 2) % 6}.png`)}
    style={{
      position: "absolute",
      inset: 0,
      width: "100%",
      height: "100%",
      objectFit: "cover",
      mixBlendMode: "overlay",
      opacity: 0.16,
      pointerEvents: "none",
    }}
  />
);

/** Soft darkening toward the edges: gives the flat desk photo some depth. */
export const Vignette: React.FC = () => (
  <AbsoluteFill
    style={{
      background:
        "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.24) 100%)",
      pointerEvents: "none",
    }}
  />
);

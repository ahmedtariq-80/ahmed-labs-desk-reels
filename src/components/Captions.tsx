import React, { useEffect, useState } from "react";
import { staticFile, useDelayRender } from "remotion";
import { useJson } from "../utils/useJson";

/**
 * Story-driven captions and hook. Both are produced by tools/printcut/story_plan.py:
 *   public/assets/captions.json  one entry per spoken word (size tier, colour, pill, position)
 *   public/assets/hook.json      the two-line hook (small line over big line)
 */
type Rgb = [number, number, number];

interface CaptionWord {
  t0: number;
  t1: number;
  text: string;
  tier: "S" | "M" | "L" | "XL";
  font_px: number;
  pill: boolean;
  pill_bg: Rgb | null;
  color: Rgb;
  y: number;
  pop: number;
}

interface HookSpec {
  small: string;
  big: string;
  big_lines?: string[];
  line_gap?: number;
  small_px: number;
  big_px: number;
  y_small: number;
  y_big: number;
  t0: number;
  t1: number;
}

const rgb = (c: Rgb) => `rgb(${c[0]},${c[1]},${c[2]})`;
const FONT = '"Short Stack", "Patrick Hand", "Comic Sans MS", sans-serif';

const useShortStack = () => {
  const { delayRender, continueRender } = useDelayRender();
  const [handle] = useState(() => delayRender("Loading Short Stack font"));
  useEffect(() => {
    const face = new FontFace(
      "Short Stack",
      `url(${staticFile("fonts/ShortStack-Regular.ttf")})`,
    );
    face
      .load()
      .then((f) => {
        document.fonts.add(f);
      })
      .catch(() => undefined)
      .finally(() => continueRender(handle));
  }, [handle, continueRender]);
};

/** One word at a time. Tier decides size, the pill marks the keyword, the first frames pop. */
export const Captions: React.FC<{ tSec: number; basePath?: string }> = ({
  tSec,
  basePath = "assets",
}) => {
  useShortStack();
  const words = useJson<CaptionWord[]>(`${basePath}/captions.json`);
  if (!words) return null;

  let active: CaptionWord | null = null;
  for (const w of words) {
    if (tSec >= w.t0 && tSec < w.t1) active = w;
  }
  if (!active) return null;

  const popDur = active.tier === "XL" ? 0.125 : 0.083;
  const k = Math.max(0, Math.min(1, 1 - (tSec - active.t0) / popDur));
  const scale = 1 + (active.pop - 1) * k;

  return (
    <div
      className="pointer-events-none absolute inset-x-0 z-40 flex justify-center"
      style={{ top: active.y, transform: "translateY(-50%)" }}
    >
      <span
        style={{
          fontFamily: FONT,
          fontSize: active.font_px,
          lineHeight: 1,
          whiteSpace: "nowrap",
          color: rgb(active.color),
          background:
            active.pill && active.pill_bg ? rgb(active.pill_bg) : "none",
          padding: active.pill ? "0.18em 0.45em" : 0,
          borderRadius: "0.4em",
          transform: `scale(${scale})`,
          transformOrigin: "center center",
          textShadow: active.pill ? "none" : "0 3px 12px rgba(0,0,0,0.8)",
        }}
      >
        {active.text}
      </span>
    </div>
  );
};

/** Two-line hook: small line over big line (size contrast is the style). */
export const HookTitle: React.FC<{ tSec: number; basePath?: string }> = ({
  tSec,
  basePath = "assets",
}) => {
  useShortStack();
  const hook = useJson<HookSpec | null>(`${basePath}/hook.json`);
  if (!hook || tSec < hook.t0 || tSec >= hook.t1) return null;

  // Entrance: the small line fades in, then the big lines slam in from 1.25x (2-3 frames at 24 fps).
  const age = tSec - hook.t0;
  const line = (
    text: string,
    px: number,
    y: number,
    delay: number,
    slam: boolean,
  ) => {
    const k = Math.max(0, Math.min(1, (age - delay) / 0.14));
    const scale = slam ? 1 + 0.25 * Math.pow(1 - k, 2) : 1;
    return (
      <div
        className="absolute inset-x-0 text-center"
        style={{
          top: y,
          opacity: k,
          transform: `translateY(-50%) scale(${scale})`,
          fontFamily: FONT,
          fontSize: px,
          lineHeight: 1,
          whiteSpace: "nowrap",
          color: "rgb(245,245,239)",
          textShadow: "0 4px 14px rgba(0,0,0,0.6)",
        }}
      >
        {text}
      </div>
    );
  };

  return (
    <div className="pointer-events-none absolute inset-0">
      {line(hook.small, hook.small_px, hook.y_small, 0, false)}
      {(hook.big_lines ?? [hook.big]).map((text, i) => (
        <React.Fragment key={i}>
          {line(
            text,
            hook.big_px,
            hook.y_big + i * (hook.line_gap ?? 0),
            0.12 + i * 0.1,
            true,
          )}
        </React.Fragment>
      ))}
    </div>
  );
};

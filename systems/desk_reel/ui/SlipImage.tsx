import React from "react";
import { Img, random, staticFile, useCurrentFrame } from "remotion";
import type { EnterDirection } from "./PaperSlip";

export interface SlipImageProps {
  id: string;
  src: string;
  startFrame: number;
  exitFrame?: number;
  enterFrom?: EnterDirection;
  height?: number;
  className?: string;
}

const getDirectionOffset = (dir: EnterDirection, step: number): [number, number] => {
  if (dir === "left") return [-step, 0];
  if (dir === "right") return [step, 0];
  if (dir === "top") return [0, -step];
  if (dir === "bottom") return [0, step];
  return [0, 0];
};

/**
 * Renders a pre-generated `slipgen.py` hand-lettered strip PNG with
 * 16 FPS stop-motion corner slide-in and STRIPS.md contact + spread shadows.
 */
export const SlipImage: React.FC<SlipImageProps> = ({
  id,
  src,
  startFrame,
  exitFrame,
  enterFrom = "left",
  height = 82,
  className = "",
}) => {
  const frame = useCurrentFrame();
  const localFrame = frame - startFrame;

  if (localFrame < 0) return null;
  if (exitFrame !== undefined && frame >= exitFrame) return null;

  const framesUntilExit = exitFrame !== undefined ? exitFrame - frame : null;
  const rotation = Number(((random(`slipimg-rot-${id}`) * 2.4) - 1.2).toFixed(2));

  let scale = 1.0;
  let tx = 0;
  let ty = 0;
  let opacity = 1;
  // STRIPS.md shadow: tight contact shadow (1.5, 3px) + very soft spread
  let filter =
    "drop-shadow(1.5px 3px 2px rgba(0,0,0,0.42)) drop-shadow(3px 8px 14px rgba(0,0,0,0.22))";

  if (framesUntilExit !== null && framesUntilExit <= 2) {
    scale = framesUntilExit === 2 ? 1.05 : 1.07;
    ty = framesUntilExit === 2 ? -6 : -14;
    opacity = framesUntilExit === 2 ? 1 : 0.65;
    filter = "drop-shadow(6px 18px 22px rgba(0,0,0,0.22))";
  } else if (localFrame === 0) {
    const [dx, dy] = getDirectionOffset(enterFrom, 96);
    scale = 1.08;
    tx = dx;
    ty = enterFrom === "drop" ? -12 : dy;
    filter = "drop-shadow(8px 20px 24px rgba(0,0,0,0.22))";
  } else if (localFrame === 1) {
    const [dx, dy] = getDirectionOffset(enterFrom, 46);
    scale = 1.06;
    tx = dx;
    ty = enterFrom === "drop" ? -8 : dy;
    filter = "drop-shadow(5px 14px 18px rgba(0,0,0,0.26))";
  } else if (localFrame === 2) {
    const [dx, dy] = getDirectionOffset(enterFrom, 14);
    scale = 1.03;
    tx = dx;
    ty = enterFrom === "drop" ? -3 : dy;
    filter = "drop-shadow(3px 8px 12px rgba(0,0,0,0.32))";
  }

  return (
    <div
      className={`inline-flex items-center justify-center ${className}`}
      style={{
        height,
        opacity,
        transform: `translate(${tx}px, ${ty}px) scale(${scale}) rotate(${rotation}deg)`,
        transformOrigin: "center center",
        filter,
      }}
    >
      <Img
        src={staticFile(src)}
        alt=""
        style={{ height: "100%", width: "auto" }}
      />
    </div>
  );
};

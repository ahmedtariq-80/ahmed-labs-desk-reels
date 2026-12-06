import React, { useId } from "react";
import { Img, random, staticFile, useCurrentFrame } from "remotion";

export type PaperSlipVariant = "intro" | "card" | "takeaway" | "cutout";
export type MarkerInkColor = "ink" | "teal" | "blue" | "red";
export type EnterDirection = "drop" | "left" | "right" | "top" | "bottom";

export interface PaperSlipProps {
  id: string;
  startFrame?: number;
  exitFrame?: number;
  tag?: string;
  title: string;
  body?: string;
  metric?: string;
  variant?: PaperSlipVariant;
  inkColor?: MarkerInkColor;
  stripIndex?: 1 | 2 | 3 | 4;
  enterFrom?: EnterDirection;
  rotationOffset?: number;
  className?: string;
  children?: React.ReactNode;
}

interface StopMotionPhysics {
  scale: number;
  translateX: number;
  translateY: number;
  opacity: number;
  filter: string;
}

const getDirectionOffset = (dir: EnterDirection, step: number): [number, number] => {
  if (dir === "left") return [-step, 0];
  if (dir === "right") return [step, 0];
  if (dir === "top") return [0, -step];
  if (dir === "bottom") return [0, step];
  return [0, 0];
};

const getPaperPhysics = (
  localFrame: number,
  framesUntilExit: number | null,
  enterFrom: EnterDirection,
): StopMotionPhysics => {
  // Quick 2-frame stop-motion lift-off when clearing the desk for the next act
  if (framesUntilExit !== null && framesUntilExit <= 2) {
    if (framesUntilExit <= 0) {
      return {
        scale: 1.08,
        translateX: 0,
        translateY: -18,
        opacity: 0,
        filter: "drop-shadow(0px 20px 25px rgba(0,0,0,0.20))",
      };
    }
    return {
      scale: framesUntilExit === 2 ? 1.06 : 1.07,
      translateX: 0,
      translateY: framesUntilExit === 2 ? -6 : -12,
      opacity: framesUntilExit === 2 ? 1 : 0.7,
      filter: "drop-shadow(0px 20px 25px rgba(0,0,0,0.20))",
    };
  }

  // Lift / Corner Slide-In Phase (Frames 0-2)
  if (localFrame === 0) {
    const [dx, dy] = getDirectionOffset(enterFrom, 96);
    return {
      scale: 1.08,
      translateX: dx,
      translateY: enterFrom === "drop" ? -12 : dy,
      opacity: 1,
      filter: "drop-shadow(0px 20px 25px rgba(0,0,0,0.22))",
    };
  }
  if (localFrame === 1) {
    const [dx, dy] = getDirectionOffset(enterFrom, 46);
    return {
      scale: 1.07,
      translateX: dx,
      translateY: enterFrom === "drop" ? -8 : dy,
      opacity: 1,
      filter: "drop-shadow(0px 16px 20px rgba(0,0,0,0.25))",
    };
  }
  if (localFrame === 2) {
    const [dx, dy] = getDirectionOffset(enterFrom, 14);
    return {
      scale: 1.04,
      translateX: dx,
      translateY: enterFrom === "drop" ? -4 : dy,
      opacity: 1,
      filter: "drop-shadow(0px 10px 14px rgba(0,0,0,0.32))",
    };
  }

  // Landing Phase (Frames 3-4+) and resting contact on desk
  return {
    scale: 1.0,
    translateX: 0,
    translateY: 0,
    opacity: 1,
    filter: "drop-shadow(0px 4px 8px rgba(0,0,0,0.42))",
  };
};

const INK_HEX: Record<MarkerInkColor, string> = {
  ink: "#161616",
  teal: "#0A7E73",
  blue: "#1E40AF",
  red: "#991B1B",
};

export const PaperSlip: React.FC<PaperSlipProps> = ({
  id,
  startFrame = 0,
  exitFrame,
  tag,
  title,
  body,
  metric,
  variant = "card",
  inkColor = "ink",
  stripIndex,
  enterFrom = "drop",
  rotationOffset,
  className = "",
  children,
}) => {
  const frame = useCurrentFrame();
  const reactId = useId();
  const filterId = `paper-grain-${reactId.replace(/[^a-zA-Z0-9_-]/g, "")}`;

  const localFrame = frame - startFrame;
  if (localFrame < 0) {
    return null;
  }
  if (exitFrame !== undefined && frame >= exitFrame) {
    return null;
  }

  const framesUntilExit =
    exitFrame !== undefined ? exitFrame - frame : null;
  const physics = getPaperPhysics(localFrame, framesUntilExit, enterFrom);

  // Deterministic per-slip random rotation between -1.5deg and +1.5deg
  const randomRotation = Number(((random(`slip-rot-${id}`) * 3) - 1.5).toFixed(2));
  const rotation = rotationOffset ?? randomRotation;

  const isCutout = variant === "cutout";
  const resolvedStrip =
    stripIndex ?? ((Math.floor(random(`strip-idx-${id}`) * 4) + 1) as 1 | 2 | 3 | 4);

  const paddingByVariant: Record<PaperSlipVariant, string> = {
    intro: "px-8 py-6",
    card: "px-7 py-5",
    takeaway: "px-8 py-6",
    cutout: "px-7 py-3.5",
  };

  const titleSizeByVariant: Record<PaperSlipVariant, string> = {
    intro: "text-[42px] leading-[1.06]",
    card: "text-[34px] leading-[1.1]",
    takeaway: "text-[39px] leading-[1.08]",
    cutout: "text-[34px] leading-[1.05] whitespace-nowrap",
  };

  return (
    <div
      className={`relative ${
        isCutout
          ? "inline-flex w-fit items-center justify-center"
          : "overflow-hidden rounded-sm border-2 border-inkBlack bg-paperStock"
      } ${paddingByVariant[variant]} ${className}`}
      style={{
        opacity: physics.opacity,
        transform: `translate(${physics.translateX}px, ${physics.translateY}px) scale(${physics.scale}) rotate(${rotation}deg)`,
        transformOrigin: "center center",
        filter: physics.filter,
      }}
    >
      {isCutout ? (
        /* Real photographed scissor-cut cardstock strip */
        <Img
          src={staticFile(`assets/cutouts/paper_strip_${resolvedStrip}.png`)}
          alt=""
          className="pointer-events-none absolute inset-0 h-full w-full object-fill"
        />
      ) : (
        <>
          {/* SVG noise texture / paper grain overlay at 12% opacity */}
          <svg
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full"
            style={{ opacity: 0.12 }}
          >
            <filter id={filterId}>
              <feTurbulence
                type="fractalNoise"
                baseFrequency="0.85"
                numOctaves={3}
                stitchTiles="stitch"
              />
              <feColorMatrix type="saturate" values="0" />
            </filter>
            <rect width="100%" height="100%" filter={`url(#${filterId})`} />
          </svg>
          <div className="pointer-events-none absolute inset-x-0 top-0 h-[2px] bg-white/75" />
        </>
      )}

      <div className="relative z-10 flex flex-col gap-2">
        {!isCutout && (tag || metric) && (
          <div className="flex items-center justify-between gap-4">
            {tag ? (
              <span className="inline-flex items-center rounded-sm border border-inkBlack bg-tealBrand px-3 py-1 font-mono text-[17px] font-bold uppercase tracking-wider text-paperStock">
                {tag}
              </span>
            ) : (
              <span />
            )}

            {metric && (
              <span className="font-mono text-[19px] font-extrabold tracking-tight text-tealBrand">
                {metric}
              </span>
            )}
          </div>
        )}

        <h2
          className={`tracking-wide ${titleSizeByVariant[variant]} ${
            isCutout ? "mix-blend-multiply opacity-90" : ""
          }`}
          style={{
            color: INK_HEX[inkColor],
            fontFamily: isCutout
              ? "'Permanent Marker', 'Inter', sans-serif"
              : undefined,
            fontWeight: isCutout ? 400 : 900,
          }}
        >
          {title}
        </h2>

        {body && (
          <p className="font-display text-[23px] font-semibold leading-snug text-inkBlack/85">
            {body}
          </p>
        )}

        {children}
      </div>
    </div>
  );
};

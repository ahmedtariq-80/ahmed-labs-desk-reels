import React from "react";
import { useCurrentFrame } from "remotion";

export interface TealArrowProps {
  startFrame: number;
  exitFrame?: number;
  direction?: "down-right" | "down-left" | "down";
  label?: string;
  className?: string;
}

export const TealArrow: React.FC<TealArrowProps> = ({
  startFrame,
  exitFrame,
  direction = "down",
  label,
  className = "",
}) => {
  const frame = useCurrentFrame();
  const localFrame = frame - startFrame;

  if (localFrame < 0) {
    return null;
  }
  if (exitFrame !== undefined && frame >= exitFrame) {
    return null;
  }

  // Discrete 4-frame stop-motion marker stroke draw
  const stepProgress =
    localFrame === 0
      ? 0.28
      : localFrame === 1
        ? 0.56
        : localFrame === 2
          ? 0.84
          : 1;

  const pathLength = 140;
  const dashOffset = pathLength * (1 - stepProgress);
  const showHead = localFrame >= 2;

  const pathByDirection: Record<
    NonNullable<TealArrowProps["direction"]>,
    { d: string; head: string; viewBox: string }
  > = {
    down: {
      viewBox: "0 0 80 96",
      d: "M 40 6 C 43 32, 37 56, 40 78",
      head: "M 25 65 L 40 84 L 55 65",
    },
    "down-right": {
      viewBox: "0 0 120 96",
      d: "M 18 10 C 44 22, 74 44, 92 78",
      head: "M 74 72 L 94 82 L 98 60",
    },
    "down-left": {
      viewBox: "0 0 120 96",
      d: "M 102 10 C 76 22, 46 44, 28 78",
      head: "M 22 60 L 26 82 L 46 72",
    },
  };

  const geom = pathByDirection[direction];

  return (
    <div
      className={`relative flex flex-col items-center justify-center ${className}`}
      style={{
        filter: "drop-shadow(0px 3px 4px rgba(0,0,0,0.35))",
      }}
    >
      <svg
        width="100"
        height="84"
        viewBox={geom.viewBox}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Ink outline under-stroke for high contrast against dark desk */}
        <path
          d={geom.d}
          stroke="#111111"
          strokeWidth="11"
          strokeLinecap="round"
          strokeDasharray={pathLength}
          strokeDashoffset={dashOffset}
        />
        <path
          d={geom.d}
          stroke="#0D9488"
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={pathLength}
          strokeDashoffset={dashOffset}
        />
        {showHead && (
          <>
            <path
              d={geom.head}
              stroke="#111111"
              strokeWidth="11"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <path
              d={geom.head}
              stroke="#0D9488"
              strokeWidth="6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </>
        )}
      </svg>

      {label && localFrame >= 2 && (
        <span className="-mt-2 rounded-sm border border-inkBlack bg-tealBrand px-2.5 py-0.5 font-mono text-[15px] font-bold uppercase tracking-wider text-paperStock shadow-[2px_2px_0px_#111111]">
          {label}
        </span>
      )}
    </div>
  );
};


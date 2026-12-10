import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  getStaticFiles,
  staticFile,
  useCurrentFrame,
  useDelayRender,
  useVideoConfig,
} from "remotion";
import { Badges } from "../../../src/components/Badges";
import { Captions, HookTitle } from "../../../src/components/Captions";
import {
  CameraSegment,
  Grain,
  Vignette,
  driftAt,
  punchAt,
} from "../../../src/components/CameraFx";
import { Sfx } from "../../../src/components/Sfx";
import { useJson } from "../../../src/utils/useJson";

interface MotionState {
  x: number;
  y: number;
  rot: number;
  scale: number;
  lift: number;
  hidden?: boolean;
}

interface MotionPlanItem {
  id: string;
  src: string;
  width: number;
  height: number;
  startSec: number;
  exitSec: number | null;
  entry: {
    style: string;
    angle: number;
    states: MotionState[];
  };
  exit: {
    angle: number;
    states: MotionState[];
  } | null;
}

interface MotionPlanJson {
  fpsObj: number;
  frameWidth: number;
  frameHeight: number;
  items: MotionPlanItem[];
}

const CssDeskFallback: React.FC = () => (
  <AbsoluteFill
    style={{
      background:
        "radial-gradient(circle at 45% 40%, #4b3a2c 0%, #2f231a 58%, #1c1510 100%)",
    }}
  >
    <div
      className="absolute rounded-[28px] border-2 border-white/10"
      style={{
        left: 24,
        right: 24,
        top: 315,
        bottom: 200,
        background:
          "linear-gradient(165deg, rgba(20,76,68,0.92) 0%, rgba(14,56,50,0.96) 100%)",
        boxShadow: "inset 0 0 60px rgba(0,0,0,0.45)",
      }}
    />
  </AbsoluteFill>
);

const resolveDeskAssetPath = (): string | null => {
  const files = getStaticFiles();
  const pngMatch = files.find((f) => f.name === "assets/desk.png");
  if (pngMatch) return pngMatch.name;
  const jpgMatch = files.find((f) => f.name === "assets/desk.jpg");
  if (jpgMatch) return jpgMatch.name;
  return null;
};

const useMotionPlan = (planPath: string): MotionPlanJson | null => {
  const { delayRender, continueRender } = useDelayRender();
  const [handle] = useState(() => delayRender(`Loading ${planPath}`));
  const [plan, setPlan] = useState<MotionPlanJson | null>(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const res = await fetch(staticFile(planPath));
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = (await res.json()) as MotionPlanJson;
        if (!cancelled) setPlan(json);
      } catch {
        if (!cancelled) setPlan(null);
      } finally {
        continueRender(handle);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [planPath, handle, continueRender]);

  return plan;
};

const getItemStateAtTime = (
  item: MotionPlanItem,
  tSec: number,
  fpsObj: number,
): MotionState | null => {
  if (tSec < item.startSec) return null;

  if (item.exitSec !== null && item.exit && tSec >= item.exitSec) {
    const k = Math.floor((tSec - item.exitSec) * fpsObj);
    const states = item.exit.states;
    const st = states[Math.min(k, states.length - 1)];
    if (st.hidden) return null;
    return st;
  }

  const k = Math.floor((tSec - item.startSec) * fpsObj);
  const states = item.entry.states;
  return states[Math.min(k, states.length - 1)];
};

/**
 * Renders one strip or printed cut-out using motion.py's 360-degree path
 * and single top-left lamp shadow (wide + tight contact).
 */
const MotionObject: React.FC<{
  item: MotionPlanItem;
  tSec: number;
  fpsObj: number;
}> = ({ item, tSec, fpsObj }) => {
  const st = getItemStateAtTime(item, tSec, fpsObj);
  if (!st) return null;

  const lift = st.lift;
  const wideOx = (5 + 16 * lift).toFixed(1);
  const wideOy = (9 + 26 * lift).toFixed(1);
  const wideBlur = (8 + 12 * lift).toFixed(1);
  const wideOp = (0.14 + 0.1 * lift).toFixed(2);

  const tightOx = (1.5 + 3 * lift).toFixed(1);
  const tightOy = (3 + 6 * lift).toFixed(1);
  const tightBlur = (2.2 + 3 * lift).toFixed(1);
  const tightOp = (0.4 - 0.22 * lift).toFixed(2);

  const filter = `drop-shadow(${wideOx}px ${wideOy}px ${wideBlur}px rgba(0,0,0,${wideOp})) drop-shadow(${tightOx}px ${tightOy}px ${tightBlur}px rgba(0,0,0,${tightOp}))`;

  return (
    <div
      className="pointer-events-none absolute left-0 top-0"
      style={{
        width: item.width,
        height: item.height,
        transform: `translate(${st.x - item.width / 2}px, ${st.y - item.height / 2}px) rotate(${st.rot}deg) scale(${st.scale})`,
        transformOrigin: "center center",
        filter,
      }}
    >
      <Img
        src={staticFile(item.src)}
        alt=""
        style={{ width: "100%", height: "100%", objectFit: "contain" }}
      />
    </div>
  );
};

export type DeskReelProps = {
  motionPlanPath?: string;
  wordsPath?: string;
  audioPath?: string;
  hookLine1?: string;
  hookLine2?: string;
  hookLine2DelaySec?: number;
  hookEndSec?: number;
};

export const DeskReel: React.FC<DeskReelProps> = ({
  motionPlanPath = "assets/motion_plan.json",
  audioPath = "assets/narration.mp3",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const [deskImgFailed, setDeskImgFailed] = useState(false);

  const motionPlan = useMotionPlan(motionPlanPath);
  const deskAsset = resolveDeskAssetPath();
  const basePath = motionPlanPath.startsWith("active/") ? "active" : "assets";

  const tSec = frame / fps;

  // Camera: a constant 1.015 floor keeps handheld drift from exposing the desk edge; the real movement
  // is the per-beat push/punch-in from public/assets/camera.json (capped so no strip leaves the frame).
  const baseScale = 1.015;
  const cameraPlan = useJson<{ segments: CameraSegment[] }>(
    `${basePath}/camera.json`,
  );
  const punch = punchAt(cameraPlan?.segments ?? [], tSec);
  const drift = driftAt(tSec);

  return (
    <AbsoluteFill className="bg-inkBlack font-display text-inkBlack">
      {/* Voiceover */}
      <Audio src={staticFile(audioPath)} />

      {/* Paper sounds: arrivals, landings, desk clears (sfx.json) */}
      <Sfx basePath={basePath} />

      {/* 2.5D Overhead Camera Layer: punch-in (outer) + handheld drift and exposure wobble (inner) */}
      <AbsoluteFill
        style={{
          transform: `scale(${punch.scale})`,
          transformOrigin: `${punch.ox}px ${punch.oy}px`,
        }}
      >
        <AbsoluteFill
          style={{
            transform: `translate(${drift.dx}px, ${drift.dy}px) rotate(${drift.rot}deg) scale(${baseScale})`,
            transformOrigin: "center center",
            filter: `brightness(${drift.expo})`,
          }}
        >
          {/* Base Layer: Top-down desk photo */}
          <CssDeskFallback />
          {deskAsset && !deskImgFailed && (
            <Img
              src={staticFile(deskAsset)}
              alt="Overhead studio desk"
              onError={() => setDeskImgFailed(true)}
              className="absolute inset-0 h-full w-full object-cover"
            />
          )}

          {/* Two-line hook, driven by hook.json */}
          <HookTitle tSec={tSec} basePath={basePath} />

          {/* 360-degree Stop-Motion Objects (no hands, on twos = 12 FPS) */}
          {motionPlan?.items.map((item) => (
            <MotionObject
              key={item.id}
              item={item}
              tSec={tSec}
              fpsObj={motionPlan.fpsObj}
            />
          ))}
        </AbsoluteFill>
      </AbsoluteFill>

      {/* Depth + film grain over the desk (captions and badges stay clean on top) */}
      <Vignette />
      <Grain frame={frame} />

      {/* Story-driven single-word captions, driven by captions.json */}
      <Captions tSec={tSec} basePath={basePath} />

      {/* Persistent Brand & Compliance Badges */}
      <Badges />
    </AbsoluteFill>
  );
};

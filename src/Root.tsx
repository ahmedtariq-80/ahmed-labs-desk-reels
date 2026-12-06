import "./index.css";
import React from "react";
import { CalculateMetadataFunction, Composition, staticFile } from "remotion";
import { DeskReel, DeskReelProps } from "../systems/desk_reel/ui/DeskReel";
import {
  WhisperTranscriptJson,
  parseWhisperTimestamps,
} from "./utils/useTimestamps";

const COMP_FPS = 24; // Objects update on twos (12 FPS) via motion.py
const DEFAULT_DURATION_FRAMES = 768; // 32 seconds at 24 FPS

const calculateReelMetadata: CalculateMetadataFunction<DeskReelProps> = async ({
  props,
}) => {
  const wordsPath = props.wordsPath ?? "assets/narration.words.json";
  try {
    const response = await fetch(staticFile(wordsPath));
    if (!response.ok) {
      return { durationInFrames: DEFAULT_DURATION_FRAMES };
    }
    const json = (await response.json()) as WhisperTranscriptJson;
    const parsed = parseWhisperTimestamps(json, COMP_FPS);
    return {
      durationInFrames: parsed.durationFrames,
    };
  } catch {
    return {
      durationInFrames: DEFAULT_DURATION_FRAMES,
    };
  }
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="DeskReel"
        component={DeskReel}
        durationInFrames={DEFAULT_DURATION_FRAMES}
        fps={COMP_FPS}
        width={1080}
        height={1920}
        calculateMetadata={calculateReelMetadata}
        defaultProps={{
          motionPlanPath: "assets/motion_plan.json",
          wordsPath: "assets/narration.words.json",
          audioPath: "assets/narration.mp3",
          hookLine1: "LOOKS PREMIUM.",
          hookLine2: "STILL WON'T SELL.",
          hookLine2DelaySec: 1.66,
          hookEndSec: 4.75,
        }}
      />

      <Composition
        id="SmithChartReel"
        component={DeskReel}
        durationInFrames={512}
        fps={COMP_FPS}
        width={1080}
        height={1920}
        calculateMetadata={calculateReelMetadata}
        defaultProps={{
          motionPlanPath: "assets/smith/motion_plan.json",
          wordsPath: "assets/smith/narration.words.json",
          audioPath: "assets/smith/narration.mp3",
          hookLine1: "THIS WEIRD CIRCLE",
          hookLine2: "RUNS EVERY ANTENNA.",
          hookLine2DelaySec: 1.1,
          hookEndSec: 3.3,
        }}
      />

      <Composition
        id="ActiveReel"
        component={DeskReel}
        durationInFrames={DEFAULT_DURATION_FRAMES}
        fps={COMP_FPS}
        width={1080}
        height={1920}
        calculateMetadata={calculateReelMetadata}
        defaultProps={{
          motionPlanPath: "active/motion_plan.json",
          wordsPath: "active/narration.words.json",
          audioPath: "active/narration.mp3",
          hookLine1: "AHMED LABS",
          hookLine2: "CREATIVE STRATEGY",
          hookLine2DelaySec: 1.0,
          hookEndSec: 3.5,
        }}
      />
    </>
  );
};

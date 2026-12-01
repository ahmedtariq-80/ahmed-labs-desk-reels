import "./index.css";
import React from "react";
import { CalculateMetadataFunction, Composition, staticFile } from "remotion";
import { DeskReel } from "./compositions/DeskReel";
import {
  WhisperTranscriptJson,
  parseWhisperTimestamps,
} from "./utils/useTimestamps";

const COMP_FPS = 24; // Objects update on twos (12 FPS) via motion.py
const DEFAULT_DURATION_FRAMES = 768; // 32 seconds at 24 FPS

const calculateDeskReelMetadata: CalculateMetadataFunction<
  Record<string, unknown>
> = async () => {
  try {
    const response = await fetch(staticFile("assets/narration.words.json"));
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
        calculateMetadata={calculateDeskReelMetadata}
      />
    </>
  );
};

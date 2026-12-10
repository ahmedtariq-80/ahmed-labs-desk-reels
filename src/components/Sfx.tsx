import React from "react";
import { Audio, Sequence, staticFile, useVideoConfig } from "remotion";
import { useJson } from "../utils/useJson";

interface SfxEvent {
  t: number;
  file: string;
  vol: number;
}

/** Paper sounds for every strip arrival, landing and desk clear (public/assets/sfx.json, made by story_plan.py). */
export const Sfx: React.FC<{ basePath?: string }> = ({
  basePath = "assets",
}) => {
  const { fps } = useVideoConfig();
  const events = useJson<SfxEvent[]>(`${basePath}/sfx.json`);
  if (!events) return null;
  return (
    <>
      {events.map((e, i) => (
        <Sequence
          key={`${e.file}-${i}`}
          from={Math.max(0, Math.round(e.t * fps))}
          durationInFrames={Math.ceil(0.7 * fps)}
        >
          <Audio src={staticFile(`assets/sfx/${e.file}.wav`)} volume={e.vol} />
        </Sequence>
      ))}
    </>
  );
};

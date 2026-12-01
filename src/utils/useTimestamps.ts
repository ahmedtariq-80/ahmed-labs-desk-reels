import { useEffect, useState } from "react";
import { staticFile, useDelayRender } from "remotion";

export const REEL_FPS = 16;

export type KeyAdTerm =
  | "Ad Strategy"
  | "Hook"
  | "CTR"
  | "Retargeting"
  | "Conversion";

export type TriggerTargetType =
  | "intro-card"
  | "paper-slip"
  | "teal-arrow"
  | "concept-card"
  | "takeaway-card";

export interface WhisperRawWord {
  word?: string;
  text?: string;
  start: number;
  end: number;
  confidence?: number;
}

export interface WhisperRawSegment {
  id?: number;
  start?: number;
  end?: number;
  text?: string;
  words?: WhisperRawWord[];
}

export interface WhisperTranscriptJson {
  text?: string;
  language?: string;
  segments?: WhisperRawSegment[];
  words?: WhisperRawWord[];
}

export interface TimedWord {
  word: string;
  normalized: string;
  startSec: number;
  endSec: number;
  startFrame: number;
  endFrame: number;
  confidence: number;
}

export interface TermTriggerSpec {
  term: KeyAdTerm;
  paperSlipId: string;
  targetType: TriggerTargetType;
  arrowId?: string;
  conceptCardId?: string;
  fallbackFrame: number;
}

export interface TriggerEvent {
  term: KeyAdTerm;
  matchedText: string;
  startSec: number;
  endSec: number;
  startFrame: number;
  endFrame: number;
  spec: TermTriggerSpec;
}

export interface StoryboardFrames {
  introFrame: number;
  conceptFrame: number;
  weakCtaFrame: number;
  swapCtaFrame: number;
  takeawayFrame: number;
  saveFrame: number;
  closeFrame: number;
}

export interface ParsedTimestamps {
  fullText: string;
  fps: number;
  words: TimedWord[];
  triggers: Record<KeyAdTerm, TriggerEvent>;
  triggerList: TriggerEvent[];
  storyboard: StoryboardFrames;
  durationFrames: number;
}

export const KEY_TERM_SPECS: Record<KeyAdTerm, TermTriggerSpec> = {
  "Ad Strategy": {
    term: "Ad Strategy",
    paperSlipId: "intro-ad-strategy",
    targetType: "intro-card",
    conceptCardId: "concept-intro",
    fallbackFrame: 0,
  },
  Hook: {
    term: "Hook",
    paperSlipId: "slip-hook",
    targetType: "paper-slip",
    conceptCardId: "concept-hook",
    fallbackFrame: 80,
  },
  CTR: {
    term: "CTR",
    paperSlipId: "slip-ctr",
    targetType: "teal-arrow",
    arrowId: "arrow-weak-to-swap",
    conceptCardId: "concept-ctr",
    fallbackFrame: 201,
  },
  Retargeting: {
    term: "Retargeting",
    paperSlipId: "slip-retargeting",
    targetType: "teal-arrow",
    arrowId: "arrow-swap-to-takeaway",
    conceptCardId: "concept-retargeting",
    fallbackFrame: 280,
  },
  Conversion: {
    term: "Conversion",
    paperSlipId: "takeaway-conversion",
    targetType: "takeaway-card",
    arrowId: "arrow-retargeting-to-conversion",
    conceptCardId: "concept-conversion",
    fallbackFrame: 364,
  },
};

const KEY_TERMS_ORDERED: KeyAdTerm[] = [
  "Ad Strategy",
  "Hook",
  "CTR",
  "Retargeting",
  "Conversion",
];

/**
 * Converts a timestamp in seconds to a discrete frame index at 16 FPS.
 */
export const secondsToFrame = (
  timestampSec: number,
  fps: number = REEL_FPS,
): number => {
  return Math.round(timestampSec * fps);
};

const normalizeToken = (raw: string): string => {
  return raw
    .toLowerCase()
    .replace(/^[^a-z0-9]+|[^a-z0-9]+$/gi, "")
    .trim();
};

const extractRawWords = (data: WhisperTranscriptJson): WhisperRawWord[] => {
  if (Array.isArray(data.segments) && data.segments.length > 0) {
    const collected: WhisperRawWord[] = [];
    for (const seg of data.segments) {
      if (Array.isArray(seg.words)) {
        collected.push(...seg.words);
      }
    }
    if (collected.length > 0) {
      return collected;
    }
  }
  if (Array.isArray(data.words)) {
    return data.words;
  }
  return [];
};

const buildFallbackTrigger = (
  term: KeyAdTerm,
  fps: number,
): TriggerEvent => {
  const spec = KEY_TERM_SPECS[term];
  return {
    term,
    matchedText: term,
    startSec: Number((spec.fallbackFrame / fps).toFixed(3)),
    endSec: Number(((spec.fallbackFrame + 8) / fps).toFixed(3)),
    startFrame: spec.fallbackFrame,
    endFrame: spec.fallbackFrame + 8,
    spec,
  };
};

const findPhraseFrame = (
  words: TimedWord[],
  tokens: string[],
  minFrame: number,
  fallbackFrame: number,
): number => {
  for (let i = 0; i <= words.length - tokens.length; i++) {
    if (words[i].startFrame < minFrame) {
      continue;
    }
    let matched = true;
    for (let j = 0; j < tokens.length; j++) {
      if (words[i + j].normalized !== tokens[j]) {
        matched = false;
        break;
      }
    }
    if (matched) {
      return words[i].startFrame;
    }
  }
  return fallbackFrame;
};

export const parseWhisperTimestamps = (
  data: WhisperTranscriptJson,
  fps: number = REEL_FPS,
): ParsedTimestamps => {
  const rawWords = extractRawWords(data);
  const words: TimedWord[] = rawWords
    .map((w) => {
      const text = (w.word ?? w.text ?? "").trim();
      return {
        word: text,
        normalized: normalizeToken(text),
        startSec: w.start,
        endSec: w.end,
        startFrame: secondsToFrame(w.start, fps),
        endFrame: secondsToFrame(w.end, fps),
        confidence: w.confidence ?? 1,
      };
    })
    .filter((w) => w.word.length > 0);

  const triggers = {
    "Ad Strategy": buildFallbackTrigger("Ad Strategy", fps),
    Hook: buildFallbackTrigger("Hook", fps),
    CTR: buildFallbackTrigger("CTR", fps),
    Retargeting: buildFallbackTrigger("Retargeting", fps),
    Conversion: buildFallbackTrigger("Conversion", fps),
  } as Record<KeyAdTerm, TriggerEvent>;

  const found = new Set<KeyAdTerm>();

  for (let i = 0; i < words.length; i++) {
    const current = words[i];
    const next = words[i + 1];

    // Match 2-word phrase "Ad Strategy"
    if (
      !found.has("Ad Strategy") &&
      current.normalized === "ad" &&
      next?.normalized === "strategy"
    ) {
      triggers["Ad Strategy"] = {
        term: "Ad Strategy",
        matchedText: `${current.word} ${next.word}`,
        startSec: current.startSec,
        endSec: next.endSec,
        startFrame: current.startFrame,
        endFrame: next.endFrame,
        spec: KEY_TERM_SPECS["Ad Strategy"],
      };
      found.add("Ad Strategy");
      continue;
    }

    // Match single-word terms
    for (const term of KEY_TERMS_ORDERED) {
      if (term === "Ad Strategy" || found.has(term)) {
        continue;
      }
      if (current.normalized === term.toLowerCase()) {
        triggers[term] = {
          term,
          matchedText: current.word,
          startSec: current.startSec,
          endSec: current.endSec,
          startFrame: current.startFrame,
          endFrame: current.endFrame,
          spec: KEY_TERM_SPECS[term],
        };
        found.add(term);
      }
    }
  }

  const triggerList = KEY_TERMS_ORDERED.map((term) => triggers[term]).sort(
    (a, b) => a.startFrame - b.startFrame,
  );

  // Semantic storyboard cue points aligned to voiceover phrases (with fallback to key terms)
  const introFrame = found.has("Ad Strategy")
    ? triggers["Ad Strategy"].startFrame
    : words[0]?.startFrame ?? 0;

  const conceptFrame = found.has("Hook")
    ? triggers.Hook.startFrame
    : findPhraseFrame(words, ["here's"], introFrame + 16, 80);

  const weakCtaFrame = found.has("CTR")
    ? triggers.CTR.startFrame
    : findPhraseFrame(words, ["but", "the", "button"], conceptFrame + 16, 201);

  const swapCtaFrame = found.has("Retargeting")
    ? triggers.Retargeting.startFrame
    : findPhraseFrame(words, ["swap"], weakCtaFrame + 16, 280);

  const takeawayFrame = found.has("Conversion")
    ? triggers.Conversion.startFrame
    : findPhraseFrame(words, ["one", "promise"], swapCtaFrame + 16, 364);

  const saveFrame = findPhraseFrame(words, ["save", "that"], takeawayFrame, 425);
  const closeFrame = findPhraseFrame(words, ["send", "it"], saveFrame, 478);

  const lastWordEndFrame =
    words.length > 0 ? words[words.length - 1].endFrame : 220;

  return {
    fullText:
      data.text ??
      words
        .map((w) => w.word)
        .join(" ")
        .trim(),
    fps,
    words,
    triggers,
    triggerList,
    storyboard: {
      introFrame,
      conceptFrame,
      weakCtaFrame,
      swapCtaFrame,
      takeawayFrame,
      saveFrame,
      closeFrame,
    },
    durationFrames: Math.max(256, lastWordEndFrame + Math.round(fps * 1.0)),
  };
};

const EMPTY_PARSED = parseWhisperTimestamps({}, REEL_FPS);

/**
 * Loads `public/assets/narration.words.json`, converts timestamps to 16 FPS frames,
 * and returns word timing + key ad strategy term triggers.
 */
export const useTimestamps = (
  assetPath: string = "assets/narration.words.json",
  fps: number = REEL_FPS,
): { data: ParsedTimestamps; isLoaded: boolean } => {
  const { delayRender, continueRender } = useDelayRender();
  const [handle] = useState(() => delayRender("Loading Whisper timestamps"));
  const [data, setData] = useState<ParsedTimestamps>(EMPTY_PARSED);
  const [isLoaded, setIsLoaded] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      try {
        const response = await fetch(staticFile(assetPath));
        if (!response.ok) {
          throw new Error(`HTTP ${response.status} loading ${assetPath}`);
        }
        const json = (await response.json()) as WhisperTranscriptJson;
        if (!cancelled) {
          setData(parseWhisperTimestamps(json, fps));
          setIsLoaded(true);
        }
      } catch {
        if (!cancelled) {
          setData(parseWhisperTimestamps({}, fps));
          setIsLoaded(true);
        }
      } finally {
        continueRender(handle);
      }
    };

    void load();

    return () => {
      cancelled = true;
    };
  }, [assetPath, fps, handle, continueRender]);

  return { data, isLoaded };
};

export const getActiveWordAtFrame = (
  words: TimedWord[],
  frame: number,
): TimedWord | null => {
  for (const word of words) {
    if (frame >= word.startFrame && frame <= word.endFrame) {
      return word;
    }
  }
  return null;
};

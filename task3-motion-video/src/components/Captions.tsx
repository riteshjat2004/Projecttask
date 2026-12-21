import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { THEME } from "../theme";

export interface WordItem {
  word: string;
  start: number;
  end: number;
}

export interface SegmentItem {
  id: number;
  start: number;
  end: number;
  text: string;
  words: WordItem[];
}

interface CaptionsProps {
  segments: SegmentItem[];
  compact?: boolean;
}

export const Captions: React.FC<CaptionsProps> = ({ segments, compact = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const activeSeg = segments.find((s) => t >= s.start - 0.15 && t <= s.end + 0.35);
  if (!activeSeg) return null;

  // Group long segments into ~8-word chunks so captions stay crisp and never overflow
  // Merge punctuation/decimal fragments (e.g. "2" + ".8%." -> "2.8%.") for crisp typography
  const rawWords = activeSeg.words.length ? activeSeg.words : [];
  const words: WordItem[] = [];
  for (const w of rawWords) {
    if (words.length && /^[.,%!?]/.test(w.word)) {
      words[words.length - 1] = {
        ...words[words.length - 1],
        word: words[words.length - 1].word + w.word,
        end: w.end,
      };
    } else {
      words.push(w);
    }
  }
  const chunkSize = compact ? 7 : 10;
  let activeIdx = words.findIndex((w) => t >= w.start && t <= w.end + 0.08);
  if (activeIdx === -1) {
    // Hold nearest spoken word inside the segment
    activeIdx = words.reduce((best, w, i) => (t >= w.start ? i : best), 0);
  }
  const chunkStart = Math.floor(activeIdx / chunkSize) * chunkSize;
  const visibleWords = words.slice(chunkStart, chunkStart + chunkSize);

  const localIn = Math.max(0, (t - activeSeg.start) * fps);
  const opacity = interpolate(localIn, [0, 6], [0, 1], { extrapolateRight: "clamp" });

  return (
    <div
      style={{
        opacity,
        background: "rgba(16, 14, 12, 0.84)",
        border: `1px solid ${THEME.border}`,
        borderRadius: 16,
        padding: compact ? "16px 22px" : "14px 24px",
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        alignItems: "center",
        gap: compact ? "8px 11px" : "6px 10px",
        boxShadow: "0 12px 32px rgba(0,0,0,0.42)",
        maxWidth: compact ? "96%" : "100%",
      }}
    >
      {visibleWords.map((w, idx) => {
        const globalIdx = chunkStart + idx;
        const isCurrent = globalIdx === activeIdx;
        const isSpoken = t >= w.start;
        return (
          <span
            key={`${activeSeg.id}-${globalIdx}`}
            style={{
              fontFamily: THEME.fontSans,
              fontSize: compact ? 34 : 28,
              fontWeight: isCurrent ? 800 : 600,
              lineHeight: 1.28,
              color: isCurrent ? THEME.gold : isSpoken ? THEME.text : "rgba(246,241,231,0.48)",
              transform: isCurrent ? "scale(1.06)" : "scale(1)",
              display: "inline-block",
              letterSpacing: "-0.01em",
            }}
          >
            {w.word}
          </span>
        );
      })}
    </div>
  );
};

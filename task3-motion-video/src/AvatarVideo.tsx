import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Captions, SegmentItem } from "./components/Captions";
import { SceneDef, SceneStage } from "./components/SceneStage";
import captionsJson from "./data/captions.json";
import scenesJson from "./data/scenes.json";
import { THEME } from "./theme";

interface AvatarVideoProps {
  orientation: "landscape" | "portrait";
}

export const AvatarVideo: React.FC<AvatarVideoProps> = ({ orientation }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const progress = Math.min(100, (frame / Math.max(1, durationInFrames - 1)) * 100);

  const scenes = scenesJson.scenes as SceneDef[];
  const segments = captionsJson.segments as SegmentItem[];
  const activeScene = scenes.find((s) => t >= s.start && t < s.end) || scenes[scenes.length - 1];
  const isVertical = orientation === "portrait";

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at ${isVertical ? "50% 18%" : "72% 28%"}, ${THEME.bgGlow} 0%, ${THEME.bg} 62%)`,
        fontFamily: THEME.fontSans,
        color: THEME.text,
        overflow: "hidden",
      }}
    >
      {/* Subtle architectural grid lines */}
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(246,241,231,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(246,241,231,0.03) 1px, transparent 1px)",
          backgroundSize: "64px 64px",
        }}
      />

      {/* Top editorial header bar */}
      <div
        style={{
          position: "absolute",
          top: isVertical ? 44 : 34,
          left: isVertical ? 48 : 56,
          right: isVertical ? 48 : 56,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 5,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ width: 12, height: 12, borderRadius: 3, background: THEME.gold }} />
          <span style={{ fontSize: 18, fontWeight: 800, letterSpacing: "0.14em", color: THEME.muted }}>
            {scenesJson.seriesLabel}
          </span>
        </div>
        <div style={{ fontSize: 18, fontWeight: 700, color: THEME.gold, letterSpacing: "0.06em" }}>
          {String(scenes.indexOf(activeScene) + 1).padStart(2, "0")} / {String(scenes.length).padStart(2, "0")}
        </div>
      </div>

      {isVertical ? (
        /* 9:16 VERTICAL (1080x1920): Top motion stage, Middle 1:1 avatar card, Bottom captions */
        <AbsoluteFill
          style={{
            padding: "110px 52px 72px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 28,
          }}
        >
          <div style={{ width: "100%", minHeight: 540, display: "flex", alignItems: "center" }}>
            <SceneStage scene={activeScene} vertical />
          </div>

          <div
            style={{
              width: 780,
              height: 780,
              borderRadius: 34,
              overflow: "hidden",
              border: `2px solid ${THEME.borderStrong}`,
              boxShadow: "0 28px 80px rgba(0,0,0,0.58)",
              position: "relative",
              flexShrink: 0,
            }}
          >
            <OffthreadVideo
              src={staticFile(scenesJson.videoFile)}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </div>

          <div style={{ width: "100%", minHeight: 165, display: "flex", justifyContent: "center", alignItems: "center" }}>
            <Captions segments={segments} compact />
          </div>
        </AbsoluteFill>
      ) : (
        /* 16:9 LANDSCAPE (1920x1080): Left 1:1 framed avatar + Right synced motion graphics + bottom captions */
        <AbsoluteFill
          style={{
            padding: "92px 64px 54px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            gap: 26,
          }}
        >
          <div
            style={{
              flex: 1,
              display: "grid",
              gridTemplateColumns: "680px 1fr",
              gap: 64,
              alignItems: "center",
            }}
          >
            <div
              style={{
                width: 680,
                height: 680,
                borderRadius: 30,
                overflow: "hidden",
                border: `2px solid ${THEME.borderStrong}`,
                boxShadow: "0 30px 76px rgba(0,0,0,0.55)",
                position: "relative",
              }}
            >
              <OffthreadVideo
                src={staticFile(scenesJson.videoFile)}
                style={{ width: "100%", height: "100%", objectFit: "cover" }}
              />
            </div>

            <div style={{ display: "flex", alignItems: "center", minHeight: 540 }}>
              <SceneStage scene={activeScene} />
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "center", alignItems: "center", minHeight: 108 }}>
            <Captions segments={segments} />
          </div>
        </AbsoluteFill>
      )}

      {/* Bottom progress bar */}
      <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 8, background: "rgba(255,255,255,0.08)" }}>
        <div
          style={{
            height: "100%",
            width: `${progress}%`,
            background: `linear-gradient(90deg, ${THEME.gold}, #F3CB72)`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

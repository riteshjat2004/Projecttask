import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { THEME } from "../theme";

export interface SceneDef {
  id: string;
  type: string;
  start: number;
  end: number;
  kicker: string;
  title?: string;
  subtitle?: string;
  metric?: string;
  metricLabel?: string;
  note?: string;
  drivers?: { label: string; cue: number }[];
  banks?: { name: string; tag: string; cue: number }[];
  leftLabel?: string;
  rightLabel?: string;
  callout?: string;
  winners?: { name: string; highlight: string; cue: number }[];
  steps?: string[];
}

const KickerPill: React.FC<{ text: string; color?: string; bg?: string }> = ({
  text,
  color = THEME.gold,
  bg = THEME.goldSoft,
}) => (
  <div
    style={{
      display: "inline-flex",
      alignSelf: "flex-start",
      alignItems: "center",
      gap: 10,
      padding: "8px 16px",
      borderRadius: 999,
      background: bg,
      border: `1px solid ${color}55`,
      color,
      fontSize: 18,
      fontWeight: 800,
      letterSpacing: "0.1em",
      textTransform: "uppercase",
    }}
  >
    <span style={{ width: 8, height: 8, borderRadius: "50%", background: color }} />
    {text}
  </div>
);

const DriverIcon: React.FC<{ label: string }> = ({ label }) => {
  const stroke = THEME.gold;
  if (label === "Homes") {
    return (
      <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke={stroke} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M3 10.5L12 3l9 7.5" />
        <path d="M5 10v10h14V10" />
        <path d="M9 20v-6h6v6" />
      </svg>
    );
  }
  if (label === "Cars") {
    return (
      <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke={stroke} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M5 16l1.5-5h11L19 16" />
        <rect x="3" y="14" width="18" height="5" rx="2" />
        <circle cx="7.5" cy="19" r="1.5" />
        <circle cx="16.5" cy="19" r="1.5" />
      </svg>
    );
  }
  return (
    <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke={stroke} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="7" width="18" height="13" rx="2" />
      <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
      <path d="M3 13h18" />
    </svg>
  );
};

interface SceneStageProps {
  scene: SceneDef;
  vertical?: boolean;
}

export const SceneStage: React.FC<SceneStageProps> = ({ scene, vertical = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const enterFrame = Math.max(0, (t - scene.start) * fps);
  const exitRem = (scene.end - t) * fps;
  const enter = spring({ frame: enterFrame, fps, config: { damping: 16, stiffness: 120 } });
  const exitOpacity = interpolate(exitRem, [0, 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const opacity = Math.min(1, enter) * exitOpacity;
  const translateY = interpolate(enter, [0, 1], [28, 0]);

  const cardStyle: React.CSSProperties = {
    width: "100%",
    opacity,
    transform: `translateY(${translateY}px)`,
    display: "flex",
    flexDirection: "column",
    gap: vertical ? 22 : 24,
    fontFamily: THEME.fontSans,
    color: THEME.text,
  };

  if (scene.type === "hook") {
    const badgeReveal = spring({ frame: Math.max(0, (t - 4.6) * fps), fps, config: { damping: 14 } });
    return (
      <div style={cardStyle}>
        <KickerPill text={scene.kicker} />
        <h1
          style={{
            margin: 0,
            fontSize: vertical ? 54 : 58,
            fontWeight: 900,
            lineHeight: 1.08,
            letterSpacing: "-0.03em",
          }}
        >
          {scene.title}
        </h1>
        <div
          style={{
            background: THEME.surfaceElevated,
            border: `1px solid ${THEME.borderStrong}`,
            borderRadius: 18,
            padding: vertical ? "18px 22px" : "20px 26px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 16,
            opacity: Math.max(0.35, badgeReveal),
            transform: `translateY(${interpolate(badgeReveal, [0, 1], [14, 0])}px)`,
          }}
        >
          <span style={{ fontSize: vertical ? 24 : 26, color: THEME.muted, fontWeight: 600 }}>
            {scene.subtitle}
          </span>
          <span
            style={{
              padding: "8px 14px",
              borderRadius: 10,
              background: THEME.sageSoft,
              color: THEME.sage,
              fontWeight: 800,
              fontSize: 18,
              whiteSpace: "nowrap",
            }}
          >
            ERA OVER ✓
          </span>
        </div>
      </div>
    );
  }

  if (scene.type === "stat-trend") {
    const drawProgress = interpolate(enterFrame, [8, 55], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const countVal = interpolate(enterFrame, [5, 42], [11.2, 2.8], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const pathLen = 520;
    return (
      <div style={cardStyle}>
        <KickerPill text={scene.kicker} color={THEME.sage} bg={THEME.sageSoft} />
        <div style={{ display: "flex", alignItems: "baseline", gap: 20, flexWrap: "wrap" }}>
          <span
            style={{
              fontSize: vertical ? 104 : 118,
              fontWeight: 900,
              color: THEME.gold,
              letterSpacing: "-0.04em",
              lineHeight: 0.95,
            }}
          >
            {countVal.toFixed(1)}%
          </span>
          <span style={{ fontSize: vertical ? 28 : 30, fontWeight: 700, color: THEME.text }}>
            {scene.metricLabel}
          </span>
        </div>
        <div
          style={{
            background: THEME.surface,
            border: `1px solid ${THEME.border}`,
            borderRadius: 20,
            padding: "28px 26px 22px",
          }}
        >
          <svg width="100%" viewBox="0 -12 520 168" style={{ overflow: "visible" }}>
            <line x1="10" y1="130" x2="510" y2="130" stroke={THEME.border} strokeWidth="2" />
            <path
              d="M 20 22 C 120 30, 175 62, 260 88 C 350 112, 420 118, 498 122"
              fill="none"
              stroke={THEME.sage}
              strokeWidth="7"
              strokeLinecap="round"
              strokeDasharray={pathLen}
              strokeDashoffset={pathLen * (1 - drawProgress)}
            />
            <circle cx="20" cy="22" r="8" fill={THEME.coral} />
            <circle cx="498" cy="122" r="10" fill={THEME.gold} opacity={drawProgress > 0.88 ? 1 : 0} />
            <text x="16" y="10" fill={THEME.muted} fontSize="15" fontWeight="700">Peak Bad Loans</text>
            <text x="392" y="106" fill={THEME.gold} fontSize="17" fontWeight="800">~2.8% Today</text>
          </svg>
          <div style={{ marginTop: 10, color: THEME.muted, fontSize: 21, fontWeight: 500 }}>{scene.note}</div>
        </div>
      </div>
    );
  }

  if (scene.type === "credit-boom") {
    const pct = interpolate(enterFrame, [6, 52], [0, 15], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return (
      <div style={cardStyle}>
        <KickerPill text={scene.kicker} />
        <div style={{ display: "flex", alignItems: "baseline", gap: 18, flexWrap: "wrap" }}>
          <span style={{ fontSize: vertical ? 92 : 108, fontWeight: 900, color: THEME.gold, lineHeight: 0.95 }}>
            ~{Math.round(pct)}%
          </span>
          <span style={{ fontSize: vertical ? 28 : 30, fontWeight: 700 }}>{scene.metricLabel}</span>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 16 }}>
          {(scene.drivers || []).map((d) => {
            const pop = spring({ frame: Math.max(0, (t - d.cue) * fps), fps, config: { damping: 13 } });
            return (
              <div
                key={d.label}
                style={{
                  background: THEME.surfaceElevated,
                  border: `1px solid ${pop > 0.5 ? THEME.borderStrong : THEME.border}`,
                  borderRadius: 18,
                  padding: vertical ? "20px 14px" : "24px 18px",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  gap: 12,
                  opacity: Math.max(0.25, pop),
                  transform: `scale(${interpolate(pop, [0, 1], [0.88, 1])})`,
                }}
              >
                <DriverIcon label={d.label} />
                <span style={{ fontSize: vertical ? 22 : 24, fontWeight: 800 }}>{d.label}</span>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  if (scene.type === "bank-leaders") {
    return (
      <div style={cardStyle}>
        <KickerPill text={scene.kicker} color={THEME.sage} bg={THEME.sageSoft} />
        <h2 style={{ margin: 0, fontSize: vertical ? 44 : 48, fontWeight: 900, letterSpacing: "-0.03em" }}>
          {scene.title}
        </h2>
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {(scene.banks || []).map((b) => {
            const slide = spring({ frame: Math.max(0, (t - b.cue) * fps), fps, config: { damping: 15 } });
            return (
              <div
                key={b.name}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  background: THEME.surfaceElevated,
                  border: `1px solid ${THEME.borderStrong}`,
                  borderRadius: 16,
                  padding: vertical ? "18px 22px" : "20px 26px",
                  opacity: Math.max(0.18, slide),
                  transform: `translateX(${interpolate(slide, [0, 1], [-30, 0])}px)`,
                }}
              >
                <span style={{ fontSize: vertical ? 27 : 30, fontWeight: 800 }}>{b.name}</span>
                <span
                  style={{
                    background: THEME.sageSoft,
                    color: THEME.sage,
                    padding: "7px 14px",
                    borderRadius: 999,
                    fontSize: 17,
                    fontWeight: 800,
                  }}
                >
                  {b.tag} ✓
                </span>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  if (scene.type === "deposit-twist") {
    const loanPct = interpolate(enterFrame, [10, 60], [18, 88], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const depPct = interpolate(enterFrame, [18, 70], [18, 46], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return (
      <div style={cardStyle}>
        <KickerPill text={scene.kicker} color={THEME.coral} bg={THEME.coralSoft} />
        <h2 style={{ margin: 0, fontSize: vertical ? 42 : 46, fontWeight: 900, letterSpacing: "-0.03em" }}>
          {scene.title}
        </h2>
        <div style={{ background: THEME.surface, border: `1px solid ${THEME.border}`, borderRadius: 18, padding: "24px 26px", display: "flex", flexDirection: "column", gap: 20 }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 22, fontWeight: 700, marginBottom: 8 }}>
              <span>{scene.leftLabel}</span>
              <span style={{ color: THEME.gold }}>SURGING ↑</span>
            </div>
            <div style={{ height: 26, borderRadius: 999, background: "#2A241E", overflow: "hidden" }}>
              <div style={{ width: `${loanPct}%`, height: "100%", borderRadius: 999, background: `linear-gradient(90deg, ${THEME.gold}, #F3C76B)` }} />
            </div>
          </div>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 22, fontWeight: 700, marginBottom: 8 }}>
              <span>{scene.rightLabel}</span>
              <span style={{ color: THEME.coral }}>LAGGING ↓</span>
            </div>
            <div style={{ height: 26, borderRadius: 999, background: "#2A241E", overflow: "hidden" }}>
              <div style={{ width: `${depPct}%`, height: "100%", borderRadius: 999, background: `linear-gradient(90deg, ${THEME.coral}, #E98B74)` }} />
            </div>
          </div>
        </div>
        <div
          style={{
            background: THEME.coralSoft,
            border: `1px solid ${THEME.coral}66`,
            borderRadius: 14,
            padding: "14px 20px",
            fontSize: vertical ? 21 : 23,
            fontWeight: 800,
            color: "#FFD4CA",
            textAlign: "center",
          }}
        >
          {scene.callout}
        </div>
      </div>
    );
  }

  if (scene.type === "deposit-winners") {
    return (
      <div style={cardStyle}>
        <KickerPill text={scene.kicker} />
        <h2 style={{ margin: 0, fontSize: vertical ? 42 : 46, fontWeight: 900, letterSpacing: "-0.03em" }}>
          {scene.title}
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: vertical ? "1fr" : "1fr 1fr", gap: 18 }}>
          {(scene.winners || []).map((w) => {
            const pop = spring({ frame: Math.max(0, (t - w.cue) * fps), fps, config: { damping: 14 } });
            return (
              <div
                key={w.name}
                style={{
                  background: THEME.surfaceElevated,
                  border: `2px solid ${THEME.gold}88`,
                  borderRadius: 20,
                  padding: "24px 24px",
                  opacity: Math.max(0.28, pop),
                  transform: `translateY(${interpolate(pop, [0, 1], [18, 0])}px)`,
                }}
              >
                <div style={{ fontSize: 16, fontWeight: 800, color: THEME.sage, marginBottom: 8 }}>WELL POSITIONED ✓</div>
                <div style={{ fontSize: vertical ? 28 : 30, fontWeight: 900, marginBottom: 8 }}>{w.name}</div>
                <div style={{ fontSize: 19, color: THEME.muted, lineHeight: 1.4 }}>{w.highlight}</div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  // outro-timeline
  return (
    <div style={cardStyle}>
      <KickerPill text={scene.kicker} />
      <h2 style={{ margin: 0, fontSize: vertical ? 46 : 52, fontWeight: 900, lineHeight: 1.1, letterSpacing: "-0.03em" }}>
        {scene.title}
      </h2>
      <div style={{ display: "grid", gridTemplateColumns: vertical ? "1fr 1fr" : "repeat(4, 1fr)", gap: 12 }}>
        {(scene.steps || []).map((step, i) => {
          const pop = spring({ frame: Math.max(0, enterFrame - i * 8), fps, config: { damping: 15 } });
          return (
            <div
              key={step}
              style={{
                background: i === 3 ? THEME.goldSoft : THEME.surfaceElevated,
                border: `1px solid ${i === 3 ? THEME.gold : THEME.border}`,
                borderRadius: 14,
                padding: "16px 14px",
                textAlign: "center",
                opacity: pop,
              }}
            >
              <div style={{ fontSize: 14, fontWeight: 800, color: THEME.gold, marginBottom: 4 }}>0{i + 1}</div>
              <div style={{ fontSize: 20, fontWeight: 800 }}>{step}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

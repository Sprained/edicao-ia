import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

export type CaptionItem = {
  start_s: number;
  end_s: number;
  text: string;
};

export type CaptionsProps = {
  items: CaptionItem[];
  corDestaque: string;
  orientacao?: "horizontal" | "vertical";
};

export const Captions: React.FC<CaptionsProps> = ({
  items,
  corDestaque,
  orientacao = "vertical",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTime = frame / fps;
  const isVertical = orientacao === "vertical";

  const active = items.find(
    (item) => currentTime >= item.start_s && currentTime <= item.end_s
  );
  if (!active) {
    return null;
  }

  const localFrame = Math.max(0, (currentTime - active.start_s) * fps);
  const opacity = interpolate(localFrame, [0, 3], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const translateY = interpolate(localFrame, [0, 4], [10, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        padding: isVertical ? "0 56px 260px 56px" : "0 140px 84px 140px",
        fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      }}
    >
      <div
        style={{
          opacity,
          transform: `translateY(${translateY}px)`,
          maxWidth: isVertical ? 960 : 1400,
          backgroundColor: "rgba(15, 23, 42, 0.86)",
          borderBottom: `4px solid ${corDestaque}`,
          borderRadius: 14,
          padding: isVertical ? "16px 26px" : "14px 28px",
          boxShadow: "0 10px 28px rgba(0, 0, 0, 0.45)",
          textAlign: "center",
        }}
      >
        <span
          style={{
            color: "#F8FAFC",
            fontSize: isVertical ? 40 : 38,
            fontWeight: 700,
            lineHeight: 1.28,
          }}
        >
          {active.text}
        </span>
      </div>
    </AbsoluteFill>
  );
};

import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export type LowerThirdProps = {
  titulo: string;
  subtitulo?: string;
  corDestaque: string;
  orientacao?: "horizontal" | "vertical";
  posicao?: "topo" | "baixo";
};

export const LowerThird: React.FC<LowerThirdProps> = ({
  titulo,
  subtitulo,
  corDestaque,
  orientacao = "horizontal",
  posicao,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const isVertical = orientacao === "vertical";
  const posEfetiva = posicao ?? (isVertical ? "topo" : "baixo");

  const entrada = spring({
    frame,
    fps,
    config: { damping: 16, stiffness: 140 },
  });

  const saida = spring({
    frame: frame - (durationInFrames - 18),
    fps,
    config: { damping: 18, stiffness: 160 },
  });

  const progresso = entrada - saida;
  const deslocamentoX = interpolate(progresso, [0, 1], [-80, 0]);
  const opacidade = interpolate(progresso, [0, 1], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: posEfetiva === "topo" ? "flex-start" : "flex-end",
        alignItems: "flex-start",
        padding: posEfetiva === "topo" ? "140px 48px 0 48px" : "0 48px 96px 72px",
        fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "stretch",
          maxWidth: isVertical ? 960 : 1200,
          opacity: opacidade,
          transform: `translateX(${deslocamentoX}px)`,
          borderRadius: 14,
          overflow: "hidden",
          boxShadow: "0 12px 32px rgba(0, 0, 0, 0.35)",
        }}
      >
        <div style={{ width: 10, flexShrink: 0, backgroundColor: corDestaque }} />
        <div
          style={{
            backgroundColor: "rgba(15, 23, 42, 0.88)",
            padding: isVertical ? "20px 28px" : "18px 28px",
            display: "flex",
            flexDirection: "column",
            gap: 6,
          }}
        >
          <span
            style={{
              color: "#F8FAFC",
              fontSize: isVertical ? 42 : 40,
              fontWeight: 700,
              lineHeight: 1.15,
            }}
          >
            {titulo}
          </span>
          {subtitulo ? (
            <span
              style={{
                color: "#CBD5E1",
                fontSize: isVertical ? 26 : 24,
                fontWeight: 400,
                lineHeight: 1.25,
              }}
            >
              {subtitulo}
            </span>
          ) : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};

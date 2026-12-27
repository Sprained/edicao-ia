import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export type InfoCardProps = {
  badge?: string;
  titulo: string;
  descricao: string;
  corDestaque: string;
  orientacao?: "horizontal" | "vertical";
  posicao?: "topo" | "baixo";
};

export const InfoCard: React.FC<InfoCardProps> = ({
  badge,
  titulo,
  descricao,
  corDestaque,
  orientacao = "vertical",
  posicao,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const isVertical = orientacao === "vertical";
  const posEfetiva = posicao ?? (isVertical ? "topo" : "baixo");

  const entrada = spring({
    frame,
    fps,
    config: { damping: 16, stiffness: 130 },
  });

  const saida = spring({
    frame: frame - (durationInFrames - 20),
    fps,
    config: { damping: 18, stiffness: 150 },
  });

  const progresso = entrada - saida;
  const deslocamentoY = interpolate(progresso, [0, 1], [posEfetiva === "topo" ? -60 : 60, 0]);
  const opacidade = interpolate(progresso, [0, 1], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Barra discreta na base indicando o tempo de leitura do card
  const barraProgresso = interpolate(frame, [12, durationInFrames - 20], [100, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: posEfetiva === "topo" ? "flex-start" : "flex-end",
        alignItems: "center",
        padding: posEfetiva === "topo" ? "140px 48px 0 48px" : "0 48px 96px 48px",
        fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: isVertical ? 960 : 920,
          opacity: opacidade,
          transform: `translateY(${deslocamentoY}px)`,
          borderRadius: 16,
          overflow: "hidden",
          backgroundColor: "rgba(15, 23, 42, 0.90)",
          border: `1px solid ${corDestaque}55`,
          boxShadow: "0 16px 40px rgba(0, 0, 0, 0.45)",
        }}
      >
        <div style={{ padding: "24px 30px", display: "flex", flexDirection: "column", gap: 10 }}>
          {badge ? (
            <span
              style={{
                alignSelf: "flex-start",
                backgroundColor: `${corDestaque}22`,
                color: corDestaque,
                fontSize: 22,
                fontWeight: 700,
                letterSpacing: "0.06em",
                textTransform: "uppercase",
                padding: "6px 14px",
                borderRadius: 999,
              }}
            >
              {badge}
            </span>
          ) : null}

          <span
            style={{
              color: "#F8FAFC",
              fontSize: 44,
              fontWeight: 700,
              lineHeight: 1.15,
            }}
          >
            {titulo}
          </span>

          <span
            style={{
              color: "#CBD5E1",
              fontSize: 30,
              fontWeight: 400,
              lineHeight: 1.35,
            }}
          >
            {descricao}
          </span>
        </div>

        <div style={{ width: "100%", height: 6, backgroundColor: "rgba(255, 255, 255, 0.08)" }}>
          <div
            style={{
              width: `${barraProgresso}%`,
              height: "100%",
              backgroundColor: corDestaque,
            }}
          />
        </div>
      </div>
    </AbsoluteFill>
  );
};

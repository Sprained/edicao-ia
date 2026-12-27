import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { Captions, CaptionsProps } from "./components/Captions";
import { InfoCard, InfoCardProps } from "./components/InfoCard";
import { LowerThird, LowerThirdProps } from "./components/LowerThird";

const calcDimensions: CalculateMetadataFunction<{ orientacao?: "horizontal" | "vertical" }> = ({
  props,
}) => {
  const isVertical = props.orientacao === "vertical";
  return {
    width: isVertical ? 1080 : 1920,
    height: isVertical ? 1920 : 1080,
  };
};

const calcCaptionsMetadata: CalculateMetadataFunction<CaptionsProps> = ({ props }) => {
  const isVertical = props.orientacao === "vertical";
  const lastEnd = props.items.length > 0 ? Math.max(...props.items.map((i) => i.end_s)) : 3;
  return {
    width: isVertical ? 1080 : 1920,
    height: isVertical ? 1920 : 1080,
    durationInFrames: Math.max(30, Math.ceil((lastEnd + 0.5) * 30)),
  };
};

const defaultLowerThirdProps: LowerThirdProps = {
  titulo: "Edição com IA",
  subtitulo: "Testando o fluxo na prática",
  corDestaque: "#38BDF8",
  orientacao: "vertical",
};

const defaultInfoCardProps: InfoCardProps = {
  badge: "⚡ O que é isso?",
  titulo: "EcoFlow",
  descricao:
    "Estação de energia portátil — tipo uma power bank gigante pra manter internet, PC ou TV ligados quando acaba a luz.",
  corDestaque: "#38BDF8",
  orientacao: "vertical",
};

const defaultCaptionsProps: CaptionsProps = {
  corDestaque: "#38BDF8",
  orientacao: "vertical",
  items: [
    { start_s: 0.2, end_s: 2.2, text: "Testando legendas animadas no Remotion" },
    { start_s: 2.3, end_s: 4.5, text: "Com fundo transparente e visual dark tech" },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="LowerThird"
        component={LowerThird}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultLowerThirdProps}
        calculateMetadata={calcDimensions}
      />
      <Composition
        id="InfoCard"
        component={InfoCard}
        durationInFrames={180}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultInfoCardProps}
        calculateMetadata={calcDimensions}
      />
      <Composition
        id="Captions"
        component={Captions}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultCaptionsProps}
        calculateMetadata={calcCaptionsMetadata}
      />
    </>
  );
};

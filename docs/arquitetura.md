# Arquitetura — Pipeline de Edição Assistida por IA

## Objetivo
Montar um fluxo (futuramente empacotado em Agent Skills) em que agentes de IA executam o trabalho pesado de edição padrão — cortes, junção de clipes, correção básica de áudio, animações/motion graphics e legendas — entregando **um projeto editável** para uma pessoa dar os toques finais (ex.: color grading fino, ajustes manuais de ritmo) em um editor de mercado.

## Stack escolhida

| Camada | Ferramenta | Papel |
|---|---|---|
| **Mídia, cortes, áudio e 360°** | `FFmpeg` + `Python` (`uv`) | Análise de silêncio, normalização/limpeza de áudio, transcodificação, reframe 360° (`v360`). |
| **Transcrição e legendas** | Whisper (local) | Transcrição com timestamps por palavra para cortes por texto e geração de `.srt`. |
| **Animações / Motion Graphics** | `Remotion` (Node.js + React/TS) | Geração programática de títulos, overlays e legendas animadas com fundo transparente (ProRes 4444). |
| **Intercâmbio de projeto** | `OpenTimelineIO` (`.otio`) / `FCPXML` | Montagem da timeline multi-track editável sem acoplamento a um editor único. |
| **Editor visual (toques finais)** | `DaVinci Resolve Free` | Importação da `.otio` + `.srt`, correção de cor final e render/ajuste fino manual. |
| **Suporte a IA (futuro)** | Agent Skills (Remotion Skills + skill própria do pipeline) | Instruções e workflows reutilizáveis para agentes (Claude, Gemini, GPT). |

## Decisões tomadas e alternativas descartadas

### 1. Timeline aberta (`.otio` / `FCPXML`) em vez de DaVinci Resolve MCP
- **Decisão:** Gerar timelines `.otio` em Python e importar manualmente no DaVinci Resolve Free (`File > Import Timeline`).
- **Por quê:** A Blackmagic removeu o scripting externo via Python da versão Free (restrições de UI na 19.1 e remoção do scripting externo na 21.1). Os MCPs da comunidade (`samuelgursky/davinci-resolve-mcp`, etc.) exigem **DaVinci Resolve Studio** (US$ 295).
- **Vantagem extra:** `.otio` / `FCPXML` também abre no Premiere Pro, Final Cut Pro e Kdenlive — o fluxo não fica preso a um único editor.

### 2. Remotion Agent Skills em vez de MCP para Remotion
- **Decisão:** Usar o fluxo oficial de Agent Skills (`npx remotion skills add`) com preview local via `Remotion Studio`.
- **Por quê:** O MCP oficial da Remotion é voltado apenas para gestão de licença/equipe/billing, não para criação de vídeo. Como o Remotion é código React/TS local, o agente edita diretamente os arquivos com feedback visual imediato.

### 3. Correção de cor fica no DaVinci (toque final)
- **Decisão:** No máximo aplicar LUT base (`.cube`) via FFmpeg quando padronizado; color grading criativo fica na aba Color do DaVinci.
- **Por quê:** Ajustes complexos de cor não trafegam de forma confiável via `.otio`/`FCPXML` e exigem julgamento visual cena a cena.

## Gotchas conhecidos
- **DaVinci Resolve Free no Linux:** Não suporta decodificação nativa de H.264/H.265 nem áudio AAC por questões de licença (apenas no Studio). Em Linux, o pipeline precisará transcodar mídia para **DNxHR/ProRes + áudio PCM** antes de importar, ou usar **Kdenlive** como editor alternativo.
- **Versão do Python para libs de mídia:** Bibliotecas com bindings C++/ML (`OpenTimelineIO`, Whisper) podem não ter wheels pré-compilados para versões muito recentes do Python (ex.: 3.15). Usar `uv` para fixar Python 3.12 no ambiente virtual do projeto.
- **`faster-whisper` + `PyAV 19.x`:** `faster-whisper 1.2.x` chama `av.open(..., metadata_errors="ignore")`, parâmetro removido no `PyAV 19` (`TypeError`). Contornamos decodificando o áudio direto via `ffmpeg` para `numpy.ndarray` (16kHz mono) no `transcribe.py`, eliminando dependência do `PyAV`.
- **`ffmpeg` sem `libass` (ex.: Homebrew no macOS):** O binário padrão não inclui o filtro `subtitles` para queimar `.srt`. Por isso, legendas desenhadas no vídeo são geradas pelo componente **`Captions` no Remotion** — funciona igual em macOS, Windows e Linux e ainda entra como faixa transparente separada no DaVinci Resolve.
- **Vídeos de celular com FPS variável (VFR):** Clipes mobile frequentemente vêm com taxas como `29.6`–`29.9fps`. Os scripts `render_rough_cut.py` e `build_final.py` normalizam resolução, `fps=30` e áudio `48kHz stereo` no `filter_complex` antes do `concat`.

## Pendência / Estratégia para Insta360 (`.insv`)
A Insta360 grava em formato proprietário `.insv` (duas lentes fisheye + telemetria IMU). O plugin oficial *Insta360 Reframe* não existe para DaVinci Resolve (apenas Premiere/FCP).

### Caminhos mapeados (do mais simples ao mais automatizado)
1. **Curto prazo (recomendado pra começar):** Exportar no **app mobile da Insta360** ou no **Insta360 Studio** (gratuito, macOS/Windows) já estabilizado com FlowState em **MP4 360° equiretangular** (ou já enquadrado em 2D). A partir do MP4 360°, nosso pipeline pode fazer reframe programático via `ffmpeg` (`v360`) ou no DaVinci (Fusion / plugin gratuito OpenFX `Reframe360`).
2. **Médio prazo (automação em batch):** Solicitar acesso ao **Insta360 Desktop Media SDK** (possui CLI `MediaSDKTest` para stitch + FlowState headless). *Limitação:* suporta apenas **Windows e Ubuntu Linux com GPU NVIDIA (CUDA)** — sem versão macOS.
3. **Experimental (open-source):** Avaliar pipelines da comunidade (ex.: `insv-stitch` em Python/FFmpeg) para ler `.insv` direto sem SDK fechado. *Risco:* dependente de modelo específico da câmera e menor confiabilidade na estabilização.

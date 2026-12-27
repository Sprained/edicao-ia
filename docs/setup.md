# Setup do Ambiente

Este projeto usa **Node.js** (Remotion), **FFmpeg** (mídia/áudio/360°), **Python via `uv`** (pipeline, Whisper e `OpenTimelineIO`) e **DaVinci Resolve Free** (toques finais).

---

## 1. macOS (Apple Silicon / Intel)

Requer [Homebrew](https://brew.sh/).

### Instalar ferramentas de linha de comando
```bash
brew install node ffmpeg uv
```

### Instalar DaVinci Resolve Free
1. Baixe o **DaVinci Resolve** (versão gratuita, não o Studio) no [site oficial da Blackmagic Design](https://www.blackmagicdesign.com/products/davinciresolve).
2. Instale o `.dmg` normalmente em `/Applications`.

### (Opcional — Insta360)
- Baixe o **Insta360 Studio** (gratuito) em [insta360.com/download](https://www.insta360.com/download).

---

## 2. Windows 10 / 11

Execute no **PowerShell** (o `winget` já vem no Windows 10/11 atualizado):

### Instalar ferramentas de linha de comando
```powershell
winget install OpenJS.NodeJS.LTS
winget install Gyan.FFmpeg
winget install astral-sh.uv
```
> Feche e reabra o terminal depois da instalação para atualizar o `PATH`.

### Instalar DaVinci Resolve Free
1. Baixe o **DaVinci Resolve** (versão gratuita) no [site oficial da Blackmagic Design](https://www.blackmagicdesign.com/products/davinciresolve).
2. Extraia o `.zip` e execute o instalador.
   - *Requisito:* GPU dedicada com drivers atualizados (NVIDIA/AMD/Intel Arc) recomendada para playback suave.

### (Opcional — Insta360)
- Baixe o **Insta360 Studio** (gratuito) em [insta360.com/download](https://www.insta360.com/download).

---

## 3. Linux (Ubuntu / Debian)

### Instalar FFmpeg, Node.js (LTS) e `uv`
```bash
sudo apt update
sudo apt install -y ffmpeg curl

# Node.js LTS (via NodeSource — substitua 22.x pela LTS atual se necessário)
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs

# uv (gerenciador de Python e ambientes virtuais)
curl -LsSf https://astral.sh/uv/install.sh | sh
```
> Reabra o terminal (ou rode `source ~/.bashrc` / `source ~/.zshrc`) para `uv` entrar no `PATH`.

### Instalar editor visual
- **DaVinci Resolve Free:** Baixe o `.zip` de Linux no [site oficial da Blackmagic Design](https://www.blackmagicdesign.com/products/davinciresolve).
  - **Atenção (limitação no Linux Free):** O DaVinci Free no Linux **não decodifica H.264/H.265 nem áudio AAC** por questões de licença. Nesse cenário, os vídeos precisam ser convertidos pelo FFmpeg para **DNxHR/ProRes + áudio PCM** antes de importar. Além disso, o instalador oficial mira Rocky Linux / GPU NVIDIA/AMD dedicada (em Ubuntu pode precisar ajustar libs como `libapr1`/`libglib` ou usar o script `makeresolvedeb`).
- **Alternativa sem dor de cabeça no Linux:** [Kdenlive](https://kdenlive.org/) (`sudo apt install kdenlive` ou Flatpak) — open-source, lê H.264/AAC normalmente e importa timelines `OTIO`/MLT.

### (Opcional — Insta360 no Linux)
- Não existe **Insta360 Studio** oficial para Linux. Use o app mobile da Insta360 para exportar MP4 360° equiretangular, ou avalie o **Insta360 Desktop Media SDK** (suporta Ubuntu + CUDA).

---

## 4. Verificação (todos os sistemas)

Rode no terminal para confirmar que está tudo no `PATH`:

```bash
node -v        # esperado: v20+ ou v22+
npm -v
ffmpeg -version
uv --version
```

## 5. Próximos passos (depois do ambiente base)
1. Inicializar o ambiente Python do projeto com `uv` (fixando Python 3.12 + `opentimelineio`).
2. Inicializar o subprojeto **Remotion** (`npx create-video@latest`) e instalar as **Remotion Agent Skills** (`npx remotion skills add`).
3. Montar o primeiro teste ponta a ponta: vídeo de teste -> corte + animação Remotion -> `.otio` -> abrir no DaVinci Resolve Free.

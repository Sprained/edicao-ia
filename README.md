# Edição de Vídeo Assistida por IA

Pipeline local + Agent Skill para editar vídeos com ajuda de IA (Gemini, Claude, GPT) em **5 etapas com checkpoints humanos**:

1. **Ingest** — inspeciona 1 ou N vídeos em `projetos/<nome>/raw/` (`ffprobe`).
2. **Rough Cut** — transcreve localmente (`faster-whisper`), propõe cortes e gera preview rápido sem efeitos.
3. **Animações e Legendas** — consulta a biblioteca reutilizável no Remotion (`remotion/CATALOGO.md`), reaproveita ou cria animações novas com você.
4. **Montagem Final** — gera preview completo **e** timeline editável `.otio` + `.srt` para **DaVinci Resolve Free** (sem precisar de MCP nem licença Studio).
5. **Render, Backup e Limpeza** — exporta MP4 final (ou usa o export do DaVinci), arquiva o backup configurado e limpa temporários pesados.

## Como começar
1. **Configure o ambiente** (macOS, Windows ou Linux): veja [`docs/setup.md`](docs/setup.md).
2. **Inicialize o Python e o Remotion:**
   ```bash
   cd pipeline && uv sync
   cd ../remotion && npm install
   ```
3. **Edite seu primeiro vídeo:**
   - Jogue seus vídeos em `projetos/<nome-do-video>/raw/`.
   - Abra seu agente de IA (Claude Code, Antigravity/Gemini, Codex) nesta pasta e diga: *"bora editar o projeto `<nome-do-video>`"*.

## Documentação
- [`docs/setup.md`](docs/setup.md) — instalação em macOS, Windows e Linux
- [`docs/arquitetura.md`](docs/arquitetura.md) — stack, decisões e gotchas
- [`docs/fluxo-skill.md`](docs/fluxo-skill.md) — detalhamento dos 5 steps
- [`remotion/CATALOGO.md`](remotion/CATALOGO.md) — animações prontas para reutilizar
- [`skills/edicao-video/SKILL.md`](skills/edicao-video/SKILL.md) — definição da Agent Skill

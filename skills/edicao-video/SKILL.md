---
name: edicao-video
description: Conduz edição de vídeo assistida por IA em 5 etapas com aprovação humana (ingest, rough cut, animações reutilizáveis no Remotion, montagem final MP4/DaVinci .otio, backup e limpeza). Use quando o usuário quiser editar vídeos colocados em projetos/<nome>/raw/.
---

# Edição de Vídeo Assistida por IA

## Regras inegociáveis
1. **A decisão criativa é sempre humana.** Sugira, execute o braçal e apresente opções, mas nunca avance de etapa sem aprovação explícita.
2. **Um step de cada vez.** Respeite todos os checkpoints abaixo.
3. **Brutos são sagrados.** Nunca sobrescreva nem apague nada em `raw/` ou `projetos/` sem confirmação explícita após mostrar o inventário de tamanhos.
4. Todos os scripts Python rodam a partir de `pipeline/` com `uv run python scripts/<script>.py`.

---

## Step 1 — Ingest e Briefing
1. Confirme com a pessoa:
   - Nome do projeto (`projetos/<nome>/raw/` deve conter 1 ou N vídeos). Se os vídeos estiverem soltos direto em `projetos/<nome>/`, peça confirmação para movê-los para `projetos/<nome>/raw/`.
   - Objetivo do vídeo (formato `16:9` horizontal ou `9:16` vertical, público, ritmo) **ou** roteiro pronto.
   - Se a pessoa trouxe roteiro ou briefing, salve em `projetos/<nome>/briefing.md`.
2. Rode a inspeção de mídia:
   ```bash
   cd pipeline && uv run python scripts/inspect_media.py --projeto <nome>
   ```
3. Verifique o resultado (`work/manifest.json`):
   - Se algum arquivo tiver `needs_insta360_stitch: true` (`.insv`), avise que precisa exportar primeiro em **MP4 360° equiretangular** (ou já enquadrado em 2D) pelo app da Insta360 ou **Insta360 Studio** antes de seguir.
4. **Checkpoint 1:** Mostre o resumo dos arquivos detectados e confirme o entendimento do briefing/roteiro antes de transcrever e cortar.

---

## Step 2 — Rough Cut (Cortes e Junção, sem efeitos)
1. Transcreva os clipes com áudio:
   ```bash
   cd pipeline && uv run python scripts/transcribe.py --projeto <nome> --modelo small --idioma pt
   ```
   *(Ajuste `--modelo` ou `--idioma` se necessário.)*
2. Leia os JSONs em `projetos/<nome>/work/transcripts/` e cruze com o briefing/roteiro para planejar os cortes (removendo silêncios mortos, erros e takes repetidos). Se a pessoa pedir para cortar algo puramente visual (que não aparece na fala), inspecione frames do clipe para localizar o timestamp exato.
3. Crie `projetos/<nome>/work/edit_plan.json` **apenas com `cuts`** (`overlays: []`, `audio: { "normalize": true, "denoise": false }`):
   ```json
   {
     "projeto": "<nome>",
     "fps": 30,
     "width": 1920,
     "height": 1080,
     "audio": { "normalize": true, "denoise": false },
     "cuts": [
       { "id": "cut_01", "file": "clip1.mp4", "start_s": 0.5, "end_s": 12.4, "label": "Abertura" }
     ],
     "overlays": []
   }
   ```
4. Gere o preview rápido (sem efeitos):
   ```bash
   cd pipeline && uv run python scripts/render_rough_cut.py --projeto <nome>
   ```
5. **Checkpoint 2 (Obrigatório):**
   - Apresente uma lista legível dos cortes (o que entrou com resumo do texto falado e o que ficou fora) + o caminho de `projetos/<nome>/work/rough_cut_preview.mp4`.
   - Itere `edit_plan.json` + preview quantas vezes a pessoa pedir. **Só avance para o Step 3 após aprovação explícita dos cortes.**

---

## Step 3 — Efeitos, Animações, Legendas e Áudio
1. **Leia `remotion/CATALOGO.md` primeiro** para saber quais animações já existem prontas.
2. Pergunte à pessoa o que deseja adicionar:
   - Animações / textos entrando / títulos / overlays (em quais momentos do vídeo).
   - Legendas: `.srt` sincronizado (gerado automaticamente) **ou** legenda queimada via componente `Captions` do Remotion (`"from_srt": true` no `edit_plan.json`). Quando usar `Captions` (ou `.srt` final), passe um pente fino em `output/<nome>.srt` corrigindo termos técnicos/nomes próprios do Whisper antes de renderizar — o `build_final.py` preserva o `.srt` revisado.
   - Áudio: normalização de volume (`normalize: true`) e redução leve de ruído (`denoise: true/false`).
3. Para cada animação pedida:
   - **Existe no catálogo:** proponha reaproveitar a composição existente definindo apenas os parâmetros (`props`) e o timestamp `at_s` no vídeo cortado.
   - **Não existe no catálogo:**
     1. Faça perguntas criativas curtas (estilo, cores, posição, ritmo, duração).
     2. Consulte as Remotion Agent Skills em `remotion/.agents/skills/` para boas práticas.
     3. Crie o novo componente em `remotion/src/components/`, registre em `remotion/src/Root.tsx` (sem `backgroundColor` no `AbsoluteFill` para manter transparência).
     4. Peça para a pessoa validar visualmente no **Remotion Studio** (`cd remotion && npm run dev`).
     5. Após aprovado, **documente o novo componente em `remotion/CATALOGO.md`** para reuso em vídeos futuros.
4. Atualize `overlays` e `audio` em `projetos/<nome>/work/edit_plan.json`.
5. **Checkpoint 3 (Obrigatório):** Confirme com a pessoa a lista final de overlays, legendas e ajustes de áudio antes da montagem.

---

## Step 4 — Montagem e Revisão Final
1. Execute a montagem gerando **tanto** o preview final quanto o projeto editável `.otio` + `.srt`:
   ```bash
   cd pipeline && uv run python scripts/build_final.py --projeto <nome> --modo ambos --qualidade preview
   ```
2. **Checkpoint 4 (Obrigatório):** Entregue os caminhos para revisão:
   - Preview completo: `projetos/<nome>/work/final_preview.mp4`
   - Legenda sincronizada: `projetos/<nome>/output/<nome>.srt`
   - Projeto editável (DaVinci Resolve Free -> *Arquivo > Importar > Linha de Tempo...*): `projetos/<nome>/work/<nome>.otio`
3. Pergunte qual caminho seguir:
   - **Caminho A (aprovado direto):** renderizar o MP4 final em alta qualidade via FFmpeg.
   - **Caminho B (toques finais no editor):** pessoa faz color grading / ajustes no DaVinci Resolve e exporta o MP4 final para `projetos/<nome>/output/`.

---

## Step 5 — Render Final, Backup e Limpeza
1. Se **Caminho A**, gere o render final em alta qualidade reaproveitando os overlays já renderizados:
   ```bash
   cd pipeline && uv run python scripts/build_final.py --projeto <nome> --modo mp4 --qualidade final --skip-overlays
   ```
   *(Se Caminho B, aguarde a pessoa confirmar que já exportou o vídeo final para `output/`.)*
2. Liste o inventário em modo leitura (mostra tudo gerado fora do Remotion e se já existe `backup_config.json`):
   ```bash
   cd pipeline && uv run python scripts/cleanup.py --projeto <nome>
   ```
3. **Checkpoint 5 (Obrigatório):**
   - **Primeira vez (`backup_config.json` não existe):** mostre tudo o que foi gerado (exceto Remotion) com os tamanhos, pergunte qual pasta base usar (`--destino-base`), quais grupos salvar (`output`, `projeto`, `raw`) e se quer limpar `projetos/<nome>/` após o backup. Ao confirmar, rode com `--executar --salvar-config` para deixar salvo para os próximos vídeos.
   - **Próximas vezes (`backup_config.json` já existe):** mostre o resumo da config salva + o tamanho atual, peça confirmação rápida (ou se quer alterar algo dessa vez) e rode apenas:
     ```bash
     cd pipeline && uv run python scripts/cleanup.py --projeto <nome> --executar
     ```

# Fluxo da Skill de Edição Assistida por IA

## Princípio central
**A decisão criativa é sempre humana.** A IA executa o trabalho repetitivo e técnico, mas nunca avança de etapa sem aprovação explícita. Todo vídeo segue **5 steps com checkpoints**.

---

## Estrutura de pastas

Separamos o que é **ferramenta permanente** (versionada no Git) do que é **mídia efêmera de cada vídeo** (ignorada no Git para não pesar o repositório):

```text
edicao/
├── docs/                        # Arquitetura, setup e este fluxo
├── skills/                      # Skill principal do pipeline + Remotion Agent Skills
├── pipeline/                    # Scripts Python (uv): Whisper, FFmpeg, áudio, OpenTimelineIO
├── remotion/                    # Biblioteca reutilizável de animações (React/TS)
│   └── CATALOGO.md              # Lista legível das animações prontas (para IA e humanos)
├── projetos/                    # (ignorado no Git) vídeos em andamento
│   └── <nome-do-video>/
│       ├── raw/                 # 1 ou N vídeos brutos colocados pela pessoa
│       ├── work/                # Temporários: transcrições, previews, ProRes 4444, .otio
│       └── output/              # Render final (MP4) + legendas (.srt)
└── backups/                     # (ou pasta externa configurada) arquivo final de cada vídeo
```

> **Por que `remotion/CATALOGO.md` em Markdown (e não JSON)?**
> Porque além de a IA conseguir ler facilmente antes de sugerir animações, uma pessoa não-dev também consegue abrir e entender quais componentes já existem e o que pode ser personalizado.

---

## Os 5 Steps do Fluxo

### Step 1 — Ingest (Entrada e Briefing)
- **Humano faz:**
  - Coloca 1 ou N vídeos gravados em `projetos/<nome-do-video>/raw/`.
  - Informa o objetivo do vídeo (formato: horizontal `16:9` ou vertical `9:16`, tom, público) **ou** fornece um roteiro pronto.
- **IA faz:**
  - Inspeciona os arquivos com `ffprobe` (resolução, FPS, duração, áudio; identifica se há mídia 360°).
  - Confirma o entendimento do briefing/roteiro antes de cortar qualquer coisa.

---

### Step 2 — Rough Cut (Cortes e Junção, sem efeitos)
- **IA faz:**
  - Transcreve os vídeos localmente (Whisper com timestamps por palavra).
  - Detecta silêncios longos, erros/repetições de take e cruza com o roteiro/instrução.
  - Gera um **plano de cortes legível** (mostrando o que entrou e o que foi cortado) e renderiza um **MP4 de preview rápido** (baixa resolução/encode rápido, sem efeitos nem animações).
- **Checkpoint humano 1:**
  - A pessoa assiste ao preview rápido e lê/confere os cortes.
  - Pode pedir ajustes em linguagem natural (*"volta o take 2"*, *"tira de 0:18 a 0:24"*, *"troca a ordem das cenas"*).
  - Só avança quando os cortes estiverem **aprovados**.

---

### Step 3 — Efeitos, Animações, Legendas e Áudio
- **Humano diz** o que quer adicionar: textos entrando, títulos, overlays, gráficos animados, estilo de legenda, tratamento de áudio.
- **IA faz (consultando `remotion/CATALOGO.md`):**
  - **Se já existir animação compatível no catálogo:** sugere reaproveitar, combinando apenas os parâmetros (texto, cor, posição, momento no vídeo).
  - **Se NÃO existir no catálogo:** entra em modo descoberta criativa — pergunta referências, cores, ritmo, posição e estilo; cria o novo componente no Remotion; abre/indica o preview no **Remotion Studio** para validação; e, após aprovado, registra o novo componente no `remotion/CATALOGO.md` para reuso futuro.
  - Define também se haverá legenda (`.srt` padrão ou estilizada via Remotion) e limpeza/nivelamento de áudio via FFmpeg.
- **Checkpoint humano 2:**
  - Aprovação das animações (e eventuais componentes novos criados) antes da montagem final.

---

### Step 4 — Montagem & Revisão Final
- **IA faz:**
  - Renderiza os overlays aprovados do Remotion com fundo transparente (**ProRes 4444**).
  - Aplica o tratamento de áudio acordado (mantendo sempre os brutos em `raw/` intactos).
  - Gera **dois entregáveis**:
    1. **Preview final (MP4)** com cortes + áudio + animações + legendas compostos para revisão rápida.
    2. **Timeline editável (`.otio` + `.srt`)** pronta para importar no **DaVinci Resolve Free** (`File > Import Timeline`), com todas as tracks separadas.
- **Checkpoint humano 3:**
  - A pessoa revisa o vídeo completo e escolhe o caminho de finalização:
    - **Caminho A (aprovado direto):** seguir para render final via FFmpeg.
    - **Caminho B (toques finais no editor):** abrir o `.otio` no DaVinci Resolve Free para color grading ou ajustes finos e exportar de lá.

---

### Step 5 — Render Final, Backup e Limpeza
- **Render Final:**
  - **Caminho A:** FFmpeg gera o MP4 final em alta qualidade em `projetos/<nome-do-video>/output/`.
  - **Caminho B:** Pessoa exporta o MP4 final pelo DaVinci Resolve (salvando em `output/`).
- **Backup e Limpeza (sempre com confirmação antes de apagar):**
  - A IA lista o tamanho de cada item (`raw/`, `work/`, `output/`, `.otio`, roteiro) e combina com a pessoa o que mover para `backups/<nome-do-video>/` (padrão sugerido: **MP4 final + `.otio` + `.srt` + roteiro/briefing**; vídeos brutos opcional).
  - Somente após confirmação explícita, move o backup e apaga temporários pesados (ProRes 4444 intermediários, previews, caches) para manter o disco limpo para o próximo vídeo.

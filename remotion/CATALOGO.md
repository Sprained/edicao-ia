# Catálogo de Animações (Remotion)

Lista de componentes prontos para reutilizar nos vídeos. Antes de criar uma animação do zero, consulte esta lista para ver se alguma já atende ajustando apenas os parâmetros.

---

## `LowerThird`
Tarja de identificação / tópico que desliza da esquerda com entrada e saída suaves (fundo transparente).

- **Resolução:** automática via `orientacao` (`"horizontal"` = `1920x1080`, `"vertical"` = `1080x1920`) @ `30 fps`
- **Duração padrão:** `3s` (`90` frames)
- **Quando usar:** apresentar quem está falando, marcar mudança de assunto ou destacar um ponto rápido.
- **Parâmetros (`--props`):**
  - `titulo` *(obrigatório)*: texto principal em destaque.
  - `subtitulo` *(opcional)*: linha secundária menor abaixo do título.
  - `corDestaque` *(obrigatório, hex)*: cor da barra lateral (ex.: `#38BDF8`).
  - `orientacao` *(opcional, `"horizontal"` | `"vertical"`)*: ajusta resolução e margens.
  - `posicao` *(opcional, `"topo"` | `"baixo"`)*: padrão `"topo"` no vertical e `"baixo"` no horizontal.

---

## `InfoCard`
Card explicativo com badge opcional, título, 1–2 frases de descrição e barra de progresso de leitura na base (fundo transparente).

- **Resolução:** automática via `orientacao` (`"horizontal"` = `1920x1080`, `"vertical"` = `1080x1920`) @ `30 fps`
- **Duração padrão:** `6s` (`180` frames)
- **Quando usar:** explicar rapidamente um termo, ferramenta ou produto citado no vídeo (ex.: EcoFlow, Dep Watch, conceito técnico).
- **Parâmetros (`--props`):**
  - `badge` *(opcional)*: etiqueta curta acima do título (ex.: `"⚡ O que é isso?"`).
  - `titulo` *(obrigatório)*: nome do conceito/produto.
  - `descricao` *(obrigatório)*: explicação curta (1–2 frases).
  - `corDestaque` *(obrigatório, hex)*: cor da borda, badge e barra de progresso (ex.: `#38BDF8`).
  - `orientacao` *(opcional, `"horizontal"` | `"vertical"`)*: padrão `"vertical"`.
  - `posicao` *(opcional, `"topo"` | `"baixo"`)*: padrão `"topo"` no vertical e `"baixo"` no horizontal.

---

## `Captions`
Trilha de legendas estilizadas na zona inferior segura (fundo transparente), lendo os blocos sincronizados do `.srt` do projeto.

- **Resolução e duração:** calculadas automaticamente a partir de `orientacao` e do último timestamp em `items` @ `30 fps`
- **Quando usar:** quando a pessoa quiser legenda queimada/desenhada no vídeo (e como track transparente separada no DaVinci).
- **Parâmetros (`--props`):**
  - `items` *(obrigatório — preenchido automaticamente com `"from_srt": true` no `edit_plan.json`)*: lista de `{ start_s, end_s, text }`.
  - `corDestaque` *(obrigatório, hex)*: cor da linha inferior de destaque (ex.: `#38BDF8`).
  - `orientacao` *(opcional, `"horizontal"` | `"vertical"`)*: padrão `"vertical"`.

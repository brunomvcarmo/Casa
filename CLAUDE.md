# Casa — instruções para o Claude

App da família: lista de compras e jantares de fim de semana. Site: **https://brunomvcarmo.github.io/Casa/** (GitHub Pages deste repositório, ramo `main`, pasta raiz).
Fala sempre em **português de Portugal** e de forma simples: o utilizador não é programador e usa muito o telemóvel.

## Como funciona
- `index.html` — a app toda (HTML + CSS + JS, sem bibliotecas). **Barra de baixo** (`#tabs`) com dois separadores: **Compras** e **Jantares** (`aba`, guardada em `compras-aba`). Nas Compras, dois separadores no topo (`#seg`, `vista` em `compras-vista`):
  - **Pedir** (`#vPedir`): o formulário de adicionar (no cabeçalho vermelho), "Já pedido" (`#pl`, o que está na lista, o mais recente primeiro, com lápis para editar) e "Pedir outra vez" (`#hl`, comprado recentemente, um toque volta à lista).
  - **Falta comprar** (`#vFalta`): filtro "Vou ao:", lista por secções; toca-se nos artigos (ficam "no carrinho", riscados) e carrega-se em **Já comprei** (barra `#bar`, só nesta vista): saem da lista.
  - Números: o separador Compras e o "Falta comprar" mostram quantos artigos faltam (`#nFalta`, `#bFalta`).
- **Jantares** (`#vJantar`, `renderJantar`): o Bruno e a Carolina (`JANTAM`) dizem se jantam em casa na sexta e no sábado — este fim de semana e o seguinte (`fins()`: a próxima sexta/sábado que ainda não passou; ao sábado, o de hoje e a sexta de ontem). Cada um só responde por si (botões "Janto em casa"/"Não janto"; tocar outra vez no mesmo tira a resposta); a Mãe e o Pai só veem. Cada dia tem um resumo (`resumoDia`), também no topo. Ponto vermelho no separador (`#nJantar`) quando o perfil escolhido (Bruno/Carolina) ainda não respondeu a este fim de semana. Guardado em `compras/familia/jantares/<AAAA-MM-DD>/<nome>` = {r: 'sim'|'nao', u}; sem resposta = não existe.
- **Dados no Firebase Realtime Database da Fora da Caixa** (o mesmo `DB` do `brunomvcarmo/foradacaixa`), só no caminho `compras/familia/itens/<id>` = {name, qty, note, cat, loja, state: need|cart|bought, by, at, boughtAt, boughtBy, u}. `<id>` = nome sem acentos em minúsculas com hífens (`slug`), por isso o mesmo artigo nunca fica duas vezes. Não mexer em nada fora de `compras/`.
- **Ao vivo**: `EventSource` em `compras/familia` (itens e jantares juntos) (streaming REST: eventos `put`/`patch`/`keep-alive`), aplicados ao objeto `server` (`onStream`/`setDeep`). Ao voltar à app (`visibilitychange`/`focus`/`online`) religa logo (`wake`), porque o iPhone corta a ligação em segundo plano. Sem `EventSource` lê de 5 em 5 s (`poll`).
- **Gravar**: cada toque vai para a fila `outbox` (guardada no `localStorage` `compras-fila`; cada alteração = {p: caminho dentro de `compras/familia`, k: put|patch|del, d}; as antigas só com `id` passam a `itens/<id>`) e aparece logo no ecrã (`rebuild` = `server` + fila). `flush` grava por ordem (PUT/PATCH/DELETE `.json`) e tenta de novo de 8 em 8 s sem rede ("Sem rede — as tuas alterações gravam-se quando voltar").
- **Perfis** (fixos, `PERFIS` com nome e cor): Bruno, Carolina, Mãe e Pai. Na 1.ª vez a janela `#who` obriga a escolher um (não fecha sem perfil); depois muda-se no botão do topo (`#eu`). Fica só no telemóvel (`compras-nome`); o nome vai para `by` (quem pediu) e `boughtBy` (quem comprou) e aparece com a bolinha da cor do perfil (`avatar`). Nomes antigos que não sejam um perfil obrigam a escolher de novo. Não há contas nem códigos.
- **Loja preferida** (`LOJAS`: Mercadona, Pingo Doce, Lidl; `loja` = id ou '' para qualquer uma): escolhe-se nos botões "Onde:" ao adicionar (`#lj`, volta a "Qualquer" depois de cada artigo) ou no editar (`#elj`); aparece como etiqueta colorida no artigo. Filtro **"Vou ao:"** (`#fl`, guardado em `compras-filtro`, só neste telemóvel): mostra os artigos dessa loja e os sem preferência, e diz quantos ficaram escondidos (`#esc`).
- Secções do supermercado em `CATS` (ordem do percurso), palpite automático pelo nome (`guess`, palavras sem acentos; `PHR` para expressões).
- Nome da app no telemóvel: **Casa** (`manifest.webmanifest`, `apple-mobile-web-app-title`).
- Instalar: no Android aparece o botão "Instalar" (`beforeinstallprompt`); no iPhone uma dica para "Partilhar → Adicionar ao ecrã principal". `manifest.webmanifest`, ícones em `icones/` (`python3 scripts/icone.py`).
- `sw.js`: a app abre sem rede (tudo vai primeiro à rede, memória só sem rede). Se mudar a lógica, subir `CACHE`.

## Publicar
- **Antes de cada publicação: `python3 scripts/versao.py`** (escreve `versao.txt` e `APP_VER`; os telemóveis com a app aberta recarregam sozinhos, nunca com uma janela aberta ou a meio de escrever).
- Commit no `main` e `git push` (o site atualiza em 1-2 minutos).

## Testar sem Firebase
`window.__DB = 'http://127.0.0.1:8767'` antes de a página carregar, com um servidor que imite a API REST (GET/PUT/PATCH/DELETE em `/caminho.json`, com CORS, e GET com `Accept: text/event-stream` a mandar `event: put` / `event: patch`). `?nosw` no endereço não instala o service worker.

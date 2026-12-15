# Lista de compras — instruções para o Claude

App da família para a lista de compras. Site: **https://brunomvcarmo.github.io/Casa/** (GitHub Pages deste repositório, ramo `main`, pasta raiz).
Fala sempre em **português de Portugal** e de forma simples: o utilizador não é programador e usa muito o telemóvel.

## Como funciona
- `index.html` — a app toda (HTML + CSS + JS, sem bibliotecas). Cada pessoa adiciona o que falta; quem vai ao supermercado toca nos artigos (ficam "no carrinho", riscados) e carrega em **Já comprei**: saem da lista e vão para "Comprado recentemente" (de onde voltam com "Voltar à lista").
- **Dados no Firebase Realtime Database da Fora da Caixa** (o mesmo `DB` do `brunomvcarmo/foradacaixa`), só no caminho `compras/familia/itens/<id>` = {name, qty, note, cat, loja, state: need|cart|bought, by, at, boughtAt, boughtBy, u}. `<id>` = nome sem acentos em minúsculas com hífens (`slug`), por isso o mesmo artigo nunca fica duas vezes. Não mexer em nada fora de `compras/`.
- **Ao vivo**: `EventSource` no endereço do Firebase (streaming REST: eventos `put`/`patch`/`keep-alive`), aplicados ao objeto `server` (`onStream`/`setDeep`). Ao voltar à app (`visibilitychange`/`focus`/`online`) religa logo (`wake`), porque o iPhone corta a ligação em segundo plano. Sem `EventSource` lê de 5 em 5 s (`poll`).
- **Gravar**: cada toque vai para a fila `outbox` (guardada no `localStorage` `compras-fila`) e aparece logo no ecrã (`rebuild` = `server` + fila). `flush` grava por ordem (PUT/PATCH/DELETE `.json`) e tenta de novo de 8 em 8 s sem rede ("Sem rede — as tuas alterações gravam-se quando voltar").
- **Perfis** (fixos, `PERFIS` com nome e cor): Bruno, Carolina, Mãe e Pai. Na 1.ª vez a janela `#who` obriga a escolher um (não fecha sem perfil); depois muda-se no botão do topo (`#eu`). Fica só no telemóvel (`compras-nome`); o nome vai para `by` (quem pediu) e `boughtBy` (quem comprou) e aparece com a bolinha da cor do perfil (`avatar`). Nomes antigos que não sejam um perfil obrigam a escolher de novo. Não há contas nem códigos.
- **Loja preferida** (`LOJAS`: Mercadona, Pingo Doce, Lidl; `loja` = id ou '' para qualquer uma): escolhe-se nos botões "Onde:" ao adicionar (`#lj`, volta a "Qualquer" depois de cada artigo) ou no editar (`#elj`); aparece como etiqueta colorida no artigo. Filtro **"Vou ao:"** (`#fl`, guardado em `compras-filtro`, só neste telemóvel): mostra os artigos dessa loja e os sem preferência, e diz quantos ficaram escondidos (`#esc`).
- Secções do supermercado em `CATS` (ordem do percurso), palpite automático pelo nome (`guess`, palavras sem acentos; `PHR` para expressões).
- Instalar: no Android aparece o botão "Instalar" (`beforeinstallprompt`); no iPhone uma dica para "Partilhar → Adicionar ao ecrã principal". `manifest.webmanifest`, ícones em `icones/` (`python3 scripts/icone.py`).
- `sw.js`: a app abre sem rede (tudo vai primeiro à rede, memória só sem rede). Se mudar a lógica, subir `CACHE`.

## Publicar
- **Antes de cada publicação: `python3 scripts/versao.py`** (escreve `versao.txt` e `APP_VER`; os telemóveis com a app aberta recarregam sozinhos, nunca com uma janela aberta ou a meio de escrever).
- Commit no `main` e `git push` (o site atualiza em 1-2 minutos).

## Testar sem Firebase
`window.__DB = 'http://127.0.0.1:8767'` antes de a página carregar, com um servidor que imite a API REST (GET/PUT/PATCH/DELETE em `/caminho.json`, com CORS, e GET com `Accept: text/event-stream` a mandar `event: put` / `event: patch`). `?nosw` no endereço não instala o service worker.

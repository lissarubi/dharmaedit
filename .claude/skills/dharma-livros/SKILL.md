---
name: dharma-livros
description: Traduz livros em PDF para o português do Brasil, do mandarim ou do inglês, copiando o texto do PDF ou usando OCR. Traduz com Qwen3.5 9B no computador e revisa com o Claude quando o usuário pede. Livro em mandarim vira Markdown e um PDF diagramado, com capa, sumário e frases do sutra em destaque; livro em inglês vira uma réplica do original, com as mesmas páginas, imagens, cores e fontes parecidas. Use sempre que o usuário pedir para traduzir um livro, sutra, comentário ou PDF em chinês, mandarim ou inglês, traduzir vários livros de uma pasta ou de um site, fazer OCR de um livro, ou corrigir e diagramar uma tradução já feita.
---

# Dharma Livros

O objetivo é que quem lê só português receba o que o autor escreveu. Dúvida se marca, não se inventa.

## Os dois caminhos

| | Mandarim | Inglês |
|---|---|---|
| Leitura | `ler_zh.py`, colunas verticais ou linhas | `ler_en.py`, com posição, fonte e cor |
| Resultado | Livro novo, no modelo da skill | O próprio PDF, com o texto trocado |
| PDF | `pdf_zh.py`, modelo em Typst | `pdf_en.py` |

O usuário chama o modelo do mandarim de "modelo do latex". Ele é feito em Typst.

## Pasta de saída

Para `livro.pdf`, ao lado dele:

```
livro-traducao/
├── Título-em-Português.pdf  PDF final, com o título em português (`titulo_pt`, sem o subtítulo)
├── livro-pt.md            texto em português
├── livro-bilingue.md      original e tradução, parágrafo a parágrafo
├── revisao-duvidas.md     o que precisa de conferência humana
├── ocr-duvidas.txt        linhas que o OCR leu com pouca confiança
└── .trabalho/             dados intermediários
```

Livros baixados ficam em `livros/<nome>/`, fora do repositório. O PDF original nunca é alterado.

## Fluxo

A partir da raiz, `S` é `.claude/skills/dharma-livros/scripts` e:

```bash
U="uv run --no-project --python 3.12 --with pymupdf --with rapidocr --with onnxruntime --with opencv-python-headless --with opencc-python-reimplemented --with typst --with pyphen --with fonttools python"
```

1. **Inspecionar**: `$U S/inspecionar.py LIVRO`. Mostra idioma, fontes e a leitura sugerida. Depois preencher `.trabalho/livro.json`: `titulo_original`, `titulo_pt`, `autor` e `contexto` (uma ou duas frases, em inglês para livro em inglês). Para saber isso, ler só as primeiras páginas.
2. **Ler**: `$U S/ler_zh.py LIVRO` ou `$U S/ler_en.py LIVRO`. `--leitura auto` copia os caracteres quando o PDF tem texto bom e usa OCR quando não tem. `--leitura texto` e `--leitura ocr` forçam. Olhar a imagem de duas ou três páginas e comparar com o texto.
3. **Traduzir o rascunho**, em segundo plano: `$U S/traduzir.py LIVRO`. Antes, testar uns 8 blocos com `--ids`. Termos próprios do livro vão em `.trabalho/glossario.txt`, no formato `original=português`.
4. **Conferir**: `$U S/conferir.py LIVRO`. Lista blocos sem tradução, sobras do original, etiquetas e colchetes errados.
5. **Montar** a versão de rascunho, com os comandos do passo 7.
6. **Parar e avisar o usuário.** Informar o tempo gasto e o custo da revisão, com `$U S/lotes.py LIVRO --estimar`.
7. **Revisar, só quando o usuário pedir**, e montar de novo:
   - `$U S/lotes.py LIVRO` divide o livro.
   - Um agente `revisor-livro` por lote, com `model: sonnet`, informando a pasta `.trabalho`, o número do lote, o título, o autor e o comando `$U S/conferir.py LIVRO --lote N`.
   - No inglês, com a revisão gravada: `$U S/pali.py LIVRO` se o PDF usar fonte antiga de páli (taõhà, Saüsàra), depois `$U S/aspas.py LIVRO`, que troca as aspas retas do rascunho pelas curvas. Procurar também citações repetidas em lotes diferentes e igualar.
   - Nota de rodapé desta edição: em `ajustes.json`, `"notas": {"ID": ["trecho exato", "Nota desta edição: ..."]}`. Entra um † depois do trecho e a nota no pé da página. Preferir uma linha; um terceiro valor opcional força a página.
   - O agente pode ser impedido de gravar na pasta do projeto. Nesse caso ele deixa o JSON em outro lugar: conferir numa cópia temporária e copiar para `.trabalho/revisao/`. O usuário autorizou isso em 2026-12-30.
   - Juntar os termos que os lotes traduziram de modos diferentes e unificar em `.trabalho/ajustes.json`.
   - `$U S/montar_md.py LIVRO` e `$U S/pdf_zh.py LIVRO` ou `$U S/pdf_en.py LIVRO`.
   - Olhar imagens de várias páginas antes de entregar.
   - Segunda passada, se o usuário quiser: `$U S/lotes.py LIVRO --segunda`. Os lotes novos começam em 901.

Se o agente não estiver disponível na sessão, usar um agente geral com o modelo `sonnet` e mandar seguir `.claude/agents/revisor-livro.md`.

### Vários livros

Fazer os passos 1 e 2 em cada um e depois rodar, em segundo plano, `$U S/fila.py PASTA`. A fila vai do menor para o maior, retoma de onde parou e já monta o PDF de rascunho dos livros em inglês. `--estado` mostra quanto falta. `--so NOME` limita a alguns livros.

## Decisões do usuário

- **Só o Qwen3.5 9B local traduz o rascunho.** Nenhum tradutor online, nem como reserva. Sem o modelo, oferecer a instalação da `dharma-legendas`.
- **A revisão é com o Claude Sonnet e só quando o usuário pedir.** Terminar o rascunho e esperar.
- **O Qwen não revisa o mandarim.** O usuário testou a ideia e descartou.
- **Nomes de Budas em sânscrito.** Na explicação, a primeira menção traz o chinês e o sentido. Lista em `references/nomes-budas.md`.
- **Economia de tokens.** Não ler o livro, os lotes nem o rascunho na conversa principal: isso é trabalho dos scripts e do revisor.
- **Atribuição.** O ensinamento é do autor e da linhagem que o próprio livro informa. Não atribuir ao mestre Renshan, que é o mestre dos vídeos do projeto, nem à Fo Guang Shan.

- **Obras citadas**: título em português só quando há edição gratuita, de instituição, templo, grupo de tradutores ou periódico; autopublicação não conta. Sem isso, fica em inglês. Pesquisar os títulos de cada livro novo e passar a regra ao revisor.
- **Convenções de termos** (Tathagata, nível, Guanyin no feminino, praticar os preceitos, monja): ler `references/licoes.md` antes de escrever as regras dos revisores.

## Tradutor

- Usa perto de 9 GB de memória. O script confere antes de abrir e para se faltar: pedir ao usuário para fechar programas, sem fechar nada por conta própria.
- Não rodar junto com o OCR de livro grande nem com a `dharma-legendas`.
- Tempo: cerca de 1 hora para cada 70 mil caracteres em inglês; 90 mil caracteres em mandarim levam perto de 5,5 horas.
- A tradução é salva a cada bloco. Interromper e rodar de novo continua de onde parou, mesmo depois de reler o livro.

## livro.json

| Campo | Uso |
|---|---|
| `titulo_pt`, `subtitulo_pt`, `titulo_original`, `autor` | Capa, metadados e contexto do tradutor |
| `contexto` | Assunto do livro, para o tradutor |
| `fontes` | Troca de fonte: `{"FairfieldLH-Light": "EB Garamond"}`. Aceita fonte instalada ou do Google Fonts |
| `letras` | Letras com código privado: `{"\ue00b": "B"}`. `"A\|Th"` escolhe pela palavra |
| `creditos_en` | Crédito da tradução para o inglês, pelo texto original: `{"Translated by J.C. Cleary": "Traduzido do mandarim para o inglês por J. C. Cleary"}` |
| `paginas_originais` | Páginas que ficam como no original no PDF, como capa escaneada: `[1, 114]` |
| `marcadores` | Tradução dos marcadores do PDF que não batem com um título |
| `nota_rosto`, `creditos`, `como_ler`, `titulos_curtos` | Só no mandarim: folha de rosto, créditos (`[["Edição", "1941"]]`), legenda de leitura e cabeçalhos longos |

## Crédito da tradução para o inglês

Por decisão do usuário, todo livro em inglês que já é uma tradução avisa, na linha do crédito, de que língua ela veio: “Traduzido do mandarim para o inglês por…”. Assim o leitor não confunde com a tradução para o português. Preencher `creditos_en` depois da leitura e antes da fila. Confirmar a língua de origem no próprio livro (prefácio, página de créditos): há livro que veio do vietnamita. Livro escrito em inglês não leva o aviso.

## Ajustes finais

O usuário pode corrigir direto no `livro-bilingue.md`. O `montar_md.py` sobrescreve esse arquivo: antes de rodar, guardar uma cópia em `.trabalho/`, comparar com o texto gerado e passar as mudanças para `ajustes.json`. Se a mudança cair numa frase dividida em dois blocos, acertar também o vizinho e contar ao usuário.

`.trabalho/ajustes.json` vale por cima da revisão:

```json
{"pt": {"12": "texto final do bloco"},
 "tipo": {"30": "secao"},
 "global": [["termo antigo", "termo novo"]],
 "resolvidas": [45],
 "duvidas": [{"id": 50, "motivo": "conferir a citação"}]}
```

No mandarim, `tipo` define a estrutura: `capitulo`, `secao`, `sutra`, `sentido` (解), `explicacao` (釋), `texto`, `verso`, `cont` e `omitir`. O leitor não reconhece capítulos: o revisor marca, ou eles entram aqui.

## Réplica do inglês

- Imagens, desenhos, números de página e links ficam. Só o texto traduzido é trocado.
- Fonte: a do próprio PDF quando tem acentos; senão a mesma família instalada ou no Google Fonts; senão uma parecida. O script informa a troca.
- O corpo do texto diminui por igual, até 86%. Trechos que ainda não couberem são listados: encurtar a tradução deles em `ajustes.json`.
- Texto que faz parte de imagem, como em capas, continua em inglês. Avisar o usuário.
- Páginas escaneadas: o texto novo entra sobre um fundo da cor do papel. Negrito e itálico do original se perdem.
- `--paginas 1-12` gera uma prévia rápida.

## Entrega

Informar o caminho dos arquivos, o que foi conferido e as dúvidas. Dizer se é rascunho sem revisão. Tradução de livro com direitos autorais é para estudo próprio: antes de distribuir, lembrar o usuário de pedir autorização.

**A revisão orienta as próximas traduções, por decisão do usuário.** Depois de cada livro revisado, comparar rascunho e revisão, levar os termos recorrentes para o glossário e os vícios de estilo para `SISTEMA`, em `traduzir.py`. A fila só usa as mudanças no livro seguinte. Correção que se repetir vira termo em `references/glossario-zh.txt` ou `glossario-en.txt`. Números e lições do primeiro livro: `references/licoes.md`.

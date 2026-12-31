# Documentação do Dharmaedit

Atualizada em 2026-12-31. Este documento serve a pessoas e a agentes de IA. Para começar a usar, leia o [README](../README.md).

## Índice

1. [Resumo](#1-resumo)
2. [Regras que não podem ser quebradas](#2-regras-que-não-podem-ser-quebradas)
3. [Onde fica cada coisa](#3-onde-fica-cada-coisa)
4. [Como funciona](#4-como-funciona)
5. [Comandos](#5-comandos)
6. [Formatos de arquivo](#6-formatos-de-arquivo)
7. [Seleção dos cortes](#7-seleção-dos-cortes)
8. [Enquadramento](#8-enquadramento)
9. [Silêncios e áudio](#9-silêncios-e-áudio)
10. [Legenda](#10-legenda)
11. [Contexto budista](#11-contexto-budista)
12. [Publicação nas redes](#12-publicação-nas-redes)
13. [Privacidade e autorizações](#13-privacidade-e-autorizações)
14. [Como a skill aprende](#14-como-a-skill-aprende)
15. [Hardware e desempenho](#15-hardware-e-desempenho)
16. [Testes realizados](#16-testes-realizados)
17. [Limitações](#17-limitações)
18. [Solução de problemas](#18-solução-de-problemas)
19. [Decisões do projeto](#19-decisões-do-projeto)
20. [Manutenção](#20-manutenção)
21. [Glossário](#21-glossário)
22. [Legendas de vídeos em mandarim](#22-legendas-de-vídeos-em-mandarim)
23. [Instalação e bibliotecas](#23-instalação-e-bibliotecas)
24. [Tradução de livros](#24-tradução-de-livros)

As seções 1 a 3 e 23 valem para as duas skills. As seções 4 a 21 tratam da `dharma-cortes`, salvo indicação. A `dharma-legendas` está na seção 22 e a `dharma-livros`, na 24.

## 1. Resumo

O projeto tem três skills do Claude Code, com o mesmo objetivo: difundir o Dharma em português e aproximar pessoas do nianfo. A tabela compara as duas de vídeo; a `dharma-livros`, de livros em PDF, está na seção 24.

| Campo | `dharma-cortes` | `dharma-legendas` |
|---|---|---|
| Problema | Sessões longas não circulam nas redes | Palestras em mandarim não são entendidas por quem lê português |
| Entrada | Gravação do Zoom em 16:9, em português | Vídeo horizontal em mandarim, com legenda chinesa embaixo |
| Saída | Cortes em 1080x1920 e um texto por corte; 10 por padrão | Vídeo inteiro legendado, transcrição e tradução |
| Papel do Claude | Selecionar, corrigir termos, escrever os textos e conferir | Revisar mandarim e tradução, e conferir |
| Papel dos scripts | Transcrever, detectar rosto, cortar, legendar e renderizar | Transcrever, traduzir o rascunho, sincronizar e renderizar |
| Modelos locais | Whisper e YuNet | Qwen3-ASR, alinhador, Qwen3.5 9B e YuNet; Whisper de reserva |
| Aprovação | Lista de cortes | Prévia de 3 minutos |
| Detalhes | Seções 4 a 20 | Seção 22 |

Linguagem: Python 3.12 e ffmpeg. O vídeo é processado localmente. O Claude lê o texto das transcrições e traduções e as imagens de conferência.

### O que as skills compartilham

| Recurso | Uso |
|---|---|
| `dharma-cortes/scripts/audio.py` | Extrair e ler o áudio (`extrair`, `ler_audio`) |
| `dharma-cortes/scripts/comum.py` | Dados do vídeo, pasta de modelos, execução de programas, CUDA |
| `dharma-cortes/scripts/legenda.py` | Fonte, formato de tempo e palavras que não devem terminar uma linha |
| `.venv/` | Ambiente Python principal |
| `modelos/` | Detector de rosto e Whisper |

A dependência tem uma só direção: a `dharma-legendas` usa scripts da `dharma-cortes`, e não o contrário. **Mudanças nesses três arquivos afetam as duas skills** e pedem teste em ambas. A `dharma-legendas` não funciona se a pasta `dharma-cortes` for removida.

Princípio central: **alcance serve ao Dharma**. Um corte popular que distorce o ensinamento é um corte ruim, e uma legenda bonita que muda o sentido é uma legenda ruim.

## 2. Regras que não podem ser quebradas

**Conteúdo**

1. Nas gravações do Zoom, não atribuir as falas ao mestre Renshan: quem fala é um aprendiz dele. Nos vídeos do canal @MasterRenshan, quem fala é o próprio mestre.
2. Não incluir recitação. Mencionar ou explicar o nianfo durante a fala é permitido.
3. Não incluir voz, imagem, nome ou relato de participantes.
4. Não corrigir a doutrina: sinalizar para revisão humana.
5. Não inventar citações de sutras ou mestres.
6. Não incluir link de convite nos posts.
7. Não montar falas distantes para formar uma afirmação que a pessoa não fez.
8. Não usar IA para reconstruir o rosto.

**Trabalho no projeto**

1. Responder em português do Brasil.
2. Não escrever comentários dentro do código.
3. Fazer commit e push somente quando o usuário pedir.
4. Não sobrescrever cortes prontos sem intenção: usar `--refazer`.
5. Não renderizar antes de o usuário aprovar a lista de cortes ou, nas legendas, a prévia.
6. Nos livros, não iniciar a revisão com o Claude sem o usuário pedir.

**Ordem em caso de conflito:** pedido atual do usuário; fidelidade ao Dharma e consentimento; `aprendizados.md`; demais referências.

## 3. Onde fica cada coisa

```text
dharmaedit/
├── README.md
├── docs/DOCUMENTACAO.md
├── LICENSE                           GNU GPL v3
├── exemplo/                          cortes de teste, fora do git
├── modelos/                          Whisper, Qwen e detector de rosto, fora do git
├── .venv/                            ambiente Python, fora do git
├── .venv-qwen/                       ambiente do alinhador do Qwen, fora do git
├── videos/                           vídeos baixados e legendas, fora do git
├── livros/                           PDFs e traduções, fora do git
└── .claude/
    ├── agents/                       revisor-dharma e revisor-livro
    └── skills/
        ├── dharma-cortes/            cortes verticais do Zoom
        ├── dharma-legendas/          legendas de vídeos em mandarim
        └── dharma-livros/            tradução de livros em PDF
```

Cada skill tem `SKILL.md` (instruções), `references/` (conhecimento) e `scripts/` (processamento). As tabelas abaixo são da `dharma-cortes`.

| Referência | Conteúdo | Quando é lida |
|---|---|---|
| `selecao.md` | Filtros, notas e montagem | Antes de selecionar |
| `dharma.md` | Fundamentos, divergências, glossário, ética | Antes de selecionar |
| `mestre-renshan.md` | Biografia e síntese dos ensinamentos | Antes de selecionar |
| `aprendizados.md` | Preferências e desempenho | Antes de selecionar |
| `plataformas.md` | Limites, zona segura, títulos, fontes | Antes de escrever os textos |
| `voz.md` | Tom, temas, convites, hashtags | Antes de escrever os textos |
| `gravacao.md` | Guia do Zoom | Ao preparar uma gravação |
| `glossario.txt` | Termos enviados ao Whisper | Lido por `transcrever.py` |

| Script | Responsabilidade |
|---|---|
| `transcrever.py` | Extrai o áudio e transcreve com tempo por palavra |
| `cortar.py` | Coordena cada corte e escreve os arquivos finais |
| `audio.py` | Voz, pausas, emendas e volume |
| `rosto.py` | Rosto, quadro da galeria, câmera e imagem vertical |
| `legenda.py` | Correções, blocos e arquivo ASS |
| `comum.py` | Caminhos, dados do vídeo, codificador e utilitários |

## 4. Como funciona

```text
vídeo → transcrição → seleção → lista → APROVAÇÃO → cortes.json → renderização → conferência → entrega
        script        Claude    Claude  usuário     Claude        script         Claude        Claude
```

1. **Transcrição.** O áudio é extraído inteiro para `audio.wav` e transcrito.
2. **Seleção.** O Claude lê toda a transcrição e aplica os critérios.
3. **Aprovação.** O Claude mostra a lista com origem, tema, minutagem, duração, motivo, nota e avisos, além de reservas. O usuário aprova ou muda. Nada é renderizado antes disso.
4. **Plano.** O Claude escreve a lista aprovada em `cortes.json`.
5. **Primeiro corte.** Um corte é renderizado e conferido antes dos demais.
6. **Renderização.** Para cada corte, o script ajusta as bordas às palavras, encurta pausas, encontra o rosto, calcula a câmera, gera a legenda e codifica o vídeo.
7. **Conferência.** O Claude olha quadros do início, do meio e do fim e lê os avisos.
8. **Revisão humana.** O usuário assiste e aprova antes de publicar.

## 5. Comandos

Normalmente o Claude executa os comandos. Para uso manual, a partir da raiz:

```bash
.venv/bin/python .claude/skills/dharma-cortes/scripts/transcrever.py VIDEO
.venv/bin/python .claude/skills/dharma-cortes/scripts/cortar.py VIDEO
```

| `transcrever.py` | Efeito |
|---|---|
| `--modelo NOME` | Escolhe outro modelo do Whisper |
| `--idioma pt` | Idioma da fala |
| `--dispositivo auto\|cuda\|cpu` | Força GPU ou CPU |
| `--refazer` | Substitui a transcrição existente |

| `cortar.py` | Efeito |
|---|---|
| `--plano ARQUIVO` | Usa outro plano |
| `--somente 1 3` | Processa apenas esses cortes |
| `--refazer` | Substitui cortes existentes |

`cortar.py` depende de `transcricao.json` e de `cortes.json`. A variável `DHARMA_CORTES_DIR` define outra raiz para a pasta `modelos/`.

## 6. Formatos de arquivo

### Pasta `.trabalho/`

| Arquivo | Conteúdo |
|---|---|
| `audio.wav` | Áudio inteiro, 48 kHz estéreo; cerca de 700 MB por hora |
| `transcricao.json` | Segmentos e palavras, com tempos |
| `transcricao.txt` | `[início-fim] texto`, para leitura |
| `cortes.json` | Plano escrito pelo Claude |
| `relatorio.json` | Medidas e avisos da última execução |
| `NN-titulo.ass` / `.wav` | Legenda e áudio do corte |
| `conferencia/NN-titulo.jpg` | Quadros do início, meio e fim |

### `transcricao.json`

```json
{"modelo": "large-v3-turbo", "duracao": 205.1, "segmentos": [
  {"i": 66.62, "f": 81.52, "texto": "...", "palavras": [{"t": "Dito", "i": 66.62, "f": 66.9, "p": 0.98}]}
]}
```

`i` é o início, `f` o fim, `t` o texto e `p` a probabilidade.

### `cortes.json`

```json
{"cortes": [{
  "id": 1,
  "titulo": "O que é nianfo?",
  "inicio": 612.4,
  "fim": 668.9,
  "descricao": "...",
  "tags": ["budismo", "TerraPura", "nianfo"],
  "nota": 86,
  "motivo": "...",
  "revisar": ["Citação a verificar"],
  "correcoes": {"nem fo": "nianfo"}
}]}
```

| Campo | Obrigatório | Significado |
|---|---|---|
| `id` | Sim | Número usado no nome do arquivo |
| `titulo` | Sim | Título sugerido e base do nome do arquivo |
| `inicio`, `fim` | Sim | Segundos no vídeo original |
| `descricao`, `tags`, `nota`, `motivo`, `revisar` | Não | Vão para o arquivo de texto |
| `correcoes` | Não | Troca palavras na legenda e na transcrição do corte |
| `preservar` | Não | Intervalos `[início, fim]` que não devem ser encurtados |
| `rosto` | Não | `[x, y]` aproximado do rosto certo |
| `quadro` | Não | `[x, y, largura, altura]` da pessoa, em pixels |

Mudar o título muda o nome do arquivo. Ao refazer com outro título, o corte antigo permanece na pasta.

### Texto de cada corte

Seções, nesta ordem: TÍTULO SUGERIDO, DESCRIÇÃO, TAGS, TRANSCRIÇÃO, ORIGEM, NOTA E MOTIVO, REVISAR ANTES DE PUBLICAR.

## 7. Seleção dos cortes

| Critério | Peso |
|---|---|
| Compreensão isolada | 25 |
| Abertura | 20 |
| Valor de Dharma | 20 |
| Ideia única | 15 |
| Fechamento | 10 |
| Humanidade | 10 |

**Descartar sempre:** ensinamento distorcido fora do contexto; relato ou voz de participante; recitação; promessa de cura; ataque a pessoas ou religiões; alegação de realização espiritual; ligação entre desejo de morrer e Terra Pura; avisos internos.

**Se faltarem bons trechos:** os fracos são entregues como `OPCIONAL`. Trechos reprovados nos filtros não entram, mesmo que a quantidade fique menor.

**Duração:** alvo de 30 a 90 s, teto de 175 s.

### Temas pedidos pelo usuário

Podem ser indicados no pedido inicial ou ao revisar a lista, e misturados com a seleção automática.

| Pedido | Resultado |
|---|---|
| Temas, sem outra instrução | Temas primeiro; o automático completa 10 |
| "Só sobre estes temas" | Sem seleção automática |
| "Além dos 10" | Temas somados aos 10 automáticos |
| Mais temas que o total | Todos os temas são atendidos |

- A busca é por sentido, feita pelo Claude na transcrição inteira.
- A lista mostra a origem de cada corte: `Pedido` ou `Automático`.
- Tema em vários momentos: o melhor entra, e os outros são citados com a minutagem.
- Tema não encontrado: a skill avisa, sem forçar um corte.
- Os filtros valem também para temas pedidos, mas uma nota baixa não os elimina.

Os pesos são um ponto de partida e ainda não foram calibrados com sessões reais.

## 8. Enquadramento

**Escolha da pessoa.** O detector YuNet analisa 6 quadros por segundo. Cada rosto recebe uma nota por presença, movimento e tamanho. Fotos de perfil perdem porque não se movem.

**Quadro da galeria.** O script procura as faixas escuras em volta da pessoa e limita o crop a essa área. Se não encontrar, usa a imagem inteira e avisa quando for o caso.

| Parâmetro | Valor |
|---|---|
| Altura desejada do rosto | 420 px |
| Ampliação desejada | Até 3x; pode passar disso se o quadro for muito pequeno |
| Altura mínima da imagem | 1300 px |
| Posição do rosto | Centro a 34% da altura, se houver espaço |
| Folga antes de mover a câmera | 5% da largura e da altura do crop |
| Suavização | Gaussiana, sigma de 0,55 s |
| Zoom | Constante em cada corte |

**Fundo escuro.** Se a pessoa estiver perto demais, a imagem não ocupa toda a altura: a parte de baixo vira um degradê escuro. Isso evita ampliar demais o rosto.

## 9. Silêncios e áudio

Uma pausa é um trecho com pouco volume ou sem voz, segundo três sinais: volume, detector Silero e tempos das palavras. O limiar se adapta a cada corte.

| Pausa original | Duração final |
|---|---|
| Menos de 0,45 s | Mantida |
| De 0,45 a 1 s | 0,35 s |
| Mais de 1 s, no meio da frase | 0,4 s |
| Mais de 1 s, no fim da frase | 0,6 s |
| Depois de pergunta ou de "Amituofo" | Até 1 s |

- Pausas restantes têm o volume reduzido para 40%, o que atenua respiros.
- Cada emenda tem transição de áudio de 12 ms.
- Volume final: -14 LUFS, com pico de -1,5 dBTP.

## 10. Legenda

| Parâmetro | Valor |
|---|---|
| Fonte | Montserrat em negrito |
| Tamanho | 80 no ASS, cerca de 66 px |
| Cores | Branco; palavra atual em `#FFD400` |
| Contorno | Preto, 6 px |
| Bloco | Até 6 palavras e 2 linhas |
| Largura máxima da linha | 640 px |
| Posição | 45 px abaixo do queixo, entre y=760 e y=1060 |
| Altura | Fixa em cada corte |

A quebra favorece pontuação e pausas, evita terminar em artigo ou preposição e tenta manter juntos nomes como "Terra Pura". Esse visual foi aprovado pelo usuário.

## 11. Contexto budista

- **Mestre:** Renshan (仁山法师), nascido em 1980 em Henan e ordenado em 1996 no templo Rulai, em Wujin, Jiangsu. Abade do templo Zhenning, em Zhejiang. Canal: [@MasterRenshan](https://www.youtube.com/@MasterRenshan). Existe um homônimo, 1887-1951.
- **Quem fala:** um aprendiz dele.
- **Grafias:** Dharma, Sangha, Amitabha, nianfo, Namo Amituofo.
- **Não atribuir à Fo Guang Shan:** a informação inicial foi corrigida pelo usuário.

Ideias centrais encontradas na palestra do mestre sobre os 48 votos, em paráfrase:

| Ideia | Cuidado no corte |
|---|---|
| O 18º voto é o coração do ensinamento | Explicar o que é o voto |
| Dez recitações sinceras bastam | Incluir que não se deve deixar para a hora da morte |
| Carma passado não impede o nascimento | Incluir que isso não autoriza fazer o mal |
| Fé e aspiração vêm primeiro | Não sugerir que a recitação é dispensável |
| Nianfo se pratica na vida diária | Bom tema para iniciantes |

A palestra foi lida em parte, em chinês. As escolas da Terra Pura divergem: ver `dharma.md` antes de considerar algo um erro.

## 12. Publicação nas redes

| Tema | Regra da skill |
|---|---|
| Formato | 9:16, 1080x1920, sem marca d'água |
| Título | 40 a 70 caracteres; o corte precisa cumprir o que ele promete |
| Descrição | Ideia, contexto, termo explicado, no máximo um convite, sem link |
| Hashtags | De 3 a 5 |
| "Nianfo" | Explicar sempre: é pouco conhecido em português |
| Zona segura | y de 288 a 1248 |
| Tom | Acolhedor e claro; sem medo, urgência ou promessa |

Plataformas consideradas: Instagram Reels, YouTube Shorts, TikTok, Facebook Reels e Kwai. Limites, fontes e pontos não confirmados estão em `plataformas.md`. A pesquisa deve ser revista a cada 90 dias.

O projeto **não publica** nas redes. A publicação é manual.

## 13. Privacidade e autorizações

- O aprendiz já autorizou o uso, conforme informado pelo usuário.
- Essa autorização não vale para participantes.
- Convicção religiosa é dado sensível na LGPD, art. 5º, II.
- A pasta `.trabalho/` contém a sessão inteira em áudio e texto. Não compartilhar e apagar quando não for mais necessária.
- Trechos de transcrição e nomes não devem ser usados em buscas na internet.

**Repositório público.** O `.gitignore` exclui vídeos, áudios, modelos, a pasta `videos/` e as pastas `*_cortes/` e `*-edicao/`. O arquivo `aprendizados.md` é versionado: não registrar nele nomes, relatos ou trechos de sessões.

Isto não é parecer jurídico.

## 14. Como a skill aprende

Skills não têm memória própria. O conhecimento fica em arquivos lidos a cada uso.

1. O usuário corrige algo ou conta o resultado de um post.
2. O Claude registra em `aprendizados.md`: data, motivo e como aplicar.
3. Um caso isolado é **indício**. Vira **regra** quando se repete ou quando o usuário decide.

## 15. Hardware e desempenho

| Etapa | Com NVIDIA | Sem NVIDIA |
|---|---|---|
| Whisper | `large-v3`, float16 | `large-v3-turbo`, int8, na CPU |
| Detecção de rosto | CPU | CPU |
| Montagem dos quadros | CPU | CPU |
| Codificação | `h264_nvenc` | `libx264` ou `libopenh264` |

O codificador é escolhido por teste, nessa ordem. GPUs AMD não aceleram a transcrição.

Medido em um Ryzen 5 5600G, sem GPU dedicada:

| Tarefa | Tempo |
|---|---|
| Transcrever 3min25 | 55 s |
| Gerar um corte de cerca de 33 s | 42 a 88 s |

Por proporção, 1 hora de vídeo levaria cerca de 16 minutos para transcrever. Isso é estimativa, não medição.

## 16. Testes realizados

Em 2026-12-27, com um vídeo público de webcam em português:

| Verificação | Resultado |
|---|---|
| Palavras da legenda encontradas ao retranscrever o corte | 75 de 76; a diferença era uma troca intencional |
| Desvio mediano entre legenda e fala | 0,02 s; 90% dos casos até 0,14 s; máximo de 1,03 s |
| Sincronismo de imagem | Quadro exato no ponto testado |
| Movimento da câmera | Até 1,8 px por quadro |
| Volume | -14,2 LUFS |
| Galeria simulada 2x2 | Pessoa e quadro corretos, três fotos ignoradas |
| Rostos de 60 a 600 px, em simulação | Crop sempre dentro da imagem |

## 17. Limitações

- Não testado com gravação real do Zoom nem com placa NVIDIA.
- O enquadramento é calculado uma vez por corte. Mudança de layout no meio do trecho não é tratada.
- A skill não reconhece automaticamente a voz de outras pessoas.
- Legenda já gravada no original não pode ser removida.
- Uma parede escura e uniforme pode ser confundida com a borda do quadro. Nesse caso, informar `quadro`.
- Os erros de transcrição previstos para termos budistas são hipóteses.
- O Whisper pode errar nomes e inventar texto em silêncios.

## 18. Solução de problemas

| Problema | O que fazer |
|---|---|
| Enquadrou a pessoa errada | Informar `rosto` no plano e refazer |
| Aparecem vizinhos ou nomes | Informar `quadro` e refazer |
| "Nenhum rosto encontrado" | Escolher outro trecho ou melhorar a luz na gravação |
| Palavra errada na legenda | Adicionar em `correcoes` e refazer |
| Ritmo apressado | Usar `preservar` nas pausas importantes |
| "Nenhum codificador H.264 funciona" | Instalar ffmpeg com `libx264` ou `libopenh264` |
| Há NVIDIA, mas aparece "CPU" | Conferir `nvidia-smi` e instalar `requirements-nvidia.txt` |
| Erro 429 ao baixar o modelo | Aguardar e tentar de novo |
| Imagem sem nitidez | Gravar em HD, com a pessoa fixada e sem galeria |
| Corte não foi refeito | Usar `--refazer --somente ID` |

## 19. Decisões do projeto

| Decisão | Motivo |
|---|---|
| Claude seleciona e scripts processam | Julgamento e tarefas repetíveis têm necessidades diferentes |
| Base de conhecimento em arquivos | É legível, editável e cresce com o uso |
| Movimento em vez do primeiro rosto | Fotos na galeria também têm rosto |
| Áudio extraído inteiro uma vez | A busca direta em WebM perdeu áudio nos testes e dessincronizou os tempos |
| Quadros montados em Python | Permite mover a câmera em frações de pixel |
| Encurtar pausas em vez de eliminar | A fala contemplativa precisa de respiro |
| Sem WhisperX | Os tempos do faster-whisper foram precisos no teste, com menos dependências |
| Python 3.12 isolado | Compatibilidade com os pacotes, sem alterar o sistema |
| Gravação somente pelo Zoom | Decisão do usuário |
| Sem recitação nos cortes | Decisão do usuário |
| Temas pedidos junto com os automáticos | O usuário conhece os assuntos que quer divulgar |
| Lista aprovada antes de renderizar | O usuário decide o que será cortado, sem gastar processamento à toa |
| Duas skills, com utilitários em comum | Objetivos e fluxos diferentes; áudio, vídeo e fonte são iguais |
| Legendas: áudio como fonte e OCR só nas dúvidas | Decisão do usuário |
| Legendas: tradução local, sem serviço online | Decisão do usuário; sem limite diário, e o texto não vai a um serviço de tradução |
| Legendas: uma só revisão, com Claude Sonnet | Decisão do usuário, para gastar menos tokens |

## 20. Manutenção

| Mudança | Onde alterar |
|---|---|
| Aparência da legenda | `legenda.py`, seção 10 e `plataformas.md` |
| Zoom e câmera | `rosto.py`, funções `caminho` e `suavizar`, e seção 8 |
| Pausas | `audio.py`, função `alvo_pausa`, e seção 9 |
| Critérios de escolha | `selecao.md` e seção 7 |
| Novo termo budista | `glossario.txt` e `dharma.md` |
| Preferência do usuário | `aprendizados.md` |
| Legendas: tradução de um termo | `glossario-pt.txt` e `traducao.md` |
| Legendas: termo mal transcrito | `glossario-zh.txt` e a lista de homófonos em `traducao.md` |
| Legendas: aparência e tempos | `legendar.py` e seção 22 |
| Legendas: critérios de revisão | `.claude/agents/revisor-dharma.md` |
| Legendas: modelos | `instalar_modelos.py`, `qwen.py`, `traduzir.py` e seção 23 |

Depois de alterar um script: gerar um corte com `--somente 1 --refazer`, conferir a imagem e assistir com som. Para alterações de áudio ou legenda, conferir também o sincronismo.

**Próximas verificações:** teste curto do Zoom; instalação na máquina com NVIDIA; calibração dos critérios com a primeira sessão; revisão da pesquisa de plataformas até 2027-03-27.

## 21. Glossário

| Termo | Significado |
|---|---|
| Nianfo | Recitar ou manter a atenção no nome do Buda Amitabha |
| Namo Amituofo | Fórmula recitada pelo grupo |
| Terra Pura | Terra do Buda Amitabha e tradição budista centrada nela |
| 18º voto | Voto de Amitabha ligado ao nascimento na Terra Pura |
| Skill | Conjunto de instruções e scripts que o Claude Code usa em uma tarefa |
| Crop | Parte da imagem original usada no vídeo vertical |
| Quadro | Área de um participante na galeria do Zoom |
| ASS | Formato de legenda com cores e posição |
| LUFS | Medida de volume percebido |
| APU | Processador com vídeo integrado |

## 22. Legendas de vídeos em mandarim

A skill `dharma-legendas` traduz vídeos horizontais falados em mandarim e põe a legenda em português no topo, em amarelo, sem cobrir a legenda chinesa de baixo.

```text
link → download → Qwen3-ASR → alinhador → OCR das dúvidas → Qwen3.5 9B → revisor → prévia → APROVAÇÃO → vídeo
       script     script      script      script            script            Sonnet    script   usuário     script
```

| Parte | Escolha | Motivo |
|---|---|---|
| Transcrição | Qwen3-ASR 1.7B, no `llama.cpp` | Menor erro no teste |
| Tempos | Qwen3-ForcedAligner 0.6B | 99% dos começos a até 0,5 s da legenda chinesa |
| Reserva | Whisper `large-v3-turbo` com glossário | Usado se o Qwen não estiver instalado |
| OCR da legenda chinesa | RapidOCR, só nas frases duvidosas | O usuário quer o áudio como fonte principal |
| Tradução | Qwen3.5 9B, no `llama.cpp`, com glossário e frases vizinhas | Decisão do usuário: roda no computador e gasta menos tokens |
| Tamanho | O script detecta o excesso e pede ao modelo uma versão mais curta | Evita gastar tokens do Claude com isso |
| Revisão | Agente `revisor-dharma`, com Sonnet, em uma passada | O rascunho automático erra termos budistas e perde o contexto |
| Legenda | 2 linhas de 42 caracteres, 17 por segundo, Montserrat 72 em `#FFE500` | Limites de tamanho e leitura da Netflix para português do Brasil |

| Script | Responsabilidade |
|---|---|
| `instalar_modelos.py` | Baixa os modelos Qwen, o alinhador e o `llama.cpp`, com soma de verificação |
| `baixar.py` | Baixa do YouTube em até 1080p, com yt-dlp |
| `transcrever.py` | Transcreve e separa em frases com tempo; `--so-tempos` refaz só os tempos |
| `qwen.py`, `alinhar.py` | Comunicação com o Qwen e com o alinhador, que roda na `.venv-qwen` |
| `conferir.py` | Lê a legenda chinesa gravada nas frases duvidosas |
| `servidor.py` | Inicia e encerra o `llama.cpp` |
| `traduzir.py` | Agrupa as frases, traduz, encurta e gera o rascunho para revisão |
| `legendar.py` | Aplica a revisão, calcula os tempos, valida e gera SRT, TXT e ASS |
| `renderizar.py` | Gera a prévia ou o vídeo final e confere a posição |
| `base.py` | Caminhos, leitura e gravação de arquivos |

Usa também `audio.py`, `comum.py` e `legenda.py` da `dharma-cortes`, como explica a [seção 1](#o-que-as-skills-compartilham).

| Referência | Conteúdo |
|---|---|
| `traducao.md` | Princípios, tamanho, citações, glossário e homófonos, para o revisor |
| `glossario-pt.txt` | Termos no formato `chinês=português`, enviados ao tradutor |
| `glossario-zh.txt` | Termos em mandarim, enviados à transcrição |

**Comandos**, para uso manual a partir da raiz:

```bash
P=.venv/bin/python
S=.claude/skills/dharma-legendas/scripts
$P $S/baixar.py LINK
$P $S/transcrever.py VIDEO
uv run --no-project --python 3.12 --with rapidocr --with onnxruntime $S/conferir.py VIDEO
$P $S/traduzir.py VIDEO
```

Neste ponto, o agente `revisor-dharma` revisa cada `rascunho-NN.txt`. Depois:

```bash
$P $S/legendar.py VIDEO
$P $S/renderizar.py VIDEO --previa 600 180
$P $S/renderizar.py VIDEO
```

| Opção | Efeito |
|---|---|
| `transcrever.py --motor qwen\|whisper` | Escolhe o modelo de transcrição |
| `transcrever.py --so-tempos` | Refaz só os tempos, mantendo texto e tradução |
| `transcrever.py --refazer` | Transcreve de novo e guarda as revisões antigas em `.trabalho/anterior-*` |
| `conferir.py --ids 12 40` | Lê a legenda chinesa dessas frases |
| `conferir.py --topo 860 --altura 150` | Faixa da legenda chinesa, em pixels de 1080p |
| `traduzir.py --refazer` | Traduz só o que falta ou mudou no mandarim |
| `renderizar.py --previa INICIO DURACAO` | Gera um trecho, em segundos |
| `renderizar.py --refazer` | Substitui o vídeo final |

**Tempo medido** em um Ryzen 5 5600G, sem GPU dedicada, para 10 minutos de vídeo: transcrição em 3min40 e tradução em 14min20. Por proporção, 1 hora levaria perto de 22 minutos e 1h25; isso é estimativa.

**Saída:** a pasta `[vídeo]-edicao/`, ao lado do vídeo, guarda a transcrição (`.transcricao-zh.txt` e `.srt`), a tradução (`.traducao-pt.txt` e `.srt`) e o vídeo final (`.pt-BR.mp4`). Em `.trabalho/` ficam:

| Arquivo | Conteúdo |
|---|---|
| `frases.json` | Frases transcritas: `id`, `i`, `f`, `zh` e `conf` |
| `ocr.json`, `correcoes.json` | Leitura do OCR e mandarim corrigido, por `id` |
| `traducoes.json` | Memória do tradutor, para continuar de onde parou |
| `encurtadas.json` | Limite, tradução original e versão encurtada |
| `rascunho-NN.txt` | Mandarim e rascunho, para o revisor |
| `lotes/lote-NN.json` | Rascunho por entrada: `ids` das frases e texto `pt` |
| `revisao/lote-NN.json` | Só o que o revisor mudou, em `zh` e `pt` |
| `relatorio.json` | Erros, que impedem o vídeo final, e avisos |

As comparações entre modelos estão no fim do `SKILL.md`.

**Limitações:** o tradutor usa perto de 9 GB de memória; citações de sutras e mestres exigem revisão humana; vídeos com outra posição de legenda pedem ajuste de `--topo` e `--altura` no OCR; autorização para republicar vídeos de terceiros é responsabilidade de quem publica.

## 23. Instalação e bibliotecas

O passo a passo está no [README](../README.md#instalação). Esta seção detalha o que é instalado, onde fica e como conferir.

### Programas do sistema

| Programa | Para quê | Pacote no Fedora | Versão testada |
|---|---|---|---|
| uv | Cria os ambientes Python e baixa o Python 3.12 | `uv` | 0.13.14 |
| ffmpeg e ffprobe | Ler, cortar, legendar e codificar | `ffmpeg-free` | 9.0.3 |
| libass | Desenhar a legenda; o ffmpeg precisa do filtro `ass` | `libass` | 0.17.4 |
| Codificador H.264 | Gerar o MP4: `h264_nvenc`, `libx264` ou `libopenh264` | `openh264`, `mozilla-openh264` | 2.6.0 |
| fontconfig | Localizar a fonte, com `fc-match` | `fontconfig` | 2.18.4 |
| Montserrat | Fonte das legendas | `julietaula-montserrat-fonts` | 9.000 |
| libgomp | Usada pelo llama.cpp | `libgomp` | 16.2.1 |
| curl | Baixar os modelos | `curl` | 8.21.0 |
| Node.js | Exigido pelo yt-dlp para o YouTube | `nodejs26-bin` | 26.12.1 |
| Claude Code | Executa as skills | [instalação oficial](https://code.claude.com/docs/en/setup) | - |

### Ambientes Python

Há dois ambientes porque o alinhador do Qwen exige versões próprias do PyTorch e do transformers.

| Ambiente | Biblioteca | Versão testada | Para quê | Licença |
|---|---|---|---|---|
| `.venv` | faster-whisper | 1.2.1 | Whisper e detecção de voz | MIT |
| `.venv` | ctranslate2 | 4.9.5 | Execução do Whisper | MIT |
| `.venv` | onnxruntime | 1.32.0 | Detecção de voz (Silero) | MIT |
| `.venv` | opencv-python-headless | 5.1.0.95 | Rosto e imagem | Apache 2.0 |
| `.venv` | numpy | 2.5.5 | Áudio e imagem | BSD e outras |
| `.venv` | pillow | 13.0.0 | Medir o texto da legenda | MIT-CMU |
| `.venv-qwen` | torch | 2.16.0, CPU | Execução do alinhador | BSD, Apache 2.0 e outras |
| `.venv-qwen` | torchaudio | 2.11.1, CPU | Exigido pelo alinhador | BSD |
| `.venv-qwen` | qwen-asr | 0.0.6 | Alinhador do Qwen | Apache 2.0 |
| `.venv-qwen` | transformers | 4.57.6 | Exigido pelo qwen-asr | Apache 2.0 |
| Temporário | rapidocr | 3.10.1 | Ler a legenda chinesa | Apache 2.0 |
| Temporário | yt-dlp | 2026.12.12 | Baixar do YouTube | Unlicense |

"Temporário" indica que o `uv` prepara a ferramenta quando ela é chamada, em cache próprio, sem mexer nos ambientes do projeto. Nesses dois casos, a versão usada é a mais recente disponível; a tabela mostra a de 2026-12-28.

Os utilitários da `dharma-legendas` não têm `requirements.txt` próprio: usam o da `dharma-cortes`, e o `instalar_modelos.py` cuida do `.venv-qwen`.

### Modelos

| Modelo | Pasta | Tamanho | Origem | Licença |
|---|---|---|---|---|
| YuNet | `modelos/face_detection_yunet_2023mar.onnx` | 228 KB | [opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | MIT |
| Whisper large-v3-turbo, sem NVIDIA | `modelos/whisper/` | 1,6 GB | [Hugging Face](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo) | MIT |
| Whisper large-v3, com NVIDIA | `modelos/whisper/` | não medido | [Hugging Face](https://huggingface.co/Systran/faster-whisper-large-v3) | MIT |
| Qwen3-ASR 1.7B Q8 e projetor | `modelos/qwen/` | 2,7 GB | [Hugging Face](https://huggingface.co/ggml-org/Qwen3-ASR-1.7B-GGUF) | Apache 2.0 |
| Qwen3-ForcedAligner 0.6B | `modelos/qwen/alinhador/` | 1,8 GB | [Hugging Face](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B) | Apache 2.0 |
| Qwen3.5 9B Q4_K_M | `modelos/traducao/` | 5,3 GB | [Hugging Face](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) | Apache 2.0 |
| llama.cpp b13759, para CPU | `modelos/llama/b13759/` | 61 MB | [GitHub](https://github.com/ggml-org/llama.cpp/releases/tag/b13759) | MIT |

O `instalar_modelos.py` confere a soma SHA-256 dos quatro arquivos de modelo do Qwen e do pacote do llama.cpp, e recusa arquivos diferentes. Ele não instala o YuNet nem o Whisper.

`modelos/`, `.venv/` e `.venv-qwen/` ficam fora do git. Ao trocar de máquina, `modelos/` pode ser copiada; os ambientes devem ser recriados. A variável `DHARMA_CORTES_DIR` muda a raiz do YuNet e do Whisper, mas não a dos modelos Qwen.

### Conferir a instalação

```bash
ffmpeg -hide_banner -filters | grep ' ass '
ffmpeg -hide_banner -encoders | grep -E 'h264_nvenc|libx264|libopenh264'
fc-match Montserrat:bold
.venv/bin/python -c "import faster_whisper, cv2, PIL, numpy; print('Python pronto')"
ls -l modelos/face_detection_yunet_2023mar.onnx
.venv/bin/python .claude/skills/dharma-legendas/scripts/instalar_modelos.py
```

O esperado: o filtro `ass` aparece; há pelo menos um codificador; a fonte respondida é Montserrat; e o último comando termina com "Modelos prontos". Com tudo instalado, ele não baixa os modelos de novo.

### Problemas de instalação

| Problema | O que fazer |
|---|---|
| Download interrompido ou erro 429 | Esperar e rodar `instalar_modelos.py` de novo; ele continua de onde parou |
| "Arquivo corrompido ou alterado" | Rodar de novo; se repetir, o arquivo mudou na origem e a soma precisa ser revista |
| Legenda com outra fonte | Instalar a Montserrat e rodar `fc-cache -f` |
| "O servidor do modelo parou" | Ler `.trabalho/qwen.log` ou `.trabalho/traducao.log`; a causa provável é falta de memória |
| Computador muito lento na tradução | Fechar programas: o tradutor precisa de perto de 9 GB livres |
| Download do YouTube falha | Conferir `node --version` e atualizar com `uvx --refresh --from "yt-dlp[default]" yt-dlp --version` |

### Remover

Apagar `.venv/`, `.venv-qwen/` e `modelos/` libera todo o espaço da instalação. Os vídeos ficam em `videos/` e nas pastas `*_cortes/` e `*-edicao/`.

## 24. Tradução de livros

A skill `dharma-livros` traduz PDFs do inglês ou do mandarim. As instruções que o agente segue estão no [SKILL.md](../.claude/skills/dharma-livros/SKILL.md). Esta seção explica o funcionamento.

### Fluxo

| Etapa | O que acontece | Quem faz |
|---|---|---|
| 1. Inspecionar | Idioma, fontes e qualidade do texto; preenche `livro.json` | `inspecionar.py` e agente |
| 2. Ler | Parágrafos, com posição e estilo | `ler_en.py` ou `ler_zh.py` |
| 3. Rascunhar | Um parágrafo por vez, com glossário | `traduzir.py` (Qwen3.5 9B) |
| 4. Conferir | Sobras, etiquetas, números e blocos vazios | `conferir.py` |
| 5. Montar | PDF e Markdown de rascunho | `pdf_en.py` ou `pdf_zh.py`, `montar_md.py` |
| 6. Parar | Informa tempo e custo da revisão | agente |
| 7. Revisar, a pedido | Um revisor por lote, só com o que muda | `lotes.py` e agente `revisor-livro` |
| 8. Ajustar e montar | Uniformiza termos, confere páginas e lista dúvidas | agente |

### Rodar os scripts à mão

A partir da raiz do projeto:

```bash
S=.claude/skills/dharma-livros/scripts
U="uv run --no-project --python 3.12 --with pymupdf --with rapidocr --with onnxruntime --with opencv-python-headless --with opencc-python-reimplemented --with typst --with pyphen --with fonttools python"
$U $S/inspecionar.py livros/x/x.pdf
$U $S/ler_en.py livros/x/x.pdf
$U $S/traduzir.py livros/x/x.pdf
$U $S/conferir.py livros/x/x.pdf
$U $S/montar_md.py livros/x/x.pdf
$U $S/pdf_en.py livros/x/x.pdf
$U $S/fila.py livros --estado
```

### Scripts

| Script | Função |
|---|---|
| `inspecionar.py` | Idioma, fontes e qualidade do texto; cria `livro.json` |
| `livro.py` | Caminhos, leitura dos dados e aplicação de revisão e ajustes |
| `ler_zh.py`, `colunas.py` | Mandarim: OCR ou cópia, colunas verticais, notas em linha dupla e bordas |
| `ler_en.py` | Inglês: OCR ou cópia, com posição, fonte, cor, itálico, sublinhado e nota |
| `traduzir.py` | Rascunho com o Qwen |
| `fila.py` | Vários livros em sequência, do menor para o maior |
| `lotes.py` | Divide para o revisor e estima os tokens |
| `conferir.py`, `montagem.py` | Valida a revisão e procura defeitos |
| `aspas.py`, `pali.py` | Aspas curvas; grafia de páli em fontes antigas |
| `montar_md.py` | Markdown em português e bilíngue |
| `pdf_zh.py`, `assets/modelo-zh.typ` | Livro diagramado em Typst |
| `pdf_en.py`, `fontes.py` | Réplica do PDF em inglês |

### Copiar o texto ou usar OCR

| Situação do PDF | Escolha automática |
|---|---|
| Sem texto | OCR |
| Texto corrompido: poucas palavras comuns ou muitos códigos privados | OCR |
| Texto bom | Copia os caracteres |
| Página escaneada com texto invisível | Copia e avisa: o OCR antigo pode ter erros |

`--leitura texto` e `--leitura ocr` forçam a escolha. Algumas letras decorativas vêm com código privado. O `inspecionar.py` mostra o contexto delas, e o campo `letras` do `livro.json` as corrige.

### Arquivos em `.trabalho/`

| Arquivo | Conteúdo |
|---|---|
| `livro.json` | Título, autor, contexto e opções |
| `blocos.json` | Parágrafos do original; em inglês, com posição e estilo |
| `fixos.json` | Números e outros textos que não mudam |
| `traducoes.json` | Traduções já feitas, pelo texto do original |
| `rascunho.json` | Blocos com a tradução |
| `lotes/`, `revisao/` | Entrada e saída do revisor |
| `ajustes.json` | Correções finais, por cima da revisão |

A memória de tradução usa o texto do original como chave. Por isso, reler o livro com outra opção só exige traduzir o que mudou.

A ordem de aplicação é: rascunho, revisão, crédito da tradução para o inglês e ajustes. Uma correção pedida depois vai em `ajustes.json`:

```json
{"pt": {"12": "texto final do bloco"},
 "tipo": {"30": "secao"},
 "notas": {"57": ["trecho exato", "Nota desta edição: ..."]},
 "global": [["termo antigo", "termo novo"]]}
```

O nome do PDF é o `titulo_pt`, sem o subtítulo.

### Como a réplica é feita

1. O texto em inglês é retirado da página. Imagens e desenhos ficam.
2. Parágrafos vizinhos do mesmo estilo formam uma região, que pode crescer até o próximo elemento.
3. O tamanho do corpo é calculado para o livro todo, com mínimo de 86%.
4. Parágrafos que atravessam páginas são divididos onde a página acaba.
5. O texto entra com o alinhamento, o recuo, a entrelinha e a cor do original, e com hifenização em português.
6. Sumário, links e marcadores são refeitos. Marcadores sem título correspondente são preenchidos em `marcadores`, no `livro.json`.

### Convenções de tradução

Decisões tomadas na revisão dos primeiros livros. Elas entram nas regras de cada revisor; a lista completa está em [licoes.md](../.claude/skills/dharma-livros/references/licoes.md).

| Assunto | Regra |
|---|---|
| Obras citadas | Título em português só com edição gratuita de instituição ou grupo de tradutores; senão, em inglês |
| Crédito | Livro em inglês que já é tradução informa a língua de origem |
| World-Honored One, 世尊 | Tathagata |
| Estágios do Bodhisattva | "Nível", e não "morada" |
| Guanyin, Avalokiteshvara | Feminino |
| Preceitos | "Praticar" |
| Monja budista | "Monja", e não "freira" |
| Erro de fato no original | O texto fica, com nota de rodapé desta edição |

### Problemas conhecidos

| Sintoma | O que fazer |
|---|---|
| Chamadas de nota pequenas quebram ou sobrepõem o parágrafo | Juntar os blocos no `rascunho.json`, com `<sup>` no texto e a chamada em `apagar` |
| Mandarim lido junto com o parágrafo em inglês | Separar o bloco, deixando só as linhas em inglês |
| Caractere invisível do original aparece em preto | Conferir o sumário e corrigir o bloco |
| Trecho abaixo de 80% do tamanho | Encurtar a tradução em `ajustes.json` |
| Falta de memória ao abrir o tradutor | Fechar outros programas; o Qwen usa perto de 9 GB |

### Limites

- Texto dentro de imagem, como em capas, continua em inglês.
- Tabelas podem perder o alinhamento.
- No OCR, negrito e itálico não são reconhecidos, e palavras podem sair grudadas.
- Texto girado fica como no original.
- Só fontes TrueType do sistema são usadas: a P052, de outro formato, saiu com letras trocadas no teste.
- O rascunho sem revisão tem erros de sentido. Não publicar sem revisar.

### Testes até 2026-12-31

- Mandarim: livro escaneado de 232 páginas traduzido e revisado; 20 páginas relidas com os scripts da skill ficaram 99% iguais ao texto entregue.
- Inglês: 21 livros da biblioteca pure-land-buddhism.com lidos, somando 4,6 milhões de caracteres, dois deles por OCR; doze prontos, com revisão.
- Qwen em inglês: 6,8 tokens por segundo em um processador de 12 núcleos.

# Documentação do Dharmaedit

Atualizada em 2026-12-27. Este documento serve a pessoas e a agentes de IA. Para começar a usar, leia o [README](../README.md).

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

## 1. Resumo

| Campo | Valor |
|---|---|
| Objetivo | Difundir o Dharma e aproximar pessoas de um grupo de praticantes de nianfo |
| Entrada | Gravação do Zoom em 16:9, em português |
| Saída | Cortes MP4 em 1080x1920 e um texto por corte |
| Quantidade padrão | 10 cortes |
| Interface | Skill `dharma-cortes` do Claude Code |
| Papel do Claude | Ler, selecionar, corrigir termos, escrever os textos e conferir |
| Papel dos scripts | Transcrever, detectar rosto, cortar, legendar e renderizar |
| Linguagem | Python 3.12 e ffmpeg |
| Dados | O vídeo é processado localmente; o texto da transcrição e as imagens de conferência são lidos pelo Claude |

Princípio central: **alcance serve ao Dharma**. Um corte popular que distorce o ensinamento é um corte ruim.

## 2. Regras que não podem ser quebradas

**Conteúdo**

1. Não atribuir ao mestre Renshan as falas do vídeo. Quem fala é um aprendiz dele.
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
5. Não renderizar antes de o usuário aprovar a lista de cortes.

**Ordem em caso de conflito:** pedido atual do usuário; fidelidade ao Dharma e consentimento; `aprendizados.md`; demais referências.

## 3. Onde fica cada coisa

```text
dharmaedit/
├── README.md
├── docs/DOCUMENTACAO.md
├── LICENSE                           GNU GPL v3
├── exemplo/                          cortes de teste, fora do git
├── modelos/                          Whisper e detector de rosto, fora do git
├── .venv/                            ambiente Python, fora do git
└── .claude/skills/dharma-cortes/
    ├── SKILL.md                      instruções que o Claude segue
    ├── references/                   base de conhecimento
    └── scripts/                      processamento
```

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

**Repositório público.** O `.gitignore` exclui vídeos, áudios e as pastas `*_cortes/`. O arquivo `aprendizados.md` é versionado: não registrar nele nomes, relatos ou trechos de sessões.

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

## 20. Manutenção

| Mudança | Onde alterar |
|---|---|
| Aparência da legenda | `legenda.py`, seção 10 e `plataformas.md` |
| Zoom e câmera | `rosto.py`, funções `caminho` e `suavizar`, e seção 8 |
| Pausas | `audio.py`, função `alvo_pausa`, e seção 9 |
| Critérios de escolha | `selecao.md` e seção 7 |
| Novo termo budista | `glossario.txt` e `dharma.md` |
| Preferência do usuário | `aprendizados.md` |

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

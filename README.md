# Dharmaedit

Ferramentas para difundir o Dharma em português, a partir de vídeos sobre budismo Terra Pura e nianfo. O projeto reúne duas **skills do Claude Code**, com objetivos diferentes e uma base em comum.

| | `dharma-cortes` | `dharma-legendas` |
|---|---|---|
| Objetivo | Transformar uma sessão longa em vídeos curtos para redes sociais | Tornar uma palestra em mandarim compreensível para quem lê português |
| Entrada | Gravação do Zoom, em português | Vídeo horizontal em mandarim, arquivo ou link do YouTube |
| Quem fala | Um aprendiz do mestre Renshan | O próprio mestre Renshan, nos vídeos do canal dele |
| Saída | Vários cortes verticais 9:16, com título, descrição e tags | O mesmo vídeo, inteiro, com legenda em português no topo |
| Legenda | No idioma da fala, com a palavra falada em destaque | Tradução em amarelo; a legenda chinesa continua embaixo |
| Trabalho do Claude | Escolher os trechos e escrever os textos | Revisar a transcrição e a tradução |
| Você aprova | A lista de cortes | Uma prévia de 3 minutos |
| Pasta de saída | `[vídeo]_cortes/` | `[vídeo]-edicao/` |

**O que elas têm em comum**

- Os mesmos utilitários de áudio, vídeo e fonte, que ficam em `dharma-cortes/scripts/`. A `dharma-legendas` depende dessa pasta.
- O mesmo ambiente Python (`.venv`) e a mesma pasta de modelos (`modelos/`).
- Os mesmos cuidados: fidelidade ao ensinamento, aprovação antes de gerar o resultado final e dúvidas sinalizadas para revisão humana.
- O vídeo é processado no seu computador. O Claude recebe o texto e algumas imagens de conferência.

> Documentação completa: [docs/DOCUMENTACAO.md](docs/DOCUMENTACAO.md)

## Índice

- [Uso rápido](#uso-rápido)
- [Cortes para redes sociais](#cortes-para-redes-sociais)
- [Legendas em português](#legendas-em-português)
- [Instalação](#instalação)
- [Bibliotecas e modelos](#bibliotecas-e-modelos)
- [Como gravar no Zoom](#como-gravar-no-zoom)
- [Regras do conteúdo](#regras-do-conteúdo)
- [Situação](#situação)

## Uso rápido

Abra o Claude Code na pasta do projeto e peça em português. Ele escolhe a skill pelo pedido.

```bash
cd ~/development/dharmaedit
claude
```

> Faça os cortes do vídeo sessao.mp4

> Coloque legenda em português neste vídeo: https://www.youtube.com/watch?v=...

## Cortes para redes sociais

A skill `dharma-cortes`:

- Transcreve a sessão inteira com Whisper.
- Seleciona 10 momentos, ou a quantidade que você pedir, e aceita temas escolhidos por você.
- Recorta em 1080x1920, acompanhando o rosto com movimento suave, e encontra a pessoa certa mesmo na galeria do Zoom.
- Encurta silêncios e atenua respiros nas pausas.
- Coloca legenda abaixo do rosto, com a palavra falada em amarelo.

Ela manda primeiro a **lista de cortes**, com tema, minutagem, duração e motivo. **Nenhum corte é feito antes da sua aprovação.**

> Tira o 3, troca o 7 pela primeira reserva e pode fazer

Outros pedidos que funcionam:

| Você quer | Peça assim |
|---|---|
| Outra quantidade | "Faça 5 cortes do vídeo sessao.mp4" |
| Temas seus e automáticos | "Faça os cortes do sessao.mp4; quero um sobre família e um sobre medo da morte" |
| Só os seus temas | "Faça cortes só sobre o 18º voto e sobre distração" |
| Tema ao revisar a lista | "Troca o 5 por um sobre paciência" |
| Refazer um corte | "Refaça o corte 3 terminando uma frase antes" |
| Corrigir uma palavra | "No corte 2, a legenda errou nianfo" |
| Ensinar uma preferência | "Prefiro títulos em forma de pergunta" |
| Contar um resultado | "O corte sobre o 18º voto foi muito bem no Instagram" |
| Preparar a gravação | "Como devo gravar a próxima sessão?" |
| Atualizar as regras das redes | "Atualize a pesquisa sobre as plataformas" |

Para `sessao.mp4`, é criada ao lado do vídeo:

```text
sessao_cortes/
├── 01-titulo-do-corte.mp4     vídeo pronto
├── 01-titulo-do-corte.txt     título, descrição, tags, transcrição e avisos
└── .trabalho/                 dados intermediários e imagens de conferência
```

**Antes de publicar**, assista ao corte inteiro e leia "REVISAR ANTES DE PUBLICAR" no arquivo de texto.

## Legendas em português

A skill `dharma-legendas`:

1. Baixa o vídeo, se você mandar um link.
2. Transcreve o mandarim com o Qwen3-ASR e marca os tempos. Um OCR da legenda chinesa ajuda nas frases duvidosas.
3. Faz um rascunho em português com o Qwen3.5 9B, no seu computador, usando um glossário budista.
4. Passa o rascunho por uma revisão do Claude Sonnet, que corrige o mandarim e a tradução.
5. Manda uma prévia de 3 minutos e a lista de dúvidas. **O vídeo inteiro só é gerado depois da sua aprovação.**

Para `aula.mp4`, é criada ao lado do vídeo:

```text
aula-edicao/
├── aula.pt-BR.mp4             vídeo legendado
├── aula.previa.mp4            prévia
├── aula.traducao-pt.txt       tradução, com minutagem (e .srt)
├── aula.transcricao-zh.txt    transcrição em mandarim, com minutagem (e .srt)
└── .trabalho/                 dados intermediários e imagens de conferência
```

Outros pedidos que funcionam:

| Você quer | Peça assim |
|---|---|
| Corrigir uma legenda | "Aos 12:30, troque 'sândalo' por 'incenso de sândalo'" |
| Fixar um termo | "Traduza sempre 法界 como reino do Dharma" |
| Acertar a sincronia | "As legendas estão adiantadas, refaça os tempos" |

**Antes de publicar**, confira as citações de sutras e confirme a autorização do canal original.

## Instalação

Testada no Fedora 45, sem placa de vídeo dedicada. Os detalhes, a verificação e os problemas comuns estão na [seção 23 da documentação](docs/DOCUMENTACAO.md#23-instalação-e-bibliotecas).

| Requisito | `dharma-cortes` | `dharma-legendas` |
|---|---|---|
| Sistema | Linux | Linux de 64 bits (x86-64) |
| Memória | Não medida | 16 GB; o tradutor usa perto de 9 GB |
| Disco, sem os vídeos | cerca de 2,5 GB | mais 12 GB |
| Placa NVIDIA | Opcional, acelera a transcrição | Não é usada na transcrição nem na tradução |

**1. Programas do sistema.** No Fedora:

```bash
sudo dnf install git curl uv ffmpeg-free libass openh264 mozilla-openh264 fontconfig julietaula-montserrat-fonts libgomp nodejs26-bin
```

No Debian ou Ubuntu (não testado), instale o [uv](https://docs.astral.sh/uv/getting-started/installation/) à parte:

```bash
sudo apt install git curl ffmpeg fontconfig fonts-montserrat libgomp1 nodejs
```

**2. Claude Code.** Siga as [instruções oficiais](https://code.claude.com/docs/en/setup) e entre com a sua conta.

**3. Projeto e ambiente Python**, usados pelas duas skills:

```bash
git clone https://github.com/lissarubi/dharmaedit.git
cd dharmaedit
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r .claude/skills/dharma-cortes/scripts/requirements.txt
```

**4. Detector de rosto**, usado pelas duas skills:

```bash
mkdir -p modelos
curl -fL -o modelos/face_detection_yunet_2023mar.onnx https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
```

**5. Modelos da `dharma-legendas`.** Pule se for usar só os cortes. Baixa cerca de 11 GB, confere os arquivos principais e cria o ambiente `.venv-qwen`. Se for interrompido, rode de novo: ele continua de onde parou.

```bash
.venv/bin/python .claude/skills/dharma-legendas/scripts/instalar_modelos.py
```

**6. Placa NVIDIA**, só se houver:

```bash
uv pip install --python .venv/bin/python -r .claude/skills/dharma-cortes/scripts/requirements-nvidia.txt
```

O modelo do Whisper é baixado sozinho no primeiro uso. O `yt-dlp` e o OCR também: o `uv` os prepara quando a skill precisa.

## Bibliotecas e modelos

| Parte | O que usa | Skill |
|---|---|---|
| Transcrição em português | faster-whisper (Whisper `large-v3` ou `large-v3-turbo`) | cortes |
| Transcrição em mandarim | Qwen3-ASR 1.7B, no llama.cpp; Whisper como reserva | legendas |
| Tempo das palavras em mandarim | Qwen3-ForcedAligner 0.6B, com PyTorch e qwen-asr | legendas |
| Leitura da legenda chinesa | RapidOCR | legendas |
| Tradução | Qwen3.5 9B, no llama.cpp | legendas |
| Revisão | Claude Sonnet, pelo agente `revisor-dharma` | legendas |
| Download do YouTube | yt-dlp, com Node.js | legendas |
| Detecção de rosto | YuNet, no OpenCV | as duas |
| Áudio, vídeo e legenda | ffmpeg, libass e fonte Montserrat | as duas |
| Cálculo e imagem | NumPy e Pillow | as duas |

Versões, licenças, tamanhos e a pasta de cada um estão na [documentação](docs/DOCUMENTACAO.md#23-instalação-e-bibliotecas).

## Como gravar no Zoom

1. Gravação local, feita de um computador diferente do de quem fala.
2. Modo Orador, em tela cheia, com o vídeo de quem fala **fixado**.
3. Nomes de participantes e legendas automáticas **desligados**.
4. Vídeo em HD, sem fundo virtual, luz de frente e ombros visíveis.
5. Layout sem mudanças durante a sessão.
6. Um teste de 2 minutos antes.

Guia completo: [gravacao.md](.claude/skills/dharma-cortes/references/gravacao.md)

## Regras do conteúdo

- Os ensinamentos são do mestre Renshan (仁山法师).
- Nos cortes do Zoom, quem fala é um aprendiz dele, e as falas não são atribuídas ao mestre. Nos vídeos do canal [@MasterRenshan](https://www.youtube.com/@MasterRenshan), quem fala é o próprio mestre.
- Nos cortes: sem recitação, sem voz ou imagem de participantes e sem link de convite nos posts.
- Citações duvidosas são sinalizadas, nunca inventadas.

## Situação

| Item | Situação em 2026-12-28 |
|---|---|
| Cortes: webcam em português | Testado |
| Cortes: galeria do Zoom simulada | Testado |
| Cortes: gravação real do Zoom | Ainda não testado |
| Legendas: trecho de 10 minutos, do vídeo à legenda montada | Testado |
| Legendas: aula de 1 hora com o fluxo atual | Em teste |
| Legendas: revisão com o Claude Sonnet | Ainda não testada |
| Processamento só com CPU | Testado |
| Placa NVIDIA | Ainda não testado |

## Créditos do vídeo de teste

Os cortes de teste ficam na pasta local `exemplo/`, fora do repositório. Foram adaptados de "A independência do Haiti teve alguma influência sobre a do Brasil? - Historiadores Respondem -4", [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:A_independ%C3%AAncia_do_Haiti_teve_alguma_influ%C3%AAncia_sobre_a_do_Brasil%3F_-_Historiadores_Respondem_-4.webm), licença [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). A legenda branca menor já fazia parte do original.

## Licença

O código e a documentação usam a [GNU GPL v3](LICENSE). Os modelos e bibliotecas têm licenças próprias, listadas na documentação. Vídeos, transcrições, cortes e legendas não fazem parte do repositório.

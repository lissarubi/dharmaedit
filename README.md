# Dharmaedit

Transforma gravações do Zoom sobre budismo Terra Pura e nianfo em cortes verticais para redes sociais.

O projeto é uma **skill do Claude Code** chamada `dharma-cortes`. O Claude lê a transcrição, escolhe os melhores momentos e escreve títulos, descrições e tags. Scripts locais transcrevem, enquadram, legendam e renderizam. O vídeo não sai do computador; o texto da transcrição é lido pelo Claude.

> Documentação completa: [docs/DOCUMENTACAO.md](docs/DOCUMENTACAO.md)

## O que ele faz

- Transcreve a sessão inteira com Whisper.
- Seleciona 10 momentos, ou a quantidade que você pedir, e aceita temas escolhidos por você.
- Recorta em 9:16 (1080x1920), acompanhando o rosto com movimento suave.
- Encontra a pessoa certa mesmo na galeria do Zoom.
- Encurta silêncios e atenua respiros nas pausas.
- Coloca legenda abaixo do rosto, com a palavra falada em amarelo.
- Entrega, para cada corte, um vídeo e um texto com transcrição, título, descrição e tags.

## Uso rápido

1. Coloque o vídeo nesta pasta.
2. Abra o Claude Code aqui:

   ```bash
   cd ~/development/dharmaedit
   claude
   ```

3. Peça em português:

   > Faça os cortes do vídeo sessao.mp4

4. A skill transcreve a sessão e manda a **lista de cortes**, com tema, minutagem, duração e motivo.
5. Aprove ou peça mudanças. **Nenhum corte é feito antes da sua aprovação.**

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

## Resultado

Para `sessao.mp4`, é criada ao lado do vídeo:

```text
sessao_cortes/
├── 01-titulo-do-corte.mp4     vídeo pronto
├── 01-titulo-do-corte.txt     título, descrição, tags, transcrição e avisos
└── .trabalho/                 dados intermediários e imagens de conferência
```

**Antes de publicar**, assista ao corte inteiro e leia "REVISAR ANTES DE PUBLICAR" no arquivo de texto.

## Instalação

Já está feita nesta máquina. Em outra, é preciso ter Linux, [uv](https://docs.astral.sh/uv/), ffmpeg com libass e um codificador H.264, a fonte Montserrat e o Claude Code. Copie a pasta do projeto sem `.venv` e rode:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r .claude/skills/dharma-cortes/scripts/requirements.txt
```

Com placa NVIDIA, instale também:

```bash
uv pip install --python .venv/bin/python -r .claude/skills/dharma-cortes/scripts/requirements-nvidia.txt
```

Se a pasta `modelos/` não tiver sido copiada, baixe o detector de rosto. O modelo do Whisper é baixado no primeiro uso.

```bash
mkdir -p modelos
curl -fL -o modelos/face_detection_yunet_2023mar.onnx https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
```

## Como gravar no Zoom

1. Gravação local, feita de um computador diferente do de quem fala.
2. Modo Orador, em tela cheia, com o vídeo de quem fala **fixado**.
3. Nomes de participantes e legendas automáticas **desligados**.
4. Vídeo em HD, sem fundo virtual, luz de frente e ombros visíveis.
5. Layout sem mudanças durante a sessão.
6. Um teste de 2 minutos antes.

Guia completo: [gravacao.md](.claude/skills/dharma-cortes/references/gravacao.md)

## Regras do conteúdo

- Os ensinamentos são do mestre Renshan (仁山法师). Quem fala nos vídeos é um aprendiz dele, e as falas não são atribuídas ao mestre.
- Sem recitação e sem voz ou imagem de participantes.
- Sem link de convite nos posts.
- Citações duvidosas são sinalizadas, nunca inventadas ou corrigidas pela skill.

## Situação

| Item | Situação em 2026-12-27 |
|---|---|
| Webcam em português | Testado |
| Galeria do Zoom simulada | Testado |
| Processamento só com CPU | Testado |
| Gravação real do Zoom | Ainda não testado |
| Placa NVIDIA | Ainda não testado |

## Créditos do vídeo de teste

Os cortes de teste ficam na pasta local `exemplo/`, fora do repositório. Foram adaptados de "A independência do Haiti teve alguma influência sobre a do Brasil? - Historiadores Respondem -4", [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:A_independ%C3%AAncia_do_Haiti_teve_alguma_influ%C3%AAncia_sobre_a_do_Brasil%3F_-_Historiadores_Respondem_-4.webm), licença [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). A legenda branca menor já fazia parte do original.

## Licença

O código e a documentação usam a [GNU GPL v3](LICENSE). Vídeos, transcrições e cortes das sessões não fazem parte do repositório.

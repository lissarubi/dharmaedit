---
name: dharma-legendas
description: Traduz e legenda em português do Brasil vídeos horizontais de Dharma falados em mandarim, com legenda amarela no topo da tela, sem cobrir a legenda chinesa de baixo. Transcreve com Qwen3-ASR, traduz com Qwen3.5 9B, tudo no computador, e revisa com o Claude. Salva transcrição, tradução e vídeo na pasta [vídeo]-edicao. Use sempre que o usuário pedir para traduzir, legendar ou pôr legenda em português em um vídeo em chinês ou mandarim, arquivo local ou link do YouTube, ou quiser corrigir uma legenda já feita.
---

# Dharma Legendas

O objetivo é que quem lê só português entenda o que o mestre disse. Uma legenda bonita que muda o ensinamento é uma legenda ruim.

## Entrada

Vídeo horizontal, falado em mandarim, com legenda chinesa gravada embaixo. A legenda em português vai no topo, em amarelo. Se um quadro mostrar algo diferente disso, avisar antes de seguir.

Nos vídeos do canal @MasterRenshan, quem fala é o próprio mestre Renshan. A regra da `dharma-cortes` de que o orador é um aprendiz vale para as gravações do Zoom, não para estes vídeos.

## Pasta de saída

**Tudo é salvo no computador, na pasta `[vídeo]-edicao`, ao lado do vídeo de origem.** Para `aula.mp4`:

```
aula-edicao/
├── aula.transcricao-zh.txt    transcrição em mandarim, com minutagem
├── aula.transcricao-zh.srt
├── aula.traducao-pt.txt       tradução em português, com minutagem
├── aula.traducao-pt.srt
├── aula.pt-BR.mp4             vídeo final legendado
└── .trabalho/                 dados intermediários
```

A transcrição é salva logo que termina, e a tradução a cada `legendar.py`. Não entregar o trabalho sem conferir que a transcrição, a tradução e o vídeo final estão nessa pasta, e informar o caminho ao usuário.

## Instalação

```bash
.venv/bin/python .claude/skills/dharma-legendas/scripts/instalar_modelos.py
```

O instalador baixa cerca de 11 GB, só no Linux de 64 bits: Qwen3-ASR 1.7B, o tradutor Qwen3.5 9B, o alinhador Qwen3-ForcedAligner, o `llama.cpp` e o ambiente `.venv-qwen`. A `.venv` é a mesma da skill `dharma-cortes`. Esta skill também usa `audio.py`, `comum.py` e `legenda.py` de `dharma-cortes/scripts/`. Instalação completa: `README.md` e seção 23 de `docs/DOCUMENTACAO.md`.

## Fluxo

`P` é `.venv/bin/python` e `S` é `.claude/skills/dharma-legendas/scripts`, a partir da raiz.

1. **Baixar**, se for link: `P S/baixar.py LINK`. Salva em `videos/<id>/`.
2. **Transcrever**, em segundo plano: `P S/transcrever.py VIDEO`. O Qwen3-ASR escreve o texto e o alinhador do Qwen marca o tempo de cada caractere. Sem o Qwen instalado, o script avisa e usa o Whisper: nesse caso, oferecer a instalação. `--motor whisper` força a reserva.
3. **Conferir com OCR** as frases de baixa confiança:
   `uv run --no-project --python 3.12 --with rapidocr --with onnxruntime S/conferir.py VIDEO`
   O áudio é a fonte principal, por escolha do usuário. O OCR só tira dúvidas: não rodar no vídeo inteiro. `--ids` confere frases específicas. `--topo` e `--altura` mudam a faixa lida, em pixels de 1080p.
4. **Traduzir o rascunho**, em segundo plano: `P S/traduzir.py VIDEO`. O Qwen3.5 9B traduz frase a frase, com o glossário e as frases vizinhas. Quando a tradução passa do tempo da fala, o script pede ao próprio modelo uma versão mais curta. O que ainda ficar longo sai com `!`, e o que falhar sai `(TRADUZIR)`.
5. **Revisar** com o agente `revisor-dharma`, uma vez por lote, informando a pasta `.trabalho`, o número do lote, o assunto da aula e termos que precisem de tradução fixa. Ele corrige mandarim e português na mesma passada e escreve só o que muda.
6. **Montar as legendas**: `P S/legendar.py VIDEO`. Aplica a revisão, salva transcrição e tradução e valida. Erros impedem a renderização. Avisos de frase rápida: encurtar direto em `revisao/lote-NN.json`, sem chamar outro agente.
7. **Prévia e aprovação**: `P S/renderizar.py VIDEO --previa INICIO DURACAO`, em segundos, com 180 s de duração. Olhar as imagens de `.trabalho/conferencia/`, mostrar a prévia e a lista de dúvidas ao usuário e parar.
8. **Renderizar** só depois da aprovação: `P S/renderizar.py VIDEO`. Olhar as imagens e entregar.

A revisão é obrigatória: o rascunho automático não pode ir para o vídeo sem ela. Se o agente não estiver disponível na sessão, usar um agente geral com o modelo `sonnet` e mandar seguir `.claude/agents/revisor-dharma.md`.

### Economia de tokens

- **A revisão é feita com o Claude Sonnet, por decisão do usuário.** Ao chamar o agente, passar também `model: sonnet`. Não trocar por Opus sem o usuário pedir.
- Uma passada de revisão por lote. Segunda passada só se o usuário pedir ou se o lote sair com muitos problemas.
- Não ler `frases.txt`, os lotes ou o rascunho na conversa principal: isso é trabalho do revisor.

### Tradutor local

- **Só o Qwen3.5 9B traduz o rascunho, por decisão do usuário.** Não usar `deep-translator`, Google, MyMemory nem outro serviço online, nem como reserva. Sem o modelo, oferecer a instalação.
- Usa perto de 9 GB de memória. Não rodar junto com a transcrição ou a renderização.
- Para refazer do zero, apagar `traducoes.json` e usar `--refazer`. Sem apagar, `--refazer` só traduz o que falta ou mudou no mandarim.
- Termo budista traduzido errado: acrescentar em `references/glossario-pt.txt`, no formato `chinês=português`. Ele vale para as próximas aulas.

## Regras da legenda

| Item | Valor |
|---|---|
| Posição | Topo, centralizada, acima da cabeça |
| Cor | Amarelo com contorno preto, Montserrat 72 em 1080p |
| Tamanho | 2 linhas de 42 caracteres |
| Leitura | 17 caracteres por segundo |
| Duração | De 0,84 s a 7 s |
| Entrada | Junto com a fala |
| Saída | Até 1 s depois da fala, sem invadir a próxima |

## Corrigir uma legenda pronta

Escrever a correção em `.trabalho/revisao/lote-NN.json`, com a primeira frase da entrada como chave, rodar `legendar.py` e depois `renderizar.py --refazer`. Não é preciso transcrever de novo. Erro de termo que se repetir entra em `references/traducao.md`; se for de transcrição, também em `glossario-zh.txt`.

Tempos fora de sincronia: `P S/transcrever.py VIDEO --so-tempos` recalcula os tempos com o alinhador e mantém texto e tradução.

## Entrega

Na entrega, listar o que precisa de revisão humana: citações de sutras e mestres, nomes, termos ambíguos e avisos do relatório. Antes de publicar em outro canal, lembrar o usuário de confirmar a autorização do canal original.

## Por que estes modelos

Testes de 2026-12-28, com 10 minutos deste canal, comparados com a legenda chinesa gravada. O erro inclui palavras que a própria legenda cortou.

| Transcrição, sem revisão | Erro | Início a até 0,5 s da legenda chinesa |
|---|---|---|
| **Qwen3-ASR 1.7B com alinhador** | **4,4%** | **99%** |
| Qwen3-ASR 0.6B | 5,9% | não medido |
| Whisper large-v3-turbo com glossário | 6,0% | 90% |
| Belle turbo com glossário | 7,0% | 93% |
| Belle large-v3 | 7,7% | 73% |

Tradução de 40 legendas do mesmo trecho, sorteadas e avaliadas às cegas pelo Claude:

| Tradutor | Nota | Certas | Parciais | Erradas |
|---|---|---|---|---|
| **Qwen3.5 9B, com glossário e contexto** | **89%** | 32 | 7 | 1 |
| Hy-MT3 7B, com glossário e contexto | 89% | 33 | 5 | 2 |
| MyMemory | 71% | 23 | 11 | 6 |
| Hy-MT3 1.8B, com glossário e contexto | 62% | 19 | 12 | 9 |
| Hy-MT3 7B, sem glossário nem contexto | 61% | 19 | 11 | 10 |

O usuário escolheu o Qwen3.5 9B. O defeito conhecido dele é pôr na legenda um trecho da frase vizinha: o revisor deve procurar isso. Em outro teste, NLLB-200 1.3B e Argos Translate ficaram abaixo de 40%.

Revisão do mesmo trecho, com 160 legendas, feita com o Opus, antes da troca para o Sonnet:

| Rascunho | Legendas mudadas | Tokens de saída do revisor |
|---|---|---|
| MyMemory | 151 | 11,4 mil |
| Qwen3.5 9B | 137 | 10,3 mil |

A economia vem quase toda da passada única: o fluxo antigo, com tradutor e dois revisores, gastou 195 mil tokens de saída em 1 hora de aula. O rascunho melhor reduz pouco, porque o revisor também reescreve por fluência.

Aula inteira de 1 hora com o fluxo atual (Qwen3.5 9B e uma revisão do Sonnet), medida em 2026-12-28, em 6 lotes e 881 entradas:

| Tokens do revisor | 1 hora de aula |
|---|---|
| Saída | 50 mil |
| Entrada nova | 154 mil |
| Entrada relida do cache | 376 mil |

O revisor mudou 697 das 881 entradas. Ele não percebeu seis erros de audição confirmados depois na legenda chinesa, como 寓言 ouvido como 预言. O Qwen deu confiança de 0,95 ou mais a alguns deles: confiança alta não garante o texto certo.

Trocar de modelo só com um teste igual.

# Plataformas

Verificado em 2026-12-27. Marcas: [O] fonte oficial, [E] estudo observacional, [M] mercado ou imprensa, [I] inferência a calibrar. Depois das primeiras publicações, os dados do próprio perfil valem mais que os estudos.

## Padrão da skill [I]

- Duração: alvo de 30 a 90 s, aceitável de 20 a 170 s, teto de 175 s. A ideia completa importa mais que o número.
- Arquivo: MP4 H.264, 1080x1920, quadros constantes iguais aos da fonte, 4:2:0, AAC 48 kHz, `faststart`, menos de 300 MB, sem marca d'água.
- Até 5 hashtags, com as 3 melhores primeiro.

## Limites

| Plataforma | Duração | Texto | Hashtags |
|---|---|---|---|
| Instagram Reels | Até 3 min para recomendação a não seguidores [O]; até 20 min no app, em liberação gradual [M] | 2.200 caracteres [O] | 5, em implantação [M]; a API ainda cita 30 [O] |
| YouTube Shorts | Até 3 min [O] | Título 100, descrição 5.000 [O] | 3 aparecem junto ao título; acima de 60, todas são ignoradas [O] |
| TikTok | Até 10 min pela API [O]; 60 min por envio no app [M] | 2.200 na API comercial [O]; 4.000 no app [M] | 5 [M] |
| Facebook Reels | Sem limite no app [O]; API de Páginas ainda lista 90 s [O] | Não verificado | Não verificado |
| Kwai | Gravação no app até 5 min [O] | Desconhecido | Desconhecido |

No YouTube, Short acima de 1 min com reivindicação de direitos autorais ativa é bloqueado [O]. Atenção a gravações comerciais de cânticos.

## Distribuição

- YouTube: escolher assistir em vez de deslizar, duração e porcentagem assistidas. Na busca, título e descrição pesam mais que tags [O].
- TikTok: tempo assistido, terminar ou pular, interações, legenda e som. Seguidores não são fator direto [O].
- Instagram: interações recentes, relação com o criador, dados e popularidade do reel [O]. Na busca, palavras-chave ficam na legenda, não nos comentários [O].
- Gancho nos 3 primeiros segundos [O, Instagram].
- Conteúdo alheio reutilizado perde alcance. Usar somente gravações do grupo, sem marcas d'água.

Alcance por duração em Reels, frente à média da conta [E, Buffer, nov/2026]: 30 a 59 s, +2,7%; 60 a 89 s, +1,6%; 90 a 179 s, +7,4%; 180 s ou mais, -49,3%. Os estudos sobre Shorts se contradizem.

## Zona segura em 1080x1920

Calculada a partir de modelos de anúncios, que tendem a ser mais restritivos que o post comum. Não há modelo verificado para Kwai.

- y de 288 a 1248.
- x de 120 a 888 até y=840; de 120 a 780 abaixo de y=840.

Layout inicial, a calibrar [I]:

- centro do rosto em y de 600 a 680, queixo acima de y=860;
- altura do rosto de 340 a 460 px;
- legenda entre y=920 e y=1200, centrada em x=540, com até 640 px de largura. Ela passa 80 px da margem direita do TikTok: conferir no celular. Alternativa estrita: centro em x=450, até 660 px.

## Legenda no vídeo [I]

- Até 6 palavras, 1 ou 2 linhas de até 640 px. Preferência por blocos de 5.
- Montserrat em negrito, `Fontsize` 80 no ASS, cerca de 66 px reais, branca, com a palavra atual em #FFD400.
- Contorno preto de 6 px: o amarelo quase não contrasta com o branco.
- Mínimo de 0,83 s por bloco e até 17 a 20 caracteres por segundo.
- Altura fixa. A palavra ativa não muda de tamanho nem de posição.
- Não separar artigo de substantivo nem quebrar nomes.

## Pausas [I]

| Pausa original | Resultado |
|---|---|
| Até 0,45 s | Manter |
| 0,45 a 1 s | Cerca de 0,35 s |
| Acima de 1 s, no meio da frase | 0,4 s |
| Acima de 1 s, no fim da frase | 0,6 s |
| Depois de pergunta ou de "Amituofo" | Até 1 s, sem ultrapassar a original |
| Trecho marcado em `preservar` | Não cortar |

Folga de 0,12 a 0,2 s junto às palavras e fade de áudio de 10 a 20 ms. Limiar relativo ao ruído da gravação. Se a remoção passar de 25% da duração, rever o corte. Calcular a legenda depois dos cortes.

## Título, descrição e tags [I]

- Título de 40 a 70 caracteres, com a ideia no início e uma palavra que um leigo buscaria.
- Descrição: ideia principal, contexto com o termo explicado, quem fala se autorizado, um convite, 3 a 5 hashtags.
- Hashtags: 1 ampla, 2 de nicho, 1 ou 2 do assunto.
- Tags do YouTube: variantes de grafia.
- Uma chamada por corte. Sem urgência, culpa ou promessa de mérito por compartilhar.

## Rótulo de IA

YouTube, Meta e TikTok pedem aviso para conteúdo realista gerado ou alterado de forma significativa por IA [O]. Transcrever, recortar, legendar e encurtar pausas não parece exigir rótulo [I]. Voz clonada, dublagem e imagem realista gerada exigem análise.

## Fontes

- https://creators.instagram.com/blog/instagram-recommendations-eligibility-tips-creators
- https://creators.instagram.com/original-content-guidelines
- https://about.instagram.com/blog/announcements/instagram-ranking-explained
- https://about.instagram.com/blog/announcements/break-down-how-instagram-search-works
- https://www.facebook.com/business/ads-guide/update/video/instagram-reels
- https://support.google.com/youtube/answer/15424877
- https://support.google.com/youtube/answer/57407
- https://support.google.com/youtube/answer/6390658
- https://support.google.com/youtube/answer/11914225
- https://support.google.com/youtube/answer/14328491
- https://services.google.com/fh/files/misc/universalsafezones-youtube.pdf
- https://support.tiktok.com/en/using-tiktok/exploring-videos/how-tiktok-recommends-content
- https://www.tiktok.com/community-guidelines/en/integrity-authenticity
- https://ads.tiktok.com/help/article/tiktok-auction-in-feed-ads
- https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media/
- https://about.fb.com/news/2025/06/making-it-easier-create-videos-facebook/
- https://www.kwai.com/creators/create
- https://buffer.com/resources/instagram-reels-length
- https://www.socialmediatoday.com/news/instagram-implements-new-limits-on-hashtag-use/808309/
- https://searchengineland.com/tiktok-limits-hashtags-460894

## Não confirmado

Centrais de Ajuda do Instagram, regras do Kwai e volume de busca dos termos budistas em português. Limites de hashtags e duração mudam rápido.

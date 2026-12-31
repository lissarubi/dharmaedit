# Lições do primeiro livro

O fluxo foi montado com o 《阿彌陀經白話解釋》: 232 páginas escaneadas, colunas verticais, cerca de 90 mil caracteres. Trabalho de 2026-12-27 a 2026-12-30.

## Leitura

- Medir a resolução antes do OCR. O reconhecimento é melhor com cada caractere ocupando perto de 66 pixels, e aumentar demais piora.
- O modelo RapidOCR "medium" leu melhor que o "server" v5. Modelo maior não é garantia: comparar uma página com a imagem.
- Notas em duas linhas finas dentro da coluna precisam ser separadas antes da leitura.
- Quando o PDF tem texto, copiar é mais rápido e fiel que o OCR. Exceções: texto invisível de um OCR antigo e ruim, e letras com código privado.

## Tradução

- 633 blocos em mandarim levaram 5,5 horas em um processador de 12 núcleos.
- Em inglês, o Qwen gera perto de 6,8 tokens por segundo: conte cerca de 1 hora para cada 70 mil caracteres.
- O usuário descartou a revisão do mandarim pelo Qwen. Não oferecer de novo sem motivo.

## Fontes embutidas

- Fonte embutida pode listar uma letra sem ter o desenho dela: o texto copiado sai certo, mas a página mostra buracos ("undo Pa o"). `vazias`, em `fontes.py`, recusa essas fontes. Conferir sempre pela imagem da página, nunca só pelo texto extraído.

## Decisões do usuário sobre o original (2026-12-31)

- Erro de doutrina ou de fonte no original (Shariputra no lugar de Subhuti, Moradas Puras nos planos errados, datas lunares): manter o texto e pôr nota de rodapé.
- Interpretação própria do autor (Três Selos com "ausência de desejo" no lugar do Nirvana, no Awaken): deixar como está, sem nota. Nota só para erro de fato ou de fonte.
- "Nun" (budista) = "monja", nunca "freira", que lembra o catolicismo.
- Datas divergentes e grafias diferentes do mesmo nome dentro do livro: manter como no original (Yinguang 1947, Yasuoka/Yasuoko, Kung/Kong).
- Nome claramente errado do autor, frase sem sentido ou sobra de célula: corrigir (Liao-Fan Yuan, "ignorante", "Apenas o corpo está presente").
- "Master Dharma", no diálogo com o imperador Liang = Bodhidharma. "Great Power Arrived" = "Grande Poder Alcançado". "Shurangama" sempre com h. Medidas em sistema métrico. Guia de pronúncia adaptado ao português: "a", "mi", "tuó", "fó".
- "all great Arhats" no Sutra de Amitabha = "todos os grandes Arhats". "Buda Dharma" (達摩佛) fica assim. "Three Treasures" = "Três Joias".
- Citação em tempos verbais misturados: passar para o presente.

## Revisão

- Liao-Fan's Four Lessons, 171 páginas, audiolivro em diálogos: 219 mil tokens em dois revisores. Levantar antes, por script, os rótulos das falas ("[Narrator]"), nomes próprios e termos, e escrever um só arquivo de regras para todos os revisores. Os 484 rótulos saíram iguais.
- O rascunho mistura espanhol ("Libro das Mudanças", "Monje") e inventa variantes de título ("Grande Mestre", "O Mestre"): procurar por essas palavras.
- Lista curta em colunas: a palavra em português não cabe na coluna. Redistribuir os itens entre os blocos, na ordem de leitura.

- Passages from the Commentary, 88 páginas: 201 mil tokens em dois revisores. Dar aos dois a mesma lista de cerca de 40 termos zerou as divergências. Fazer sempre isso em livro com mais de um lote. Conferir antes cada termo da lista no glossário: fixei "Era do Declínio do Dharma", e os livros aprovados usam "era do fim do Dharma".
- Erros do rascunho a vigiar: "left-home person" (monge) virou "leigo"; "merit" virou "virtude"; "reincarnation" virou "nascer".
- Título de capa partido em linhas, com cópia de sombra: dizer ao revisor o que vai em cada bloco.

- Treatise Resolving Doubts, 37 páginas, acadêmico: 189 mil tokens em dois revisores. Combinar os termos no pedido dos dois funcionou; mesmo assim, versos citados em lotes diferentes saíram com redação diferente: procurar as citações repetidas e igualar.
- O rascunho traduz a bibliografia: referência volta ao original. Ele também inverte expressões com "out of suffering" e troca quem fala ("I said" virou "Dizemos").
- `scripts/aspas.py <livro.pdf>` troca as aspas retas do rascunho pelas curvas do inglês. Rodar depois de gravar a revisão.
- "West", como direção da Terra Pura, é "Oeste" em todo o livro, não "Ocidente".

- The 31 Planes of Existence, 89 páginas, Theravada: 127 mil tokens. Neste tipo de livro os termos ficam em páli e "rebirth" é "renascer", não "nascer na Terra Pura": dizer isso no `contexto` e no pedido ao revisor.
- PDF com páli em fonte antiga (taõhà, Saüsàra, sa¤¤à): o revisor copia como está e, depois de gravar a revisão, `scripts/pali.py <livro.pdf>` troca pela grafia certa em `ajustes.json`. Rodar antes de escrever ajustes à mão.
- Frase cortada no original: procurar o trecho igual em outra página do livro antes de deixar truncada, e registrar na dúvida.
- Going Home to the Pure Land, 114 páginas por OCR: 85 mil tokens. Mais da metade era igual ao In One Lifetime: comparar com os livros já revisados e mandar ao revisor só o que falta. Em livro escaneado, conferir a ordem dos parágrafos e deixar capa e contracapa em `paginas_originais`.
- In One Lifetime, 86 páginas: 111 mil tokens, 203 de 413 blocos. O Qwen traduziu nomes de entidades em lista de endereços; devolver ao original. Itálico simulado (letra inclinada pelo programa) não aparece na leitura e sai em letra normal.
- Path to Pure Land, 21 páginas: 58 mil tokens, 62 de 129 blocos. Treatise on Ten Doubts, 37 páginas: 104 mil tokens, 152 de 226 blocos. Vícios do Qwen: uma palavra trocada por outra que inverte o sentido (“extraviado” por “resgatado”, “entrará” por “obstruirá”), “Terra Pura” no lugar de “Três Reinos”, a mesma expressão traduzida de vários modos e texto do contexto inventado em linhas curtas.
- Se o livro for lido de novo depois da revisão, os números dos blocos mudam: remapear `revisao/*.json` pelo texto original, não por soma.
- Manual de Recitação Diária, 26 páginas em inglês: 66 mil tokens, 70 de 123 blocos mudados. Vícios do Qwen: traduzir mantra, “País” e “Reino” para Land, “reencarnação”, números por extenso errados e a mesma frase traduzida de modos diferentes.

- Oito lotes com o Sonnet gastaram perto de 820 mil tokens.
- Uma segunda passada nos 100 blocos que o revisor não tinha reescrito mudou 71 deles e gastou 158 mil tokens. Vale a pena quando o livro vai ser publicado.
- Conferir os nomes sânscritos em fonte (GRETIL) antes de usar.

## PDF

- O modelo é feito em Typst, que substitui o LaTeX: instala sozinho, compila em segundos e aceita chinês e português na mesma linha.
- Fontes EB Garamond e Noto Serif TC. Caracteres raros vêm da Noto CJK do sistema.
- 尙 e 敎 são trocados por 尚 e 教, que existem nas fontes.
- Na réplica de livros em inglês, o português ocupa mais espaço. O corpo do texto diminui por igual no livro inteiro, em vez de cada parágrafo ficar de um tamanho.
- Cabeçalhos de página repetidos não entram nos lotes e o revisor não os vê: sobraram "CARMA E NASCER" e "OS QUATRO MENTES" no Awaken. O `conferir.py` aponta "traduzido de formas diferentes"; igualar ao título do capítulo em `ajustes.json`.

- Guanyin, Kuan Yin e Avalokiteshvara no feminino ("a bodisatva Guanyin"), com pronomes e adjetivos concordando. Mahasthamaprapta no masculino.

- Preceitos: "praticar" e "prática dos preceitos", nunca "observar", "guardar" ou "observância". "Seguir os preceitos" pode ficar.
- Evitar repetir o mesmo grupo na frase ("abandonar os seres vivos e estar separado destes"; "acolhê-los a todos"). "Are generous" = "são generosos", não "praticam a dádiva".
- Chamada de nota em corpo pequeno ("(1)" sobrescrito) pode partir o parágrafo em dois blocos que se sobrepõem na réplica (Domando a Mente-Macaco). Olhar páginas com chamadas; juntar os blocos no `rascunho.json`, com `<sup>` no texto e a caixa da chamada em `apagar`.
- Caractere invisível do original (um "x" branco no sumário) aparece preto na tradução; conferir o sumário na réplica.
- "World-Honored One" / 世尊 = "Tathagata", não "Honrado pelo Mundo". Se o texto já diz "Tathagata" ao lado, ou se é um dos dez títulos listados, não repetir o nome.
- "Discourse on Rebirth in Pure Land" (往生論) = "Tratado sobre o Nascimento na Terra Pura", não "Discurso".
- Nos estágios do Bodhisattva (bhumis, "abodes", 住), usar "nível" e não "morada" (Primeiro Nível, Nível da Mente Decidida). "Morada" só para lugar (Moradas Puras, morada dos deuses).
- Parágrafo em mandarim lido junto com o de inglês sai colado e em outra fonte (Tratado sobre as Dez Dúvidas, p. 29): separar no `rascunho.json`, deixando só as linhas em inglês no bloco, para o mandarim original ficar na página.
- Obras citadas: nome em português só quando há edição em português gratuita e de instituição, templo, grupo de tradutores ou periódico. Sem isso, o título fica em inglês, como no original. Autopublicação (Clube de Autores) não conta. Com edição encontrada em 31/12/2026: Sutra de Amitabha, Sutra da Contemplação, Sutra do Diamante, Sutra do Lótus, Sutra de Hui Neng, Sutra da Vida Infinita, Tratado sobre o Despertar da Fé. Títulos dos livros desta coleção não mudam.
- "Biographies of Pure Land Worthies" e "Discourse/Treatise/Shastra on Rebirth" ficam em inglês (sem edição gratuita; decidido em 31/12/2026).

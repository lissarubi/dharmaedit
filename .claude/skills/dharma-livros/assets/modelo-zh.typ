#let tinta = rgb("#7a2e1d")
#let cinza = rgb("#6b6460")
#set document(title: livro.titulo + if livro.subtitulo != "" { " " + livro.subtitulo } else { "" }, author: livro.autor)
#set text(font: ("EB Garamond", "Noto Serif TC", "Noto Serif CJK TC", "Noto Sans CJK TC"), size: 11pt, lang: "pt", region: "BR", hyphenate: true, number-type: "old-style")
#set smartquote(enabled: false)
#set par(justify: true, leading: 0.68em, spacing: 0.68em, first-line-indent: (amount: 1.2em, all: true))
#show regex("[\p{Han}]+"): set text(size: 0.86em, lang: "zh", region: "TW")
#let estado = state("corpo", false)
#let abre-capitulo(loc) = query(heading.where(level: 1)).any(h => h.location().page() == loc.page())
#let vazia(p) = {
  let cs = query(heading.where(level: 1)).filter(h => h.location().page() == p + 1)
  if cs.len() == 0 or calc.odd(p) { return false }
  let fins = query(<fim>).filter(m => m.location().page() == p)
  fins.len() == 0
}
#set page(
  width: 148mm, height: 210mm,
  margin: (inside: 21mm, outside: 17mm, top: 22mm, bottom: 21mm),
  header: context {
    if not estado.get() or abre-capitulo(here()) or vazia(here().page()) { return }
    let caps = query(heading.where(level: 1).before(here()))
    if caps.len() == 0 { return }
    set text(size: 8.5pt, fill: cinza, style: "italic")
    if calc.even(here().page()) { align(left, livro.titulo) }
    else { align(right, curto.at(plain(caps.last().body), default: caps.last().body)) }
  },
  footer: context {
    if not estado.get() or vazia(here().page()) { return }
    set text(size: 9pt, fill: cinza, number-type: "lining")
    align(center, counter(page).display())
  },
)
#show heading: set text(hyphenate: false, number-type: "lining")
#show heading: set par(justify: false, first-line-indent: 0pt)
#show heading.where(level: 1): it => {
  pagebreak(weak: true, to: "odd")
  estado.update(true)
  v(26mm)
  align(center, block(width: 88%)[
    #let t = plain(it.body)
    #let m = t.match(regex("^(Apêndice \d+): (.+)$"))
    #if m != none [
      #text(size: 11pt, fill: tinta, tracking: 0.12em, weight: "regular", upper(m.captures.at(0)))
      #v(3mm)
      #text(size: 19pt, weight: "medium", m.captures.at(1))
    ] else { text(size: 21pt, weight: "medium", it.body) }
    #v(4mm)
    #line(length: 18mm, stroke: 0.6pt + tinta)
  ])
  v(11mm)
}
#show heading.where(level: 2): it => block(above: 9mm, below: 4.5mm, sticky: true, width: 100%, align(center, text(size: 14pt, weight: "medium", fill: tinta, it.body)))
#show heading.where(level: 3): it => block(above: 7mm, below: 3.5mm, sticky: true, text(size: 12pt, weight: "semibold", it.body))
#show heading.where(level: 4): it => block(above: 6mm, below: 3mm, sticky: true, text(size: 11pt, weight: "regular", style: "italic", it.body))
#let sutra(corpo, resumo: none, longa: false) = {
  block(above: 8mm, below: 4.5mm, sticky: true, breakable: false, width: 100%, inset: (x: 6mm))[
    #set par(justify: false, first-line-indent: 0pt, leading: 0.62em)
    #set align(center)
    #set text(size: if longa { 11.5pt } else { 12.5pt }, weight: if longa { "medium" } else { "semibold" }, fill: tinta, hyphenate: false)
    #if resumo != none [#metadata(resumo)<frase>]
    #corpo
  ]
}
#let rotulo(t) = text(weight: "semibold", fill: tinta, tracking: 0.03em, smallcaps(t))
#let nota(c) = text(size: 0.88em, fill: rgb("#45403d"), c)
#let versos(..l) = block(above: 5mm, below: 5mm, width: 100%, inset: (left: 10mm, right: 4mm))[
  #set par(justify: false, first-line-indent: 0pt, hanging-indent: 1.2em, spacing: 0.62em)
  #set text(style: "italic", hyphenate: false)
  #for x in l.pos() { par(x) }
]
#let primeiro(c) = par(first-line-indent: 0pt, c)
#let rotulado(r, c) = block(above: 3.2mm, below: 0.68em, breakable: true, par(first-line-indent: 0pt)[#rotulo(r)#h(0.45em)#c])

#page(header: none, footer: none)[
  #v(50mm)
  #align(center, text(size: 15pt, livro.titulo))
]
#page(header: none, footer: none)[]
#page(header: none, footer: none)[
  #set align(center)
  #set par(justify: false, first-line-indent: 0pt)
  #v(12mm)
  #text(size: 13pt, livro.autor)
  #v(26mm)
  #text(size: 30pt, weight: "medium", hyphenate: false, livro.titulo)
  #v(3mm)
  #if livro.subtitulo != "" { text(size: 15pt, style: "italic", livro.subtitulo) }
  #v(7mm)
  #line(length: 22mm, stroke: 0.7pt + tinta)
  #v(7mm)
  #text(size: 15pt, fill: tinta, tracking: 0.12em, livro.original)
  #v(1fr)
  #text(size: 11pt, livro.nota_rosto)
  #v(6mm)
]
#page(header: none, footer: none)[
  #set text(size: 9.5pt)
  #set par(justify: false, first-line-indent: 0pt, spacing: 1.1em)
  #v(1fr)
  *Título original:* #livro.original

  *Autor:* #livro.autor

  #for c in livro.creditos [*#c.at(0):* #c.at(1)

  ]
  Tradução para o português do Brasil em revisão, feita com apoio de inteligência artificial. Citações e termos ainda precisam de conferência humana.

  #if livro.como_ler != "" [*Como ler:* #livro.como_ler]
]
#pagebreak(weak: true, to: "odd")
#[
  #set par(first-line-indent: 0pt, justify: false)
  #v(14mm)
  #align(center, text(size: 19pt, weight: "medium")[Sumário])
  #v(8mm)
  #show outline.entry.where(level: 1): it => block(above: 4mm, below: 1.6mm, strong(it))
  #show outline.entry: set text(hyphenate: false, number-type: "lining")
  #outline(title: none, depth: 4, indent: 1.1em)
]

// Estilo do laudo: tamanhos, títulos, tabelas e pares rótulo/valor. As cores chegam do JSON (app/laudo_dados.py,
// CORES). Toda string do JSON entra como texto literal: nada aqui avalia texto como código.
// Tamanhos: título 18 pt, seção 12,5 pt, item 11 pt, corpo 10 pt, tabelas e rótulos 9 pt. Nada abaixo de 9 pt.

#let T = (titulo: 18pt, secao: 12.5pt, item: 11pt, corpo: 10pt, tabela: 9pt, rotulo: 9pt)

#let titulo-secao(t, c) = block(above: 16pt, below: 8pt, sticky: true, width: 100%, {
  text(size: T.secao, weight: "bold", fill: rgb(c.tinta), t)
  v(-6pt)
  line(length: 100%, stroke: 0.6pt + rgb(c.regua))
})

#let titulo-item(t, c) = block(above: 10pt, below: 5pt, sticky: true,
  text(size: T.item, weight: "bold", fill: rgb(c.tinta), t))

// Subtítulo dentro de uma seção (negrito no tamanho do corpo), sempre junto do que vem embaixo.
#let subtitulo(t, c) = block(above: 10pt, below: 6pt, sticky: true, text(size: T.corpo, weight: "bold", fill: rgb(c.tinta), t))

#let rotulo(t, c) = text(size: T.rotulo, fill: rgb(c.cinza), t)

// Célula: texto simples, ou (t: texto, sub: segunda linha em cinza).
#let celula(v, c) = if type(v) == dictionary {
  stack(spacing: 3pt, text(size: T.tabela, v.t), text(size: T.tabela, fill: rgb(c.cinza), v.sub))
} else {
  text(size: T.tabela, v)
}

// Tabela técnica: régua acima e abaixo, cabeçalho em fundo claro, linha fina entre as linhas e, se houver,
// a faixa da severidade à esquerda da primeira coluna. O cabeçalho se repete quando a tabela passa de página.
#let tabela(cabecalho, linhas, larguras, c, faixas: none) = {
  let n = linhas.len()
  table(
    columns: larguras,
    inset: (x: 5pt, y: 5pt),
    align: left + horizon,
    fill: (x, y) => if y == 0 { rgb(c.cabecalho) },
    stroke: (x, y) => {
      let s = (:)
      if y == 0 { s.insert("top", 0.8pt + rgb(c.regua)); s.insert("bottom", 0.5pt + rgb(c.regua)) }
      else if y == n { s.insert("bottom", 0.8pt + rgb(c.regua)) }
      else { s.insert("bottom", 0.4pt + rgb(c.linha)) }
      if x == 0 and y > 0 and faixas != none { s.insert("left", 3pt + rgb(faixas.at(y - 1))) }
      s
    },
    table.header(..cabecalho.map(t => text(size: T.tabela, weight: "bold", fill: rgb(c.tinta), t))),
    ..linhas.map(l => l.map(v => celula(v, c))).flatten(),
  )
}

// Pares rótulo/valor em `colunas` pares por linha (rótulo cinza, valor no corpo), com linha fina embaixo.
#let chave-valor(pares, c, colunas: 1, rotulo-largura: 38mm) = {
  let cols = range(colunas).map(_ => (rotulo-largura, 1fr)).flatten()
  let celulas = pares.map(((k, v)) => (text(size: T.rotulo, fill: rgb(c.cinza), k), text(size: T.corpo, v))).flatten()
  let resto = calc.rem(pares.len(), colunas)
  if resto != 0 { celulas += range((colunas - resto) * 2).map(_ => []) }
  table(
    columns: cols,
    inset: (x: 4pt, y: 4.5pt),
    align: left + horizon,
    stroke: (x, y) => (bottom: 0.4pt + rgb(c.linha)),
    ..celulas,
  )
}

// Caixa de destaque com a faixa da severidade à esquerda (resultado geral, conclusão, selo do registro).
#let destaque(cor, corpo, c) = block(width: 100%, fill: rgb(c.fundo), stroke: (left: 4pt + rgb(cor)),
  inset: (left: 10pt, rest: 8pt), breakable: false, corpo)

#let selo(rotulo-texto, cor, c) = box(fill: rgb(c.fundo), stroke: (left: 4pt + rgb(cor)), inset: (left: 7pt, right: 7pt, y: 4pt),
  text(size: T.tabela, weight: "bold", fill: rgb(c.tinta), rotulo-texto))

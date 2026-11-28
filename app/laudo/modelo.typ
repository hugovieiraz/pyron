// Relatório de inspeção termográfica do Pyron: o mesmo conteúdo do laudo em reportlab (app/laudo.py), ambos de
// app/laudo_dados.py. Estrutura segundo a ABNT NBR 15572 e avaliação segundo a ABNT NBR 15866; o resultado vem
// na primeira página, antes do método (como nos relatórios do FLIR Thermal Studio e do Fluke SmartView).
// Os dados vêm só de dados.json. Nenhum texto do usuário é escrito neste arquivo: uma string do JSON aparece
// como texto e nunca vira marcação nem código.

#import "partes/estilo.typ": T, titulo-secao, titulo-item, rotulo, tabela, chave-valor, destaque, subtitulo
#import "partes/grafico.typ": grafico
#import "partes/registro.typ": registro

#let d = json("dados.json")
#let c = d.cores

#set document(title: d.titulo + " " + d.numero, author: d.autor)
#set text(font: ("Noto Sans", "Noto Sans Math"), size: T.corpo, fill: rgb(c.texto), lang: "pt", region: "br", hyphenate: false)
#set par(leading: 0.6em, spacing: 0.9em)
#set table.cell(breakable: false) // uma linha de tabela nunca fica partida entre duas páginas
#set page(
  paper: "a4",
  margin: (left: 18mm, right: 18mm, top: 22mm, bottom: 20mm),
  header: context {
    if counter(page).get().first() > 1 {
      set text(size: 9pt, fill: rgb(c.cinza))
      grid(columns: (1fr, auto), d.titulo + " · nº " + d.numero, d.empresa.nome)
      v(-5pt)
      line(length: 100%, stroke: 0.4pt + rgb(c.linha))
    }
  },
  footer: context {
    set text(size: 9pt, fill: rgb(c.cinza))
    line(length: 100%, stroke: 0.4pt + rgb(c.linha))
    v(-4pt)
    grid(columns: (1fr, auto), d.rodape, [Página #counter(page).get().first() de #counter(page).final().first()])
  },
)

// ---------------------------------------------------------------- cabeçalho da primeira página
#{
  let marca = {
    text(size: 13pt, weight: "bold", fill: rgb(c.tinta), if d.empresa.nome != "" { d.empresa.nome } else { "Inspeção termográfica" })
    if d.empresa.subtitulo != "" { linebreak(); text(size: 9pt, fill: rgb(c.cinza), d.empresa.subtitulo) }
  }
  let numero = align(right, text(size: 9pt, fill: rgb(c.cinza))[Relatório nº #text(weight: "bold", fill: rgb(c.tinta), d.numero) \ Emissão: #d.emissao])
  let celulas = if d.logo != none { (image(d.logo.arquivo, width: d.logo.largura_mm * 1mm), marca, numero) } else { (marca, numero) }
  let colunas = if d.logo != none { (d.logo.largura_mm * 1mm + 5mm, 1fr, 62mm) } else { (1fr, 62mm) }
  block(width: 100%, stroke: (bottom: 1.2pt + rgb(c.regua)), inset: (bottom: 7pt), grid(columns: colunas, align: bottom, ..celulas))
}

#v(7mm)
#block(below: 6pt, text(size: T.titulo, weight: "bold", fill: rgb(c.tinta), d.titulo))
#text(size: T.corpo, fill: rgb(c.cinza), d.subtitulo)

// ---------------------------------------------------------------- 1. identificação e resultado geral
#titulo-secao("1. Identificação", c)
#chave-valor(d.identificacao, c, rotulo-largura: 42mm)
#v(5mm)
#destaque(d.resultado.cor, {
  text(size: T.rotulo, fill: rgb(c.cinza), "Resultado geral")
  linebreak()
  text(size: 14pt, weight: "bold", fill: rgb(c.tinta), d.resultado.rotulo)
  v(1pt)
  par(d.resultado.texto)
  if d.resultado.contagem != "" { text(size: T.tabela, fill: rgb(c.cinza), d.resultado.contagem) }
}, c)

// ---------------------------------------------------------------- 2. resumo dos resultados
#{
  let s = d.resumo
  titulo-secao(s.secao, c)
  if s.achados.len() > 0 {
    subtitulo("Pontos que requerem ação, do mais severo ao menos severo", c)
    tabela(("Item", "Equipamento", "Ponto", "Tmáx", "Classificação", "Prazo"),
      s.achados.map(a => (a.item, a.equipamento, a.ponto, a.tmax, a.classe, a.prazo)),
      (12mm, 1fr, 34mm, 18mm, 33mm, 22mm), c, faixas: s.achados.map(a => a.cor))
  } else {
    par(s.sem_achados)
  }
  if s.imagens != none {
    v(4mm)
    subtitulo("Imagens avaliadas", c)
    tabela(("Item", "Equipamento / imagem", "Tmáx", "Local da Tmáx", "Classificação"),
      s.imagens.map(r => (r.item, (t: r.equipamento, sub: r.arquivo), r.tmax, r.onde, r.classe)),
      (12mm, 1fr, 18mm, 40mm, 33mm), c, faixas: s.imagens.map(r => r.cor))
  }
  if s.historico != none {
    block(breakable: false, {
      v(4mm)
      titulo-item(s.historico.titulo, c)
      par(s.historico.texto)
      grafico(s.historico, c)
    })
  }
}

// ---------------------------------------------------------------- 3. condições e critério de avaliação
#{
  let k = d.criterio
  titulo-secao(k.secao, c)
  subtitulo("Normas aplicadas", c)
  for (codigo, titulo) in k.normas { block(above: 4pt, below: 0pt, [#text(weight: "bold", codigo) — #titulo]) }
  v(4mm)
  subtitulo("Método", c)
  par(k.metodo)
  v(3mm)
  block(breakable: false, {
    subtitulo("Critério de classificação", c)
    tabela(("Critério", "Faixas"), k.faixas, (62mm, 1fr), c)
  })
  v(3mm)
  block(breakable: false, {
    subtitulo("Classificação, recomendação e prazo a partir da inspeção", c)
    tabela(("Classificação", "Recomendação", "Prazo"), k.acoes.map(a => (a.rotulo, a.acao, a.prazo)), (36mm, 1fr, 46mm), c,
      faixas: k.acoes.map(a => a.cor))
  })
  if k.referencias.len() > 0 {
    v(3mm)
    block(breakable: false, {
      subtitulo("Máxima temperatura admissível (MTA) dos componentes", c)
      tabela(("Componente", "MTA", "Fonte"), k.referencias, (40mm, 40mm, 1fr), c)
    })
  }
}

// ---------------------------------------------------------------- 4. registros termográficos (um por página)
#for r in d.registros {
  pagebreak(weak: true)
  registro(r, c)
}

// ---------------------------------------------------------------- 5. conclusão e recomendações
#{
  let k = d.conclusao
  pagebreak(weak: true)
  titulo-secao(k.secao, c)
  destaque(k.cor, [#text(weight: "bold", k.rotulo + ".") #k.texto], c)
  if k.achados.len() > 0 {
    v(3mm)
    tabela(("Item", "Equipamento / ponto", "Classificação", "Recomendação", "Prazo"),
      k.achados.map(a => (a.item, (t: a.equipamento, sub: a.ponto), a.classe, a.acao, a.prazo)),
      (12mm, 1fr, 33mm, 50mm, 22mm), c, faixas: k.achados.map(a => a.cor))
  }
  if k.nao_avaliadas != none {
    v(2mm)
    par("Não avaliados (sem a mesma peça de outra fase para comparar): " + k.nao_avaliadas + ".")
  }
  v(2mm)
  rotulo(k.ressalva, c)
}

// ---------------------------------------------------------------- 6. responsável técnico
#v(6mm)
#block(breakable: false, {
  let a = d.assinatura
  titulo-secao(a.secao, c)
  grid(columns: (1fr, 1fr), column-gutter: 12mm,
    {
      v(16mm)
      line(length: 100%, stroke: 0.6pt + rgb(c.tinta))
      v(-2pt)
      text(weight: "bold", fill: rgb(c.tinta), if a.nome != "" { a.nome } else { "Responsável técnico" })
      if a.funcao != "" { linebreak(); text(a.funcao) }
      if a.registro != "" { linebreak(); text(a.registro) }
    },
    {
      chave-valor((("ART nº", if a.art != "" { a.art } else { " " }), ("Local", " "), ("Data", "____/____/______")), c, rotulo-largura: 20mm)
    },
  )
  v(5mm)
  rotulo("Código de conferência dos dados avaliados (SHA-256): " + d.conferencia, c)
})

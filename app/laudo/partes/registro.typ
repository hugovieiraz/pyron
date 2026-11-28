// Um registro termográfico (uma página por imagem): título com a classificação, termograma com a escala de
// cores e imagem visível, condições de medição, tabela de pontos com prazo, medições, comparação entre
// semelhantes e observações. Dados de app/laudo_dados.py (registros[]).

#import "estilo.typ": T, titulo-secao, titulo-item, rotulo, tabela, chave-valor, selo, subtitulo

// Termograma com a barra de cores embaixo: mínimo à esquerda, máximo à direita.
#let termograma(r, c) = box(width: r.largura_termograma * 1mm, {
  image(r.termograma, width: 100%)
  v(-4pt)
  grid(columns: (auto, 1fr, auto), column-gutter: 5pt, align: horizon,
    text(size: T.tabela, fill: rgb(c.cinza), r.escala.min),
    image(r.escala.barra, width: 100%, height: 3.2mm, fit: "stretch"),
    text(size: T.tabela, fill: rgb(c.cinza), r.escala.max))
})

#let registro(r, c) = {
  block(width: 100%, breakable: false, {
    if r.secao != none { titulo-secao(r.secao, c) }
    grid(columns: (1fr, auto), align: horizon,
      block(above: 0pt, below: 0pt, {
        text(size: T.item, weight: "bold", fill: rgb(c.tinta), r.item + "  " + r.titulo)
        if r.local != "" { linebreak(); rotulo(r.local, c) }
      }),
      selo(r.classe.rotulo, r.classe.cor, c))
    v(4mm)
    if r.foto != none {
      grid(columns: (1fr, 1fr), column-gutter: 5mm, align: center + top,
        termograma(r, c), image(r.foto, width: r.largura_foto * 1mm))
    } else {
      align(center, termograma(r, c))
    }
    v(2pt)
    rotulo(r.legenda, c)
  })
  v(3mm)
  subtitulo("Condições de medição", c)
  chave-valor(r.condicoes, c, colunas: 2, rotulo-largura: 34mm)
  v(3mm)

  let linhas = if r.pontos.len() > 0 {
    r.pontos.map(p => (p.n, if p.em != "" { (t: p.nome, sub: p.em) } else { p.nome }, p.tmax, p.referencia, p.desvio, p.classe, p.prazo))
  } else {
    (("–", "Nenhum ponto avaliado.", "", "", "", "", ""),)
  }
  let faixas = if r.pontos.len() > 0 { r.pontos.map(p => p.cor) } else { none }
  subtitulo("Pontos avaliados", c)
  tabela(("Nº", "Ponto", "Tmáx", "Referência", "ΔT / % MTA", "Classificação", "Prazo"), linhas,
    (9mm, 1fr, 18mm, 31mm, 23mm, 33mm, 22mm), c, faixas: faixas)

  if r.tmax != none {
    v(2mm)
    par[#text(weight: "bold")[Temperatura máxima nos componentes:] #r.tmax]
  }
  if r.medicoes.len() > 0 {
    v(2mm)
    block(breakable: false, {
      subtitulo("Pontos e linhas de medição", c)
      tabela(("Nome", "Tipo", "Máxima", "Mínima", "Média"), r.medicoes, (1fr, 40mm, 28mm, 28mm, 28mm), c)
    })
  }
  if r.comparacao.len() > 0 {
    v(2mm)
    block(breakable: false, {
      subtitulo("Comparação entre componentes semelhantes", c)
      tabela(("Componente", "Fase / peça", "Tmáx", "ΔT para a referência"), r.comparacao, (1fr, 52mm, 26mm, 38mm), c)
    })
  }
  if r.observacoes.len() > 0 {
    v(2mm)
    subtitulo("Observações", c)
    for o in r.observacoes { block(above: 5pt, below: 0pt, text(size: T.tabela, "• " + o)) }
  }
}

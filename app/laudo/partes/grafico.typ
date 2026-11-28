// Histórico do equipamento: a máxima de cada inspeção no tempo (pontos na cor da severidade), a linha que os
// liga e a reta de tendência tracejada. Só primitivas nativas do Typst (sem pacotes). As posições chegam do
// JSON já entre 0 e 1 nos dois eixos (app/laudo_dados.py, _historico). Rótulos dos eixos em 9 pt.

#let grafico(g, c, altura: 56mm) = layout(tam => {
  let w = tam.width
  let h = altura
  let (me, md, mt, mb) = (40pt, 10pt, 8pt, 20pt)
  let px(x) = me + x * (w - me - md)
  let py(y) = h - mb - y * (h - mt - mb)
  let cinza = rgb(c.cinza)
  box(width: w, height: h, {
    for e in g.eixo_y {
      place(line(start: (me, py(e.y)), end: (w - md, py(e.y)), stroke: 0.4pt + rgb(c.linha)))
      place(dx: 0pt, dy: py(e.y) - 6pt, box(width: me - 5pt, height: 12pt, align(right + horizon, text(size: 9pt, fill: cinza, e.rotulo))))
    }
    for e in g.eixo_x {
      let (dx, lado) = if e.ancora == "inicio" { (px(e.x), left) } else if e.ancora == "fim" { (px(e.x) - 70pt, right) } else { (px(e.x) - 35pt, center) }
      place(dx: dx, dy: h - 12pt, box(width: 70pt, align(lado, text(size: 9pt, fill: cinza, e.rotulo))))
    }
    if g.tendencia != none {
      let t = g.tendencia
      place(line(start: (px(t.x0), py(t.y0)), end: (px(t.x1), py(t.y1)), stroke: (paint: cinza, thickness: 0.8pt, dash: "dashed")))
    }
    for i in range(g.pontos.len() - 1) {
      let a = g.pontos.at(i)
      let b = g.pontos.at(i + 1)
      place(line(start: (px(a.x), py(a.y)), end: (px(b.x), py(b.y)), stroke: 1.2pt + rgb(c.acento)))
    }
    for p in g.pontos {
      place(dx: px(p.x) - 3pt, dy: py(p.y) - 3pt, circle(radius: 3pt, fill: rgb(p.cor), stroke: 0.6pt + white))
    }
  })
})

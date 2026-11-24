// Modelos › Avaliação, parte de cima: a mesma visão da apresentação (pipeline, conjunto de dados, os três
// detectores treinados, o modelo em execução e o desempenho por classe). Só leitura; os números vêm de
// apresentacao/dados/avaliacao/avaliacao.json e a pipeline roda o detector em uso numa foto de teste do dataset.
import { TEXTOS as T } from "../../textos.js";
import { el, api, fmt } from "../base.js";
import { secao } from "../componentes.js";

const G = T.avaliacao.geral;
const SERIES = ["var(--serie-1)", "var(--serie-2)", "var(--serie-3)", "var(--serie-4)"];
const pct = (v) => fmt(v * 100, 1, " %");
const porcento = (v) => `${v * 100}%`;
const FAIXA_CINZA = 20; // °C abaixo da máxima que ainda aparecem em cinza na matriz; mais frio fica preto (o céu)

const medidor = (valor, cor) => el("div", { class: "vg-medidor", "aria-hidden": "true" }, el("i", { style: { width: porcento(Math.max(0, Math.min(1, valor))), background: cor } }));
const indicador = (nome, valor, explica, cor) => el("div", { class: "vg-indicador" },
  el("div", { class: "vg-indicador-cabeca" }, el("span", {}, nome), el("b", {}, pct(valor))), medidor(valor, cor),
  explica ? el("p", { class: "nota" }, explica) : null);

/** Devolve o nó já com o esqueleto; os dados chegam depois. Sem a avaliação na instalação, some. */
export function visaoGeral() {
  const no = el("div", { class: "visao-geral" }, el("div", { class: "esqueleto vg-esqueleto" }));
  api("/api/avaliacao/visao-geral").then((av) => no.replaceChildren(...montar(av))).catch(() => no.remove());
  return no;
}

function montar(av) {
  const f = av.fotos, local = av.treino_local.teste;
  const total = local.acertos + local.perdidos;
  const modelos = av.comparacao.modelos.map((m, i) => ({ ...m, cor: SERIES[i] }));
  const emExecucao = modelos.reduce((a, b) => (b.mAP50 > a.mAP50 ? b : a));
  const diferenca = (emExecucao.mAP50 - Math.min(...modelos.map((m) => m.mAP50))) * 100;

  const figuras = G.etapas.map(() => el("div", { class: "vg-figura esqueleto" }));
  ilustrar(figuras);
  const etapas = el("ol", { class: "vg-etapas" }, ...G.etapas.map((titulo, i) => el("li", { class: "vg-etapa" },
    el("div", { class: "vg-etapa-cabeca" }, el("span", { class: "vg-passo" }, String(i + 1)), el("b", {}, titulo)),
    figuras[i], el("p", { class: "nota" }, G.etapasTexto[i]))));

  const classes = av.classes;
  const destaque = (n, texto) => el("div", { class: "vg-destaque" }, el("b", {}, n), el("span", {}, texto));
  const faixa = (partes) => el("div", { class: "vg-faixa" }, ...partes.map((p) => el("div", { class: "vg-faixa-parte", style: { flexGrow: p.n } },
    el("i", { style: { background: p.cor } }), el("b", {}, String(p.n)), el("span", {}, p.nome))));

  const cartao = (m) => el("article", { class: `vg-modelo${m === emExecucao ? " escolhido" : ""}`, style: { borderTopColor: m.cor } },
    el("div", { class: "vg-modelo-cabeca" }, el("h3", {}, m.nome), m === emExecucao ? el("span", { class: "vg-selo" }, G.emExecucao) : null),
    el("p", { class: "nota" }, G.familia[m.nome] || ""),
    el("div", { class: "vg-numero" }, el("b", {}, pct(m.mAP50)), el("span", {}, "mAP50")),
    medidor(m.mAP50, m.cor),
    indicador(G.precisao, m.precisao, null, m.cor),
    indicador(G.recall, m.revocacao, null, m.cor),
    el("p", { class: "nota vg-rodape" }, G.rodapeModelo(m.acertos, m.acertos + m.perdidos, fmt(m.ms_por_foto, 0))));

  return [
    secao({ titulo: G.pipeline, conteudo: [etapas] }),
    secao({ titulo: G.dados, conteudo: [
      el("div", { class: "vg-destaques" }, destaque(String(f.treino + f.validacao + f.teste), G.imagens), destaque(String(classes.length), G.classes)),
      el("div", { class: "vg-classes" }, ...classes.map((c, i) => el("span", { class: "vg-chave" }, el("i", { style: { background: SERIES[i % SERIES.length] } }), c))),
      el("h4", { class: "vg-sub" }, G.divisao),
      faixa([{ n: f.treino, nome: G.treino, cor: SERIES[0] }, { n: f.validacao, nome: G.validacao, cor: SERIES[1] }, { n: f.teste, nome: G.teste, cor: SERIES[2] }]),
    ] }),
    secao({ titulo: G.treinados, conteudo: [
      el("p", { class: "nota" }, G.treinadosNota(f.teste, total, av.comparacao.onde)),
      el("div", { class: "vg-modelos" }, ...modelos.map(cartao)),
      el("p", { class: "vg-aviso" }, G.diferenca(fmt(diferenca, 1), emExecucao.nome)),
    ] }),
    secao({ titulo: G.execucao, conteudo: [
      el("p", { class: "nota" }, G.execucaoNota(emExecucao.nome, f.teste, total)),
      el("div", { class: "vg-resumo" },
        el("div", {},
          el("p", { class: "vg-heroi" }, String(local.acertos), el("span", {}, ` / ${total}`)),
          el("p", { class: "nota" }, G.detectadas),
          el("div", { class: "vg-casas", role: "img", "aria-label": G.casas(local.acertos, total) }, ...Array.from({ length: total }, (_, i) => el("i", { class: i < local.acertos ? "cheia" : null }))),
          el("div", { class: "vg-classes" },
            el("span", { class: "vg-chave" }, el("i", { class: "vg-casa cheia" }), G.detectada(local.acertos)),
            el("span", { class: "vg-chave" }, el("i", { class: "vg-casa" }), G.naoDetectada(local.perdidos)))),
        el("div", { class: "vg-indicadores" },
          indicador(G.precisao, local.precisao, G.explicaPrecisao, SERIES[0]),
          indicador(G.recall, local.revocacao, G.explicaRecall, SERIES[0]),
          indicador("mAP50", local.mAP50, G.explicaMap, SERIES[0]))),
    ] }),
    secao({ titulo: G.porClasse, conteudo: [colunas(classes, modelos)] }),
    el("p", { class: "nota" }, G.credito),
  ];
}

/** Colunas agrupadas: AP50 de cada modelo em cada classe (o valor exato fica na dica de cada coluna). */
function colunas(classes, modelos) {
  const grupos = classes.map((c) => el("div", { class: "vg-grupo" },
    el("div", { class: "vg-barras" }, ...modelos.map((m) => {
      const v = m.por_classe[c].AP50;
      return el("i", { style: { height: porcento(v), background: m.cor }, title: `${m.nome} · ${c}: ${pct(v)}` });
    })),
    el("span", {}, c)));
  return el("figure", { class: "vg-grafico" },
    el("figcaption", {}, el("b", {}, G.porClasseTitulo), el("p", { class: "nota" }, G.porClasseNota),
      el("div", { class: "vg-classes" }, ...modelos.map((m) => el("span", { class: "vg-chave" }, el("i", { style: { background: m.cor } }), m.nome)))),
    el("div", { class: "vg-colunas" }, el("div", { class: "vg-eixo", "aria-hidden": "true" }, ...["100 %", "75 %", "50 %", "25 %", "0 %"].map((t) => el("span", {}, t))), ...grupos));
}

// ---------------------------------------------------------------- pipeline numa foto de teste
const quadro = (src, extras = []) => el("div", { class: "vg-quadro" }, el("img", { src, alt: "" }), el("div", { class: "vg-camada" }, ...extras));
const caixa = (c, cor) => el("div", { class: "vg-caixa", style: { left: porcento(c[0]), top: porcento(c[1]), width: porcento(c[2] - c[0]), height: porcento(c[3] - c[1]), borderColor: cor } });
const CORES_PECA = { para_raio: SERIES[0], aletas_isoladoras: SERIES[2], terminal_superior: SERIES[1], terminal_inferior: SERIES[3] };

async function ilustrar(figuras) {
  try {
    const r = await api("/api/avaliacao/pipeline");
    const { largura: W, altura: H } = r.matriz;
    figuras[0].replaceChildren(quadro(r.imagem));
    figuras[1].replaceChildren(quadro(r.imagem, r.pecas.map((p) => caixa(p.caixa, CORES_PECA[p.classe] || SERIES[0]))));
    figuras[2].replaceChildren(matriz(r.matriz, r.quente));
    const q = r.quente;
    figuras[3].replaceChildren(quadro(r.imagem, q ? [caixa(q.caixa, "var(--marca-imagem)"),
      el("span", { class: "alvo-quente vg-alvo", style: { left: porcento((q.x + 0.5) / W), top: porcento((q.y + 0.5) / H) } }),
      el("span", { class: "vg-leitura", style: (q.x + 0.5) / W > 0.6 ? { right: `calc(${porcento(1 - (q.x + 0.5) / W)} + var(--e-3))`, top: porcento((q.y + 0.5) / H) } : { left: `calc(${porcento((q.x + 0.5) / W)} + var(--e-3))`, top: porcento((q.y + 0.5) / H) } }, `${fmt(q.t, 1)} °C`)] : []));
    figuras.forEach((f) => f.classList.remove("esqueleto"));
  } catch {
    figuras.forEach((f) => f.remove()); // sem a foto neste computador, as etapas ficam só com o texto
  }
}

/** A matriz em cinza (mais quente, mais claro) e as temperaturas em volta do ponto mais quente. */
function matriz(m, q) {
  const tela = el("canvas", { width: m.largura, height: m.altura });
  const ctx = tela.getContext("2d");
  const pixels = ctx.createImageData(m.largura, m.altura);
  const validos = m.valores.filter((v) => v != null);
  const alto = Math.max(...validos), baixo = Math.max(Math.min(...validos), alto - FAIXA_CINZA);
  m.valores.forEach((v, i) => {
    const g = Math.round(255 * Math.min(1, Math.max(0, ((v ?? baixo) - baixo) / (alto - baixo || 1))));
    pixels.data.set([g, g, g, 255], i * 4);
  });
  ctx.putImageData(pixels, 0, 0);
  const no = el("div", { class: "vg-quadro" }, tela);
  if (!q) return no;
  const celulas = [];
  for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
    const x = Math.min(m.largura - 1, Math.max(0, q.x + dx)), y = Math.min(m.altura - 1, Math.max(0, q.y + dy));
    celulas.push(el("span", { class: dx || dy ? null : "centro" }, fmt(m.valores[y * m.largura + x], 1)));
  }
  no.append(el("div", { class: "vg-camada" },
    el("div", { class: "vg-lupa", style: { left: porcento((q.x - 1) / m.largura), top: porcento((q.y - 1) / m.altura), width: porcento(3 / m.largura), height: porcento(3 / m.altura) } }),
    el("div", { class: "vg-numeros", style: q.x / m.largura > 0.5 ? { left: "var(--e-2)" } : { right: "var(--e-2)" }, "aria-label": G.numerosDoPonto }, ...celulas)));
  return no;
}

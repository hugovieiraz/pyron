// Modelos › Em uso: o modelo térmico (para-raios + pontos quentes) e, ao lado, o detalhe dele. Só aparecem os que
// o servidor marca como principais (`principal`): a regra sozinha, o SAM 2 e o modelo treinado sem os pontos
// quentes saíram da escolha em 31/10/2026. A versão rápida (INT8) é uma opção no detalhe do original.
import { TEXTOS as T } from "../../textos.js";
import { el, icone, api, json, fmt } from "../base.js";
import { botao, tabela, secao, avisar, ocupado, estadoVazio } from "../componentes.js";
import { nomeClasse } from "../situacao.js";

const M = T.modelos;

/** Original → versão rápida (e o mesmo para a combinação com os pontos quentes). */
function mapaRapidas(modelos) {
  const rapidas = new Map();
  for (const m of modelos) {
    const origem = m.cartao?.otimizacao?.origem;
    if (!origem) continue;
    rapidas.set(origem, m);
    const comb = modelos.find((x) => x.id === `${m.id}+pontos-quentes`);
    if (comb) rapidas.set(`${origem}+pontos-quentes`, { ...comb, cartao: { ...comb.cartao, otimizacao: m.cartao.otimizacao } });
  }
  return rapidas;
}

/** O recomendado: a IA treinada junto com a regra dos pontos quentes (diz a peça e liga o calor a ela). */
const recomendadoDe = (lista) => lista.find((m) => m.tipo === "combinado" && m.id.endsWith("+pontos-quentes") && m.disponivel !== false) || null;

export async function montar(no) {
  let dados = await api("/api/modelos");
  const medicao = await api("/api/medicao/estado?leve=1").catch(() => null); // sem ele, a lista de modelos usados sai sem a situação
  const geral = await api("/api/avaliacao/visao-geral").catch(() => null); // Faster R-CNN e YOLO, treinados para comparar
  let escolhido = null;
  const corpo = el("div", { class: "corpo-lista com-lado" });
  const area = el("div", { class: "area-lista" });
  const lado = el("aside", { class: "painel-lateral", "aria-label": M.detalhe });
  const instalar = el("input", { type: "file", accept: ".zip", hidden: true, onchange: () => { instalarModelo(instalar.files[0]); instalar.value = ""; } });
  // onde o modelo em uso roda: na placa, preparando a placa (TensorRT monta o motor uma vez) ou no processador
  const onde = el("p", { class: "nota", role: "status" });
  const desenharOnde = () => {
    const p = dados.placa;
    onde.textContent = !p ? "" : p.onde === "placa" ? M.ondePlaca(p.placa) : p.onde === "carregando" ? M.preparandoPlaca(p.acelerador) : M.ondeCpu;
  };
  desenharOnde();
  const relogio = setInterval(async () => {
    if (dados.placa?.onde !== "carregando") return;
    try { dados = await api("/api/modelos"); desenharOnde(); } catch { /* a faixa de conexão avisa */ }
  }, 5000);
  const { por, nomes, destaque } = M.creditos;
  const creditos = el("p", { class: "creditos" }, el("span", { class: "por" }, por),
    nomes.map((n, i) => el("b", { class: i === destaque ? "destaque" : null }, n)));
  no.append(el("div", { class: "barra-lista" }, creditos, el("span", { class: "empurrar" }), onde,
    botao({ texto: M.instalar, icone: "importar", title: M.instalarDica, onclick: () => instalar.click() }), instalar), corpo);
  corpo.append(area, lado);
  desenhar();

  function desenhar() {
    const rapidas = mapaRapidas(dados.modelos);
    // a rápida some da lista quando o original dela está na lista (vira opção no detalhe dele)
    const ehRapida = (m) => [...rapidas.entries()].some(([origem, r]) => r.id === m.id && dados.modelos.some((x) => x.id === origem && x.principal));
    const lista = dados.modelos.filter((m) => m.principal && !ehRapida(m));
    const recomendado = recomendadoDe(lista);
    // o em uso conta para o original quando a versão rápida está ativa
    const emUso = (m) => m.id === dados.ativo || rapidas.get(m.id)?.id === dados.ativo;
    if (!escolhido || !lista.some((m) => m.id === escolhido)) escolhido = (lista.find(emUso) || recomendado || lista[0])?.id;
    if (!lista.length) { area.replaceChildren(estadoVazio({ ilustracao: "modelos", titulo: M.vazioTitulo, texto: M.vazioTexto })); lado.replaceChildren(); return; }
    area.replaceChildren(tabela({
      rotulo: M.aba.emuso,
      colunas: [
        { chave: "nome", titulo: M.colModelo, link: true, celula: (m) => [el("span", { class: "corta", title: m.nome }, m.nome), el("span", { class: "sub corta", title: m.arquitetura }, m.arquitetura)] },
        { chave: "tipo", titulo: M.colTipo, celula: (m) => M.tipos[m.tipo] || M.tipos.aprendizado },
        { chave: "pecas", titulo: M.colPecas, classe: "num", celula: (m) => String(m.classes.length) },
        { chave: "situacao", titulo: M.colSituacao, celula: (m) => situacao(m, emUso(m), m.id === recomendado?.id) },
      ],
      linhas: lista,
      selecionada: (m) => m.id === escolhido,
      aoEscolher: (m) => { escolhido = m.id; desenhar(); },
    }), modelosUsados(), outrosModelos(lista, ehRapida));
    desenharLado(lista.find((m) => m.id === escolhido), rapidas.get(escolhido), emUso, recomendado);
  }

  /** Todos os modelos que o Pyron roda, além do detector: onde cada um entra, a licença e se está instalado. */
  function modelosUsados() {
    const ativo = dados.modelos.find((m) => m.id === dados.ativo);
    const U = M.usadosLista;
    const ok = (sim) => (medicao == null ? T.geral.semValor : sim ? M.estaInstalado : M.naoInstalado);
    const linhas = [
      ativo && { id: "detector", nome: ativo.nome, onde: M.ondeDetector, licenca: /RF-DETR/.test(ativo.arquitetura || ativo.nome) ? "Apache 2.0" : M.regraPropria, situacao: M.emUso },
      { id: "ocr", nome: U.ocr[0], onde: U.ocr[1], licenca: U.ocr[2], situacao: M.carregaQuandoPrecisa },
      { id: "sam", nome: U.sam[0], onde: U.sam[1], licenca: U.sam[2], situacao: ok(medicao?.contorno?.small) },
      { id: "da3", nome: U.da3[0], onde: U.da3[1], licenca: U.da3[2], situacao: ok(medicao?.profundidade?.da3) },
      { id: "moge", nome: U.moge[0], onde: U.moge[1], licenca: U.moge[2], situacao: ok(medicao?.modelos?.find((m) => m.id === "moge")?.instalado) },
    ].filter(Boolean);
    return secao({ titulo: M.usados, qtd: linhas.length, conteudo: [tabela({
      rotulo: M.usados,
      colunas: [
        { chave: "nome", titulo: M.colModelo, celula: (l) => el("span", { class: "corta", title: l.nome }, l.nome) },
        { chave: "onde", titulo: M.colOnde, celula: (l) => l.onde },
        { chave: "licenca", titulo: M.colLicenca, celula: (l) => l.licenca },
        { chave: "situacao", titulo: M.colSituacao, celula: (l) => l.situacao },
      ],
      linhas,
    })] });
  }

  /** Os outros detectores treinados ou instalados, só para mostrar (sem escolher): as análises usam o de cima. */
  function outrosModelos(lista, ehRapida) {
    const comparados = (geral?.comparacao?.modelos || []).filter((m) => !/RF-DETR/.test(m.nome))
      .map((m) => ({ id: m.nome, nome: m.nome, descricao: `${T.avaliacao.geral.familia[m.nome] || ""} mAP50 ${fmt(m.mAP50 * 100, 1, " %")} no teste.`.trim() }));
    const instalados = dados.modelos.filter((m) => !lista.includes(m) && !ehRapida(m) && m.disponivel !== false)
      .map((m) => ({ id: m.id, nome: m.nome, descricao: m.arquitetura || M.tipos[m.tipo] || "" }));
    const linhas = [...comparados, ...instalados];
    if (!linhas.length) return null;
    return secao({ titulo: M.outros, qtd: linhas.length, conteudo: [el("p", { class: "nota" }, M.outrosNota), tabela({
      rotulo: M.outros,
      colunas: [
        { chave: "nome", titulo: M.colModelo, celula: (l) => el("span", { class: "corta", title: l.nome }, l.nome) },
        { chave: "descricao", titulo: M.colDescricao, celula: (l) => l.descricao },
        { chave: "situacao", titulo: M.colSituacao, celula: () => el("span", { class: "fraco" }, M.foraDeUso) },
      ],
      linhas,
    })] });
  }

  function situacao(m, usado, recomendado) {
    if (m.disponivel === false) return el("span", { class: "fraco" }, M.naoInstalado);
    return el("div", { class: "celula-sev" }, usado ? el("span", { class: "em-uso" }, icone("check", "ic p"), M.emUso) : null,
      recomendado ? el("span", { class: "chip-recomendado", title: M.recomendadoDica }, M.recomendado) : null);
  }

  function desenharLado(m, rapida, emUso, recomendado) {
    if (!m) { lado.replaceChildren(); return; }
    const c = m.cartao || {};
    const usar = (alvo, b) => ocupado(b, async () => {
      try {
        dados = await api("/api/modelos/ativo", json("PUT", { id: alvo.id }));
        avisar(M.passaASer(alvo.nome));
        desenhar();
      } catch (e) { avisar(e.message, { erro: true }); }
    });
    const treino = typeof c.treino === "string" ? c.treino : c.treino ? Object.values(c.treino).join(", ") : null;
    const metricas = c.metricas ? Object.entries(c.metricas).map(([k, v]) => [k, typeof v === "number" ? fmt(v, v < 1 && v > 0 ? 3 : 2) : v ?? T.geral.semValor]) : [];
    const o = rapida?.cartao?.otimizacao;
    const acao = m.disponivel === false
      ? el("p", { class: "fraco" }, M.naoInstaladoTexto)
      : emUso(m) && dados.ativo === m.id ? el("p", { class: "em-uso" }, icone("check", "ic p"), M.emUsoTexto)
        : botao({ texto: rapida && dados.ativo === rapida.id ? M.usarNormal : M.usar, variante: "primario", onclick: (ev) => usar(m, ev.currentTarget) });
    const blocoRapida = o ? secao({ titulo: M.rapida, conteudo: [
      el("p", {}, M.rapidaInfo(o.tempo_ms, o.tempo_original_ms, fmt(o.tamanho_mb, 1), fmt(o.tamanho_original_mb, 1))),
      o.teste && o.teste_original ? el("p", { class: "nota" }, M.rapidaAcerto(fmt(o.teste_original.mAP50, 3), fmt(o.teste.mAP50, 3))) : null,
      el("div", { class: "grupo-btn" }, dados.ativo === rapida.id ? el("span", { class: "em-uso" }, icone("check", "ic p"), M.emUso)
        : botao({ texto: M.usarRapida, compacto: true, onclick: (ev) => usar(rapida, ev.currentTarget) })),
    ] }) : null;
    lado.replaceChildren(...[
      el("div", { class: "cab-lado cab-modelo" },
        el("div", { class: "titulo-lado" }, el("h2", {}, m.nome), el("p", { class: "nota" }, `${M.tipos[m.tipo] || M.tipos.aprendizado}, ${M.versao(m.versao)}`),
          m.id === recomendado?.id ? el("span", { class: "chip-recomendado" }, M.recomendado) : null),
        el("p", {}, m.descricao),
        el("div", { class: "fichas-classes" }, m.classes.map((cl) => el("span", { class: "ficha-classe" }, m.nomes?.[cl] || nomeClasse(cl)))),
        el("div", { class: "grupo-btn" }, acao)),
      treino || metricas.length ? secao({ titulo: M.desempenho, conteudo: [
        treino ? el("p", {}, treino) : null,
        metricas.length ? el("dl", { class: "pares" }, metricas.flatMap(([k, v]) => [el("dt", {}, k), el("dd", { class: "num" }, String(v))])) : null,
      ] }) : null,
      blocoRapida,
      c.vantagens?.length ? secao({ titulo: M.vantagens, aberta: false, conteudo: [el("ul", { class: "lista-avisos" }, c.vantagens.map((v) => el("li", {}, v)))] }) : null,
      c.limitacoes?.length ? secao({ titulo: M.limitacoes, aberta: false, conteudo: [el("ul", { class: "lista-avisos" }, c.limitacoes.map((v) => el("li", {}, v)))] }) : null,
    ].filter(Boolean));
  }

  async function instalarModelo(arquivo) {
    if (!arquivo) return;
    const envio = new FormData();
    envio.append("arquivo", arquivo);
    try {
      const r = await api("/api/modelos/instalar", { method: "POST", body: envio });
      dados = { ...dados, ativo: r.ativo, modelos: r.modelos };
      escolhido = r.id;
      avisar(M.instalado(r.id));
      desenhar();
    } catch (e) { avisar(e.message, { erro: true }); }
  }
  return () => clearInterval(relogio);
}

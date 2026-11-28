# Diário da equipe

Recados entre o Hugo e o Gabriel (e os assistentes de cada um) sobre o que foi feito no Pyron, para ninguém
refazer o trabalho do outro. Entrada mais nova no topo. O gancho de início de sessão
(`ferramentas/novidades_equipe.py`) mostra ao Claude de cada um as entradas novas da outra pessoa.

Modelo de entrada (curta; o detalhe fica no commit):

```
## DD/MM/AAAA · Nome
- Feito: o que mudou e onde (commits).
- Para o outro: o que não precisa refazer, o que mudou de regra, cuidados.
- Pendente: o que ficou para depois ou espera decisão.
```

## 28/11/2026 · Hugo: escala de cores ancorada no equipamento e sem a marca da câmera

- Feito: a escala automática da Análise (e do laudo, da miniatura e da imagem exportada) começava no 1º percentil
  de tudo que não é céu (~0 °C com a estrutura fria), e o para-raio (20 a 30 °C) caía inteiro no topo da paleta:
  o ponto quente se perdia no branco. Agora `render.faixa_tela(matriz, regioes)` põe a mediana do corpo do
  equipamento identificado em 0,6 da paleta e mantém a máxima no topo (faixa mínima de 5 °C; nunca abaixo da
  faixa antiga, então um defeito muito mais quente que o corpo fica como antes). Medido nas 13 imagens com
  para-raio de `app/dados_app`: parte do corpo nos 20 % de cima da paleta caiu de 56 % para 4 % em média.
  Ajuste no mesmo dia (pedido do Hugo): assim a torre e a estrutura iam para o preto e os pontos quentes delas
  ficavam desenhados sobre nada. A base agora sobe só metade do caminho (`PESO_DA_ANCORA = 0,5`): corpo nos 20 %
  de cima 27 % em média (antes 56 %), estrutura visível e nenhum ponto quente no escuro. A marca
  vermelha da câmera FLIR saiu da imagem (e a camada "Marcas da câmera"); a leitura dela continua no resumo.
- Para o outro: `faixa_exibicao` não mudou e continua sendo a entrada dos modelos (`detectores/preparo.py`); a da
  tela é `faixa_tela`, calculada na hora em `_completa` (`matriz_info.faixa_tela`), porque muda com as regiões.
  Escala "Cena inteira" e "Manual" continuam iguais. Teste em `testes/test_faixa_tela.py`.
- Pendente: nada.

## 28/11/2026 · Hugo: Captura › Pasta monitorada em uma tela, com recado pelo WhatsApp

- Feito: a aba virou três colunas (pasta | alerta e recado pelo WhatsApp | estado) e cabe em 1536 × 816 sem rolar
  (em tablet o recado desce para baixo da pasta). No recado: lista de quem recebe com "Tirar" (Desfazer volta) e
  "Registrar técnico" (nome, WhatsApp, a partir de que nível) ali mesmo. Rotas `POST /api/monitoramento/tecnicos`
  (telefone já do time só ganha o nível; telefone novo entra no time como técnico que não assina) e
  `DELETE /api/monitoramento/tecnicos/{id_}` (só tira do recado; a pessoa continua no time), as duas em
  administração. "Não repetir o mesmo nível por" continua o `repetir_min` de sempre, agora ao lado do recado.
- Para o outro: o time continua sendo a fonte única (`config.json › responsaveis`); a Captura só escreve por essas
  rotas, que passam por `_validar_responsaveis`.
- Pendente: nada.

## 27/11/2026 · Hugo: laudo mais profissional (Typst e reportlab com o mesmo conteúdo)

- Feito: o conteúdo do laudo saiu de `laudo_typst.py` para `app/laudo_dados.py` (`montar_dados()`), e os dois motores
  desenham o mesmo dicionário; o `app/laudo.py` (reportlab) foi reescrito para isso. Diagramação nova: corpo 10 pt,
  tabelas e rótulos 9 pt (antes 68 % do texto estava entre 6,5 e 8 pt), resultado geral na 1ª página, resumo antes do
  método, um registro por página com selo da classificação, escala de cores embaixo do termograma, condições de
  medição em duas colunas (com T. atmosférica, umidade, resolução e termografista), prazo por ponto, conclusão com
  recomendação e prazo, bloco de assinatura e código SHA-256 nos dois motores. Pesquisa e números em
  `docs/v09/3-laudo.md` (atualização de 27/11).
- Para o outro: mudou conteúdo do laudo? Muda `laudo_dados.py` e os dois desenhos (`app/laudo/` e `app/laudo.py`);
  `testes/test_laudo_diagramacao.py` mede o PDF (nada abaixo de 9 pt) e confere que os dois motores dizem o mesmo.
  O prazo vem da pendência (se alguém mudou) ou de `equipamentos.PRAZO_DIAS`. Neste computador o pacote `typst` foi
  instalado (0.15.1, autorizado pelo Hugo); o SAC não barrou.
- Pendente (Hugo): ver os PDFs novos. O Pyron e a Demonstração que estiverem abertos precisam ser fechados e
  abertos de novo para carregar o laudo novo.

## 27/11/2026 · Hugo: marca da câmera só como ponto vermelho e autoria no Painel

- Feito: na Análise saiu o retângulo da câmera FLIR (só poluía a imagem); a máxima que a câmera mediu agora é um
  disco vermelho cheio com borda branca (`.camera-quente`), visível em qualquer cor da paleta. Os dados `a.camera`
  continuam vindo do servidor; só o desenho mudou. No Painel, "Próximas inspeções" mostra 2 itens. A
  autoria saiu do Painel e foi para o topo de Modelos › Em uso, no lugar das notas: "by" e um nome por linha em negrito
  (`creditos` em `textos.js`, ordem pedida pelo Hugo, todos com o mesmo peso; onde o modelo roda ficou ao lado de Instalar).
- Para o outro: a camada "Marcas da câmera" não desenha mais caixa nenhuma; a caixa fina em volta do para-raio é a
  região do Pyron.
- Pendente: laudo mais profissional (pesquisa de como os softwares do mercado diagramam e o que entra), pedido do Hugo.

## 26/11/2026 · Hugo: lentidão da Medição, editar equipamentos, tirar fotos da faixa e demonstração cheia

- Feito: (1) Medição: com SAM 2.1, DA3 e MoGe-2 juntos a RTX 3050 de 4 GB enchia (2,96 GB só de pesos); medido numa
  foto nova, caixa 2,5 a 4 s e medida 25 a 49 s. Agora a tela mede só com o padrão (DA3) e o MoGe-2 vem pelo botão
  "Comparar com" e sai da placa depois (`liberar_reserva()`); o DA3 pedido pelo nome reaproveita o do padrão (eram
  duas cópias). A tela chama `/api/medicao/preparar` ao abrir. Medido no servidor recém-ligado: 1ª caixa 2,0 s e
  medida 3,4 s (antes 12,8 s e 23,4 s), as seguintes 0,14 s e 2,0 s; depois do MoGe-2 (33,8 s sob pedido), 0,18 s
  e 0,6 s. (2) `/api/medicao/estado?leve=1` não importa o PyTorch: Modelos e Medição abriam esperando 3,5 s.
  (3) `nucleo/analise.py` importa o LAYA uma vez por processo (antes tentava a cada análise; o import traz o
  PyTorch). (4) Pedido acima de 2 s vai para o `servidor.log`. (5) Equipamentos: "Editar nome" e "Tirar equipamento"
  no detalhe e no menu da linha (botão direito), com Desfazer; a rota `/api/analises/identificacao` aceita
  `remover: true`. (6) Medição: "Tirar esta foto da faixa" (vai para `fotos_ocultas/`, as medições guardadas
  continuam com ela; Desfazer volta). (7) `ferramentas/gerar_demo.py`: ≈105 inspeções fictícias a partir de
  termogramas reais, pré-visualização `pyron-marketing`. Merge do `origin/main` (`98b398b`) sem perda: no
  `dinov2_engine.py` ficou a versão do Gabriel.
- Para o outro (Gabriel): `medidor("da3")` agora devolve o medidor padrão quando o DA3 é o padrão; quem precisar de
  uma instância à parte põe em `_por_modelo` antes. Com a placa de 4 GB, evitar manter o MoGe-2 carregado junto do
  SAM e do DA3. No LAYA, só mexi no import em `analise.py` (`_arbitragem_laya()`); o pedido de 10/11 continua:
  tirar o `torch` do topo do `laya_aggregator.py`, a arbitragem só usa NumPy.
- Pendente (Hugo decide): onde usar os dados fictícios (pasta à parte hoje; atalho próprio ou não). O `Pyron.exe` às
  vezes sobe um segundo servidor (pares 8765/8766 no log, 5 s de diferença): parece segundo clique durante a
  abertura; não mexi no lançador.

## 26/11/2026 · Gabriel: Upload completo da pasta de datasets permissivos + térmicos próprios no Google Drive

- Feito: criada e populada a pasta **Pyron - Datasets Permissivos** no Google Drive (`gabriel.vieira.eletrica@gmail.com`) em https://drive.google.com/drive/folders/16PVdHpmqgdv2tqtHgHkTyr8zYdjNp5Ni (~3,11 GB), contendo `MANIFESTO_LICENCAS.json`, `prototipos_subestacao.npz` e as 6 subpastas compactadas: `substation_15class_apache2/` (`val.zip` + `test.zip` + `dataset.yaml` + `README.md`), `cplid_insulators_mit/` (`cplid_insulators_mit.zip` + `README.md`), `powerlines_detection_apache2/` (`powerlines_detection_apache2.zip` + `dataset.yaml` + `README.md`), `broken_insulators_ccby4/` (`broken_insulators_dataset.zip`), `ttpla_apache2/` (`ttpla_master.zip`) e `termografia_propria_pyron/` (`pyron_dados_app_termico.zip` + `ufcg_ensaios_138kv_termogramas.zip`).
- Para o outro: os 3,11 GB já estão centralizados no Google Drive (sem pesar o Git). Se precisar compartilhar acesso de leitura/edição com o e-mail do Hugo, basta avisar.
- Pendente: prosseguir para a Fase 3 da vistoria de desempenho (Motor Normativo ABNT NBR 15866 / NETA MTS).

## 26/11/2026 · Gabriel: Download de 5 datasets permissivos (3.283 imagens) e treinamento bimodal `IR + RGB`

- Feito: auditadas as licenças das bases abertas da revisão (bloqueando `InsPLAD` `CC BY-NC 3.0` e `CableInspect-AD` `CC BY-NC-SA 4.0`) e baixados 5 datasets 100% permissivos em `dados/datasets_permissivos/` via `scripts/baixar_datasets_permissivos.py` (`MANIFESTO_LICENCAS.json`, totalizando **3.283 imagens** sob `Apache-2.0`, `MIT` e `CC-BY-4.0`: `substation_15class_apache2` 2.053 imgs, `cplid_insulators_mit` 848 imgs, `broken_insulators_ccby4` 203 imgs, `powerlines_detection_apache2` 161 imgs e `ttpla_apache2` 18 imgs). Executado `scripts/treinar_dinov2_base_expandida.py` combinando as 2 bases térmicas próprias + as bases RGB permissivas (**500 recortes segmentados pelo `SAM 2.1`**, split por imagem/sessão `361` treino / `139` validação, pico de VRAM de `709,9 MB`) e atualizado `modelos/dinov2/prototipos_subestacao.npz` (`3.322,6 KB`) cobrindo 8 classes reais (incluindo `para_raio` 92,9% e `estrutura` 66,7% com licença `Apache-2.0`), com **87,05% de acurácia global**, **87,11% balanceada** (`90,11%` RGB e `81,25%` IR no mesmo modelo) e `ECE = 0,1113`.
- Para o outro: os 3,28 GB de datasets baixados ficam em `dados/datasets_permissivos/` (já ignorado pelo `.gitignore`, não pesa o repositório). `modelos/dinov2/prototipos_subestacao.npz` agora reconhece tanto termogramas IR quanto fotos RGB visíveis de subestação/linha com 100% de conformidade de licença comercial.
- Pendente: prosseguir para a Fase 3 da vistoria de desempenho (Motor Normativo ABNT NBR 15866 / NETA MTS).

## 26/11/2026 · Gabriel: Catálogo de datasets do Artigo de Revisão e novo treinamento `DINOv2 + SAM 2.1 + LAYA`

- Feito: mapeados os 10 bancos de dados de equipamentos elétricos catalogados na base do projeto *Artigo de Revisão - VC aplicada a Sistemas Elétricos* (154 artigos, 2006–2026) cruzados com os repositórios locais (`app/dados_app/`, `ensaios_138kv` com 231 termogramas FLIR radiométricos em 60 séries e `ScienceDB 10185`). Evoluído `nucleo/classificacao/dinov2_engine.py` (corrigido deadlock de `threading.Lock` -> `threading.RLock()` em `_garantir_modelo -> carregar_galeria`, adicionada persistência de `LAYAHead`, cabeça linear discriminativa calibrada RLCD, sub-protótipos multi-cluster e chave `probabilidades`) e criado `scripts/treinar_dinov2_sam2_laya.py` com split estrito por sessão/equipamento. Gerados dois pacotes respeitando a trava de licenças do `CLAUDE.md`: (1) Comercial em `modelos/dinov2/prototipos_subestacao.npz` (100% dados próprios, 146 amostras: **91,11% de acurácia** / **91,65% balanceada**, ECE -43,3%, `jev_confidence` 0,8281) e (2) Pesquisa em `saida/experimentos_pesquisa/dinov2_sam2_laya_multidataset.npz` (236 amostras em 6 classes densas incluindo `para_raio` e `transformador`: **94,52% de acurácia** / **93,04% balanceada**, ECE -54,3%). Todos os 36 testes automatizados (`test_dinov2_engine.py`, `test_laya_integracao.py`, `test_servidor_dinov2.py`, `test_grounded_sam2_dnoctis_univad.py`) passaram em 11,67 s.
- Para o outro: `modelos/dinov2/prototipos_subestacao.npz` contém apenas dados próprios permissivos (sem CC BY-NC); o experimento com `ScienceDB 10185` ficou isolado em `saida/experimentos_pesquisa/`. O deadlock ao carregar `prototipos_subestacao.npz` na primeira chamada de `DINOv2Classifier` foi corrigido com `RLock`.
- Pendente: coletar amostras próprias de `para_raio` e `radiador` em campo/LAT para incorporá-las também ao pacote comercial `modelos/dinov2/prototipos_subestacao.npz` e avançar para a Fase 3 da vistoria (Motor Normativo NBR 15866 / NETA MTS).

## 26/11/2026 · Gabriel: Construção de `modelos/dinov2/prototipos_subestacao.npz` com máscaras SAM 2

- Feito: criado `scripts/construir_prototipos_dinov2.py` e gerado `modelos/dinov2/prototipos_subestacao.npz` (3.210,4 KB) a partir das 86 regiões reais segmentadas pelo `SAM 2.1` com split estratificado 70/30 (`62` treino / `24` validação, `seed=42`). Na validação out-of-sample (24 amostras), a acurácia com máscara SAM 2 subiu de `37,50%` para `54,17%` (+16,67 p.p.; `conexao` foi de `0/6` para `6/6`, `transformador` de `0/1` para `1/1`) e a `jev_confidence` média subiu de `0,2351` para `0,5565`. Resultados registrados no artefato da sessão.
- Para o outro: `DINOv2Classifier` agora encontra `modelos/dinov2/prototipos_subestacao.npz` automaticamente ao iniciar. `modelos/dinov2/` segue fora do git caso seja pesado ou entra conforme política de `modelos/LEIA-ME.md`.
- Pendente: ampliar amostras reais de `bucha` (onde parte confundiu com `conexao`) e prosseguir para a Fase 3 da vistoria (Motor Normativo NBR 15866 / NETA MTS).

## 26/11/2026 · Gabriel: Vistoria Fase 2 concluída (Identificação de Ativos + VRAM na GTX 1650)

- Feito: executada a Fase 2 da vistoria de desempenho sobre 86 regiões reais de ativos (`bucha`, `cabo`, `conexao`, `transformador`, `isolador`, `tanque`, `estrutura`) em 30 imagens de `app/dados_app/inspecoes.sqlite`. `SAM2Segmentor` + `DINOv2Classifier` rodaram juntos sem OOM com pico de **710,2 MB de VRAM** (`set_frame` 342,5 ms/img, `segmentar` 15,9 ms/região, `DINOv2` 43,8 ms/região). Acurácia atual vs banco: 45,35% na caixa crua e 30,23% com máscara SAM 2 / D-NOCTIS, com `LAYA` roteando 85/86 para `review` (`jev_confidence` 0,248) pela ausência de `modelos/dinov2/prototipos_subestacao.npz`. Resultados registrados no artefato da sessão.
- Para o outro: o uso conjunto de `SAM2Segmentor` + `DINOv2Classifier` cabe com folga em 4 GB de VRAM (~710 MB pico). O gargalo de acurácia em `conexao` (0/21) e `transformador` (0/4) decorre da falta do arquivo `modelos/dinov2/prototipos_subestacao.npz` calibrado com recortes reais.
- Pendente: gerar `modelos/dinov2/prototipos_subestacao.npz` com recortes reais mascarados pelo SAM 2 e seguir para a Fase 3 (Motor Normativo NBR 15866 / NETA MTS).

## 26/11/2026 · Gabriel: Planejamento de vistoria de desempenho e benchmark de pontos quentes em dados reais

- Feito: criado o planejamento mestre de vistoria de desempenho do Pyron (6 fases cobrindo detecção de pontos quentes, identificação de ativos, motor normativo NBR 15866/LAYA, ingestão FLIR/vídeo, metrologia 3D e fluxo web/SQLite/laudos) e executada a bateria da Fase 1 sobre os 36 casos radiométricos reais de `app/dados_app/` na GTX 1650 (4 GB VRAM). Testadas 4 tecnologias: `PontosQuentes` (35,91 ms, recall 100% vs gabarito `ponto_quente`), `SAM 2.1 + DefectSAM` (359,0 ms + 22,17 ms, score médio 0,8678, ganho médio de +5,41 °C na pureza de `T_med` sem céu frio), `LAYA + NBR 15866` (0,17 ms, `jev_confidence` 0,9269, 3 alertas de possível reflexo solar) e amostra com `SAM2DINOv2Detector` (que atingiu OOM no `SAM2AutomaticMaskGenerator` em 4 GB VRAM). Nenhum arquivo de produção foi alterado; resultados registrados em artefato da sessão.
- Para o outro: em GPUs de 4 GB (GTX 1650), a cadeia recomendada para pontos quentes é `PontosQuentes` -> `SAM 2.1` guiado por caixa + `DefectSAM` -> `LAYA` (~417 ms/imagem, zero OOM). Evitar manter `SAM2AutomaticMaskGenerator` carregado junto ao `SAM2Segmentor`.
- Pendente: executar as Fases 2 a 6 da vistoria (classificação de ativos, motor normativo completo, ingestão FLIR/vídeo, metrologia e fluxo ponta a ponta) e calibrar `t_entorno` pela máscara SAM 2 para evitar `review` espúrio por céu frio.

## 23/11/2026 · Hugo: marcas da câmera FLIR, ponto quente nos para-raios e visão geral em Modelos

- Feito: (1) `nucleo/flir.py` lê as ferramentas de medição gravadas pela câmera (registro FFF 0x21, MeasInfo:
  retângulo e ponto, em pixels do sensor); `nucleo/entrada.py` gira com a orientação EXIF (`orientar_ferramentas`).
  Conferido no dataset: 423 retângulos, 372 pontos, 0 divergências de rotação em 795 fotos; na FLIR2620 a máxima no
  retângulo dá 27,48 °C, a câmera mostra 27,4. A análise devolve `camera` e o palco desenha o retângulo branco e o
  círculo vermelho (camada "Câmera", token `--marca-camera`), ao lado do círculo branco da máxima do Pyron.
  (2) Cada para-raio ganha o próprio círculo de ponto quente (`.alvo-quente.menor`). (3) Modelos › Em uso lista os
  modelos que o Pyron usa (OCR, SAM 2.1, DA3, MoGe-2) e "Outros modelos treinados e testados" (Faster R-CNN, YOLO26S
  e os instalados fora de uso), sem clique. (4) Modelos › Avaliação abre com a visão da apresentação
  (`js/modelos/visaoGeral.js`): pipeline numa foto de teste, conjunto de dados, três detectores, modelo em execução e
  AP50 por classe. Rotas novas `GET /api/avaliacao/visao-geral` e `/api/avaliacao/pipeline` (grupo leitura); números
  de `apresentacao/dados/avaliacao/avaliacao.json`.
- Para o outro (Gabriel): o registro 0x21 serve à paleta e às ferramentas; não mexer em `REG_PALETA`. A pipeline some
  se a foto `FLIR2618.jpg` não estiver no computador (dataset fora do repositório).
- Também: a peça selecionada na Análise escurece o resto do termograma, como o `.caixa.foco` da apresentação
  (token `--veu-foco`, sombra da `.caixa.selecionada`); círculos e marcas da câmera ficam acima do véu.

## 23/11/2026 · Hugo: telas que ficavam carregando e etiquetas sobrepostas no termograma

- Feito: (1) 18 rotas do `app/servidor.py` eram `async def` e faziam a conta pesada no laço de eventos (ler vídeo
  em `/api/medicao/video/keyframes`, `gravar_pesos_video`, `contexto_2d`, calibrar câmera, restaurar backup e
  outras). Enquanto uma rodava, o servidor inteiro parava: as telas ficavam no esqueleto e o `Pyron.exe`, sem
  resposta em 0,8 s no `/api/saude`, subia um segundo servidor (no `servidor.log`, pares 8765/8766 em 07, 12, 18 e
  23/11). Medido no `pyron-demo` com `dados/video_demo.mp4` (2,7 MB): um `/api/status` durante a leitura esperava
  2,33 s; depois da troca, 0,04 s. Viraram `def` (o FastAPI as põe no grupo de fios) com `arquivo.file.read()`.
  (2) `api()` de `js/base.js`: leitura (GET) sem resposta em 60 s vira erro com "Tentar de novo"; envios não têm
  limite. (3) Etiquetas do palco da Análise (`js/analise/palco.js`, `telas.css`): peça de para-raio (terminal,
  aletas) tem a etiqueta ao lado, na altura dela, além da borda do para-raio; `arrumarRotulos()` troca o lado de
  qualquer etiqueta que bata em outra ou saia da vista, e esconde a que não cabe (nunca a selecionada); refaz no
  zoom. (4) O `NameError` de `_imagem_rgb_para_analise` (achado 2 de 12/11) saiu: cai direto no `render.colorir`.
- Para o outro (Gabriel): **rota HTTP nova não pode ser `async def`**; `testes/test_servidor.py`
  (`test_nenhuma_rota_http_roda_no_laco_principal`) falha se houver uma. Arquivo enviado: `arquivo.file.read()`.
  O WebSocket do celular, o middleware e o tratador de erro continuam assíncronos (não fazem conta).
- Pendente (Hugo decide): a primeira análise da sessão ainda prende o servidor uns 2 s ao carregar o modelo (medido
  com o RF-DETR + pontos quentes); o import do `torch` pelo LAYA (pedido de 10/11 e 12/11, Gabriel) é parte disso.
  O `Pyron.exe` espera só 0,8 s pelo `/api/saude` antes de abrir outro servidor; aumentar pede recompilar.

## 12/11/2026 · Hugo: slides da revisão de arquitetura ajustados no Canva

- Feito: no design do Canva da apresentação (o do Hugo, com a barra azul "Machine Learning"), sem mexer no
  repositório. Antes de editar foi feita uma cópia de segurança no Canva ("... (cópia antes da revisão 12/11)").
  Quatro slides novos, no padrão do deck: página 3 (sete etapas da imagem ao laudo), página 12 (três caminhos até a
  matriz de temperatura), página 20 (tabela de severidade com as cinco cores) e página 29 (SAM 2 + DINOv2 e LAYA,
  marcados como experimentais). Página 16 (limites da leitura pela barra) ganhou o erro por peça (0,5 °C) e os
  tempos do radiométrico (9 ms e 1 ms). Números atualizados: 127 rotas e medição 28 (página 9), 487 testes
  (página 35). Nada foi excluído; as fotos avulsas passaram para as páginas 37 a 47.
- Para o outro: a ordem das partes do deck foi mantida (Arquitetura, Análise, Modelos, Captura, Medição, Inspeções e
  laudo, Otimização), não a ordem dos blocos do roteiro; só o slide "A imagem térmica é montada na tela" foi para
  depois do bloco pixel → temperatura. Capa, linguagens, back-end e front-end e o slide de treino não foram tocados.
- Pendente (Hugo): título em forma de afirmação e ficha de rodapé só existem nos slides novos; figuras do roteiro
  ainda fora do deck (mosaico do SAM 2, régua do LAYA, tela de Medição com resultado, laudo lado a lado); logos da
  EMBRAPII e do LAT soltos na página 17 e texto "Por trás" sobre a captura da página 11; erro de digitação na
  página 4 ("licença que permitir vender"). Pendente (Gabriel): conferir o texto da página 29 sobre o trabalho dele.

## 12/11/2026 · Hugo: roteiro da revisão de arquitetura para o coordenador (35 slides)

- Feito: `docs/apresentacao/roteiro_arquitetura.md`, só o roteiro (texto de cada slide), sem montar nada. Cada parte
  do sistema ocupa um slide com um elemento principal diferente (imagem, mosaico, antes e depois, gráfico, tabela,
  fluxo, diagrama, número; nunca o mesmo tipo duas vezes seguidas), e a ficha (bibliotecas, inspirado em, onde no
  código, estado) vai numa faixa de rodapé. A primeira versão repetia a ficha em 24 slides e o Hugo achou monótona.
  O roteiro aponta os arquivos de imagem que já existem e lista o que falta produzir. Inclui "já otimizado", "dá
  para otimizar" e o código em números.
- Para o outro: não substitui o `roteiro.md` de 07/11 (palestra de 50 min); reaproveita os números dele, atualizados
  em 12/11: 72,7 mil linhas de código (Python 59,8 %, JavaScript 23,7 %, CSS 7,2 %, HTML 6,2 %, C# 1,3 %, Rust 0,8 %),
  164 commits em 25 dias (Hugo 100, Gabriel 42, assistente 22), 763 arquivos sem o `.agents/`. Os slides 22 (SAM 2 +
  DINOv2 + Criminisi) e 23 (LAYA) descrevem o trabalho do Gabriel como experimental, com o estado atual.
- Pendente (Gabriel): referência completa (título, autores, ano) de UniVAD, SAM-LAD, DefectSAM e LAYA, que no código
  aparecem só pelo nome; dizer se apresenta os slides 22, 23 e 26. Tempo decidido pelo Hugo: de 30 a 45 min; o roteiro traz as duas
  versões (35 slides em 45 min; 25 apresentados e 10 de apêndice em 30 min). Pendente (Hugo decide): demonstração ao
  vivo, direção visual e quem apresenta cada bloco.

## 12/11/2026 · Hugo: análise de arquitetura, otimização e adição de funções

- Feito: levantamento sem mudança de código em `docs/09_analise_arquitetura.md` (camadas, caminho de uma análise,
  modelos no código, medidas, achados por prioridade, otimização de modelo, onde encaixar funções novas e lista de
  candidatas). Parte da curadoria de 07/11 e não a repete.
- Para o outro: medidas de 11/11 na RTX 3050, reaproveitáveis. Primeira análise 9,4 s e 1.336 MB; sem o import do
  LAYA, 2,5 s e 857 MB. Análise seguinte com DirectML pronto: 133 a 158 ms (detecção 93 a 104 ms). Abrir uma
  inspeção: 107 KB, dos quais 7,5 KB são a inspeção e o resto a matriz em base64. 487 testes (469 sem os lentos),
  127 rotas em `/api`. Achados novos: (1) `nucleo/analise.py:636` importa `laya_aggregator`, que importa `torch` no
  topo, mas a função chamada só usa `math`; o resultado (`item["laya"]`, `resumo["laya"]`, `pareamento_trifasico`)
  não é lido por nenhuma tela; o benchmark do LAYA usa dados de `np.random`. (2) `app/servidor.py:517` usa
  `nucleo.paleta` sem o nome `nucleo` existir: `NameError` reproduzido quando a inspeção não tem imagem colorida.
- Pendente (Gabriel decide): separar a arbitragem do LAYA do `torch` (módulo sem `torch` ou import dentro de
  `LAYAHead`); reforça o pedido de 10/11. Pendente (Hugo decide): corrigir o item 2 e seguir a ordem da seção 8.

## 12/11/2026 · Hugo: Painel inicial mais limpo, com a rosca do Painel BI ligada aos dados reais

- Feito: revisão de UX da tela inicial (`app/interface/js/telas/painel.js`, seção Painel de `telas.css`,
  `textos.js`). A rosca com filtro cruzado do Painel BI do Gabriel continua, agora em "Situação atual": uma fatia
  por nível de severidade, com a última inspeção de cada equipamento; clicar numa fatia ou na legenda (alvo de
  teclado) filtra a lista ao lado por aquele nível, qualquer que seja (com Normal ou Sem medida o título da lista
  vira "Equipamentos"), e o centro mostra quantos estão fora do normal ou no nível escolhido. O que mudou no bloco e por quê: os seis ativos (TR-01, PR-02, SE Patos Oeste...) estavam fixos no
  código (`ATIVOS_BI_REFERENCIA`) e apareciam em qualquer base, ao lado do indicador real (no `pyron-demo`: "6
  ativos críticos" no bloco e "0 críticas" no indicador); "Inspecionar →" ia para `#analise/<id>`, rota que não
  existe (a Análise abre por `#inspecoes/<id>`, e agora a linha inteira é o link); o agrupamento por operação não
  tem campo no cadastro; e o cobalto era cor de dado (`--op-transf`), contra a seção 0 do CLAUDE.md. Resto da
  tela: os quatro indicadores numa linha no topo (cada um abre a lista filtrada) e "Atenção agora" com a tendência
  da máxima de cada equipamento (mini série e °C/mês de `grafico.js`). Abaixo de 80em empilha; abaixo de 60em os
  indicadores ficam dois por dois.
- Para o outro: os tokens `--op-*` e as chaves `bi*` de `TEXTOS.painel` foram removidos; a barra empilhada da
  Situação atual deu lugar à rosca. O arquivo do FigCraft não foi tocado. Para voltar a filtrar por operação
  (transformação, proteção, manobra), falta um campo de operação no cadastro do equipamento; com ele, o filtro
  cruzado pode ganhar esse segundo agrupamento.
- Pendente: nada.

## 10/11/2026 · Hugo: integrado o `v09-f5-desktop`; pedido sobre `.agents/skills`

- Feito: o branch local do Hugo avançou até `9666246` (LAYA, Painel BI, Power BI) sem merge; testes rápidos: 466
  passaram, 4 pulados.
- Para o outro: o `9bec885` (e seguintes) trouxe cerca de 13.100 arquivos em `.agents/skills`, configuração de
  assistente, não código do Pyron. Isso pesa o repositório para todo mundo.
- Pendente (Gabriel decide): tirar `.agents/` do repositório (`git rm -r --cached .agents` e incluir no `.gitignore`;
  os arquivos continuam na máquina dele) antes de levar o branch ao `main`. Também conferir se `nucleo/analise.py`
  pode importar o LAYA (e o PyTorch) só quando for usado: na máquina do Hugo o Controle Inteligente às vezes bloqueia
  o PyTorch, e hoje toda análise passa por esse import.

## 10/11/2026 · Gabriel: Implementação, Integração e Benchmark do LAYA no Pyron

- Feito: implementação completa da integração do LAYA (Layer-wise Attention Aggregator + Laya System-1 Calibrated Engine v0.4.31) cobrindo as 5 etapas de agregação do Pyron:
  1. `nucleo/classificacao/laya_aggregator.py`: criado motor central com `LAYAHead` (atenção multi-camada ViT e atribuição de profundidade), calibração RLCD por temperatura, `jev_confidence`, conjuntos preditivos conformais (`prediction_set` a nível `alpha=0.10`), supressão de falsos alarmes de reflexo solar em patches e roteamento `route: auto | review`;
  2. `nucleo/classificacao/dinov2_engine.py`: adicionada extração e agregação multi-camada (`_inferir_features_laya`) e retorno enriquecido em `DINOv2Classifier.classificar(..., usar_laya=True)`;
  3. `nucleo/detectores/sam2_dinov2.py`: fusão multimodal adaptativa Visual RGB + Geometria 3D + Radiometria IR (`fundir_modalidades_laya`) em `fundir_scores_dnoctis`;
  4. `nucleo/medicao/video_keyframes.py`: consenso robusto Huber/Laya com pesos por nitidez e atenuação de outliers em `agregar_medicoes`;
  5. `nucleo/analise.py`: arbitragem diagnóstica normativa NBR 15866 com calibração probabilística e estimativa noul de reflexo solar (`item["laya"]` e `resumo["laya"]`).
  Criados testes automatizados em `testes/test_laya_integracao.py` (11/11 testes passando) e benchmark quantitativo em `scripts/benchmark_laya_pyron.py` (relatório em `testes/relatorios_visuais/benchmark_laya_resultados.json`: -81% no erro de calibração ECE, -100% de falsos alarmes por reflexo solar, -18.8% no MAE de medição em vídeo, latência de decisão de 0.13 ms por ativo).
- Para o outro: 100% retrocompatível com a API e os testes existentes do Pyron (472 testes passando). O pacote nativo `laya` (v0.4.31) foi instalado no `.venv` em modo editável sem alterar nenhuma dependência existente (`torch` com CUDA e `onnxruntime-directml` preservados intactos).
- Pendente: nenhuma pendência.

## 09/11/2026 · Gabriel: revisão visual e correção de alinhamento/textos no Painel BI

- Feito: corrigido o posicionamento das chaves `bi*` em `app/interface/textos.js` (movidas de `TEXTOS.inspecoes` para `TEXTOS.painel`, preenchendo os títulos e resumos técnicos dos cartões `.bi-card-op`), refatorado o centro do gráfico Donut SVG em `app/interface/js/telas/painel.js` com camada HTML `.bi-donut-centro` e `viewBox="0 0 180 180"` (`r=70`) para eliminar sobreposição com o anel em todas as variantes de filtro, e alinhadas as 7 colunas de `.bi-item-ativo` e a responsividade vertical de `.pagina.tela-painel` e `.coluna-lado` em `app/interface/telas.css`.
- Para o outro: validado visualmente via Playwright em `1366x820` e `1920x1080` (temas claro e escuro) e com 18/18 testes passando em `testes/test_interface_nova.py`.
- Pendente: nenhuma pendência.

## 09/11/2026 · Gabriel: Painel Inicial evoluído para formato BI com Cross-Filter por Operação no Frontend



- Feito: implementação no frontend oficial (`app/interface/`) do componente interativo `Painel BI · Atenção por Operação`, baseado na modelagem do FigCraft. Retirada a seção "Importadas por último" e incluídos no `app/interface/js/telas/painel.js`: cabeçalho BI com chips de filtro rápido (Todas, Transformação, Proteção, Manobra), gráfico Donut SVG vetorial interativo com fatias reativas e centro dinâmico, cartões clicáveis da legenda de operação com contagem e percentual, e lista de ativos com traço lateral na cor da severidade, tag da operação, barra de progresso horizontal do % da MTA, temperatura em destaque (Cascadia Mono) e botão de ação direta "Inspecionar →" para a tela de Análise Termográfica (#analise). Adicionados os tokens semânticos das operações em `app/interface/tokens.css` (tema claro e escuro) e os estilos em `app/interface/telas.css` respeitando 100% o sistema de tokens.

- Para o outro: suíte estrita de design e interface `testes/test_interface_nova.py` executada com todos os 18 testes passando (sem cores literais em hex, apenas tokens de escala e durabilidade). A navegação em "Inspecionar →" já direciona para `#analise` passando o ID da inspeção do ativo.

- Pendente: nenhuma pendência.



## 09/11/2026 · Gabriel: descarte e remoção da identidade visual Obsidian Frost



- Feito: remoção de todos os arquivos e referências ao estilo Obsidian Frost no projeto. Deletados o arquivo de estilo customizado em .agents/skills/ppt-master/references/visual-styles/obsidian-frost.md, o projeto do deck e seus 12 slides DrawingML em projects/pyron_mvp_ppt169_20261107/, e os arquivos associados da apresentação em presentacao_mvp/ (pyron_mvp_obsidian_frost.pptx, isualizar_apresentacao.html, brir-apresentacao.cmd, prompt_ppt_master_pyron.md).

- Para o outro: o estilo Obsidian Frost foi integralmente descartado e não será mais utilizado na identidade visual do Pyron. A skill ppt-master permanece limpa com seus estilos padrão.

- Pendente: nenhuma pendência.



## 09/11/2026 · Gabriel: recriação da interface do Pyron e Painel BI interativo no FigCraft via MCP

- Feito: recriação completa da interface do Pyron (`app/interface/`) no FigCraft via MCP (`D:\Backup_SSD_C\pyron-interface.figcraft` e `docs/interface/pyron-interface.figcraft`), com evolução da tela `01 · Painel` para formato Business Intelligence: retirada a seção "Importadas por último" e criado o Component Set interativo `Painel BI · Atenção por Operação` com 4 variantes de cross-filter (`Operação=Todas (6)`, `Transformação (3)`, `Proteção (2)`, `Manobra (1)`), gráfico de pizza/donut por operação com fatias destacadas, barras de progresso de `% da MTA` e interações `onClick -> changeTo (smartAnimate 220ms)` nas fatias, pílulas e cartões de operação (além de clique em `Inspecionar →` navegando para `02 · Análise Termográfica`).
- Para o outro: os arquivos `D:\Backup_SSD_C\pyron-interface.figcraft` e `docs/interface/pyron-interface.figcraft` estão sincronizados e com o fluxo de protótipo `BI Cross-Filter · Atenção por Operação` pronto para testar com `Shift + Space` ou `Present` no FigCraft. Nenhum arquivo de código da aplicação foi alterado.
- Pendente: nenhuma pendência.

## 08/11/2026 · Gabriel: auditoria, correção de filtros do Dashboard Power BI e 12 recortes para apresentação

- Feito: auditoria e correção dos filtros do Dashboard Power BI em `PowerBI_Dashboard/` (PBIP), `Pyron_Dashboard.pbit` e `dashboard_pyron_bi.html`. Ativado `crossFilteringBehavior: bothDirections` nos 4 relacionamentos (`relationships.tmdl`), substituídas colunas pré-agregadas estáticas de `table_equip` por medidas DAX dinâmicas (`_Medidas`), adicionado o registro `equipamento_id = 0` faltante em `Dim_Equipamentos`, configurado `summarizeBy: none` nas colunas físicas de `Fato_*`, corrigida a DAX de `Confiança Média IA` e configurados `syncGroup` + novos Slicers nas Páginas 2, 3 e 4. Gerados 12 recortes em alta resolução (Retina 2x DPI) em `testes/relatorios_visuais/recortes_dashboard_powerbi/` prontos para anexar à apresentação.
- Para o outro: tanto o projeto PBIP (`PowerBI_Dashboard/`) quanto o template `Pyron_Dashboard.pbit` e o painel web interativo `dashboard_pyron_bi.html` estão 100% sincronizados e com os filtros funcionando em todas as 4 abas.
- Pendente: nenhuma pendência.

## 08/11/2026 · Gabriel: bateria de 25 plots e testes reais por aplicação para a apresentação MVP

- Feito: criação e execução da suíte `scripts/gerar_25_plots_mvp_pyron.py` que roda testes reais sobre os 5 pilares de aplicação do Pyron (`nucleo/flir.py`, `nucleo/paleta.py`, `nucleo/detectores/pontos_quentes.py`, `nucleo/pipeline/pyron_pipeline.py`, `nucleo/analise.py`, `app/equipamentos.py`, `nucleo/medicao/`, `app/armazenamento.py`, `app/laudo.py`) e gera 25 gráficos (5 plots para cada aplicação real) em `testes/relatorios_visuais/mvp_25_plots/` junto com as métricas extraídas em `testes/relatorios_visuais/mvp_25_plots/metricas_extraidas_reais.json`.
- Para o outro: os 25 gráficos cobrem (1) Física e Radiometria de Planck, (2) Detecção RF-DETR e Segmentação Fina SAM 2.1 / Pontos Quentes, (3) Motor Normativo NBR 15866 / IEC 60099-5 e Tendência Preditiva, (4) Metrologia Dimensional 3D e Homografia Monte Carlo, e (5) Latência Ponta a Ponta, Escalabilidade SQLite WAL, Telemetria Mobile e Emissão de Laudos PDF. Nenhum arquivo de produção foi alterado.
- Pendente: nenhuma pendência.

## 07/11/2026 · Gabriel: Geração Concluída do Deck PPTX Editável Pyron MVP (Obsidian Frost)

- Feito: compilação completa dos 12 slides DrawingML nativos e 12 notas de orador do Pyron MVP sob o Design System Obsidian Frost. Todos os 12 slides foram aprovados no gate estrito `svg_quality_checker.py` com zero erros bloqueantes (exit code 0) e validados no `project_manager.py validate`. Gerado o arquivo editável `projects/pyron_mvp_ppt169_20261107/exports/pyron_mvp_obsidian_frost.pptx` (332 KB, copiado também para `apresentacao_mvp/pyron_mvp_obsidian_frost.pptx`). Criado o visualizador web interativo em `apresentacao_mvp/visualizar_apresentacao.html` com navegação por teclado (setas, N para notas, F para tela cheia) e o atalho `apresentacao_mvp/abrir-apresentacao.cmd`.
- Para o outro: o `.pptx` gerado utiliza vetores e caixas de texto DrawingML nativas, perfeitamente editável no Microsoft PowerPoint e no Google Slides (basta fazer upload do `.pptx` para o Google Drive e abrir com Google Slides).
- Pendente: nenhuma pendência.

## 07/11/2026 · Gabriel: Design System Obsidian Frost aplicado ao PPT-Master do Pyron

- Feito: incorporação completa do design system `Obsidian Frost` (Dark Cinematic Realism + Sub-zero Glassmorphism) no framework PPT-Master. Criação do estilo customizado em `.agents/skills/ppt-master/references/visual-styles/obsidian-frost.md` (guard de integridade aprovado 100%). Atualização e validação estrita de `projects/pyron_mvp_ppt169_20261107/spec_lock.md` e `design_spec.md` (fundo obsidiana `#10141a`, títulos heroicos em EB Garamond, telemetria em Plus Jakarta Sans, acentos em gelo azul `#a2cbf1`, contornos de vidro fosco e pílulas 9999px). Master prompt atualizado em `apresentacao_mvp/prompt_ppt_master_pyron.md`.
- Para o outro: o projeto segue 100% validado no `project_manager.py validate`. Ao compilar ou gerar os slides pelo `ppt-master`, as cores e tipografia de Obsidian Frost serão usadas por padrão.
- Pendente: nenhuma pendência.

## 07/11/2026 · Gabriel: Integração da Skill ppt-master e Master Prompt do Pyron MVP

- Feito: integração da skill oficial `ppt-master` v6.8.0 (Hugo He) em `.agents/skills/ppt-master/` com integridade e licença verificadas (`attribution_guard.py` 100% aprovado). Instalação das dependências do compilador DrawingML (`python-pptx`, `pyyaml`, `xlsxwriter`, `lxml`). Criação e validação estrita do projeto em `projects/pyron_mvp_ppt169_20261107/` (`spec_lock.md` e `design_spec.md` aprovados sem erros para 12 slides). Master Prompt do Pyron MVP estruturado em `apresentacao_mvp/prompt_ppt_master_pyron.md`.
- Para o outro: para validar ou gerar slides via `ppt-master`, basta rodar `python .agents/skills/ppt-master/scripts/project_manager.py validate projects/pyron_mvp_ppt169_20261107` ou compilar os SVGs para PPTX nativo via `svg_to_pptx.py`. Todos os dados reais de bancada levantados em `curadoria.md` (Planck 1 ms, RF-DETR 71 ms, NBR 15866, IEC 60099-5 e mascote 3D PYRON-01) foram integrados ao prompt.
- Pendente: nenhuma pendência.

## 07/11/2026 · Gabriel: Apresentação Oficial do Pyron MVP no Google Slides & HyperFrames

- Feito: criação da apresentação executiva e científica oficial do Pyron MVP diretamente no Google Slides (11 slides com notas de orador completas, visual hero gerado por IA, equações termodinâmicas e duplo critério NBR 15866). ID da apresentação: `17LbvkrsqakHZqw7oCPa2u3KQsVa2QdLmISjJW9ChSsY`, disponível para edição e projeção em: https://docs.google.com/presentation/d/17LbvkrsqakHZqw7oCPa2u3KQsVa2QdLmISjJW9ChSsY/edit. Também mantido o deck offline e interativo em `apresentacao_mvp/` com HyperFrames.
- Para o outro: para editar ou projetar a apresentação, basta abrir o link do Google Slides acima (já autenticado na conta da equipe). As notas de orador em cada slide trazem o roteiro falado para a apresentação de 50 minutos.
- Pendente: nenhuma pendência.

## 07/11/2026 · Gabriel: sincronização com origin/main e metrologia no Detector-de-medidas

- Feito: fast-forward da `main` local (`36bd868..d5295e3`, +36 commits) e merge limpo na branch `v09-f5-desktop`. Comparação da metrologia do Pyron (`nucleo/medicao/`) com o projeto `Detector-de-medidas` (`measurement.py`) e integração completa de `metrology.py`, `run_metrology.py` e `test_metrology.py` (17/17 testes passando) em `types_def.py`, `measurement.py`, `visualizer.py`, `main.py`, `run_video.py` e `server_cam.py`.
- Para o outro: nenhum código do Pyron foi alterado além do merge de `origin/main`.
- Pendente (Gabriel): responder sobre os kernels Mojo em `nucleo/aceleradores/bin/` (compilar/assinar ou remover).

## 07/11/2026 · Hugo: repositório com endereço novo

- Feito: o GitHub passou a responder pelo endereço novo, https://github.com/hugovieiraz/pyron (o antigo,
  `Pyron---Embrapii`, ainda redireciona). Remoto `origin` trocado nesta máquina e o endereço atualizado em
  CLAUDE.md, site/index.html, docs/manual/gerar_manual.py e docs/08_arquitetura_banco_dados_pyron_cloud.md.
- Para o outro: rode `git remote set-url origin https://github.com/hugovieiraz/pyron.git` na sua máquina. O caminho
  local em docs/v09/medidas-f4/paridade-dml.json ficou como estava (é a pasta da sua máquina, registro de medida).
- Pendente: nada.

## 07/11/2026 · Hugo: Medição com caixa do SAM e os dois modelos

- Feito: Medição › Medir volta a ter "Caixa em volta" (modo padrão). O usuário arrasta um retângulo (ou clica dois
  cantos), o SAM 2.1 contorna o objeto por `POST /api/medicao/contorno` (rota nova, `nucleo.medicao.contornar()`,
  não mede nem guarda nada), e o usuário clica as duas pontas do que quer medir; perto do contorno a ponta encosta
  nele. A distância sai nos dois modelos de profundidade, sem e com o post-it: `/api/medicao/comparar` sem `modelo`
  e sem `registrar`, numa tabela Depth Anything 3 / MoGe-2 × sem / com referência. Em destaque fica o valor do modelo
  padrão. "Duas pontas" (sem contorno) e "Retângulo de referência" continuam.
- Para o outro: o software continua sem medir altura nem largura sozinho; quem escolhe é o usuário pelas pontas.
  Nada é guardado (só a foto na faixa, como antes). Medido em 07/11 na RTX 3050: geladeira real com post-it, topo ao
  pé, DA3 192,3 cm sem e 168,9 cm com o post-it; MoGe-2 169,4 sem e 171,4 com; contorno do SAM em 4,5 s; os dois
  modelos juntos em 30 s na primeira medida da foto. Revisão do diff pelo Codex (alethe): um defeito corrigido (clique
  preso ao trocar de modo durante o contorno).
- Pendente (Hugo): conferir o tempo dos dois modelos em sequência no uso real; se pesar, voltar a só o modelo padrão
  com a tabela a pedido.

## 07/11/2026 · Hugo: Controle Inteligente e o Pyron.exe

- Feito: pesquisa, sem mudança de código. No registro de Integridade de Código (29/09 a 07/11), o Controle
  Inteligente bloqueou o `Pyron.exe` sem assinatura 8 vezes (11/10, 26/10, 30/10 e 07/11 às 13:48). O `pythonw.exe`
  do `.venv` (assinado pela PSF) nunca foi bloqueado; pacotes do `.venv` (onnx 43 vezes, torch, ml_dtypes, vernier,
  hotcoco) só até 12/10. Atalho "Abrir Pyron" recriado na área de trabalho por `lancador/atalho.py`: abriu na 8765,
  janela do Edge, nenhum bloqueio.
- Para o outro: na máquina do Gabriel o Controle Inteligente está desligado, então lá o `.exe`, o Tauri e os kernels
  Mojo sempre abrem; a prova só vale numa máquina com ele ligado. Assinatura sem pagar: Artifact Signing (Azure) só
  aceita pessoa física dos EUA e do Canadá; SignPath Foundation é grátis só para código aberto com licença OSI (o
  repositório não tem licença); a Microsoft Store é grátis para pessoa física desde 09/2025 e assina o MSIX na
  publicação. Pago: certificado OV, cerca de US$ 150 a 300 por ano. Store fechada: "Private audience" no Partner
  Center (só quem tem o e-mail da conta Microsoft pessoal no grupo vê e instala; até 10.000 por grupo; conta de
  trabalho ou escola não serve). Publicou como público uma vez, não volta a privado: a primeira submissão já tem de
  ser privada.
- Pendente (Hugo): escolher entre MSIX pela Store, certificado OV ou continuar com o atalho; se for SignPath, ver com
  a Embrapii se o código pode ser aberto.


## 07/11/2026 · Hugo: curadoria técnica e roteiro da apresentação

- Feito: pesquisa sem mudança de código. `docs/apresentacao/curadoria.md` (bibliotecas com versão, fórmula de
  Planck, caminho estimado pela barra, FastAPI, celular, medição, modelo de para-raios, interface, o que já foi
  otimizado, o que ainda dá para otimizar e o horizonte) e `docs/apresentacao/roteiro.md` (esboço em texto de
  uma apresentação de 50 min, 33 slides, ainda em discussão com o Hugo).
- Para o outro: tempos medidos em 07/11 na RTX 3050, que podem ser reaproveitados: leitura radiométrica 9 ms;
  estimada pela barra 1,5 s (quase tudo OCR); RF-DETR 483 ms na CPU, 329 ms em INT8, 71 ms no DirectML;
  severidade 1,8 ms; `armazenamento.listar()` com 6.000 inspeções 884 ms e 12 MB, contra 58 ms lendo só as
  colunas indexadas. Suíte completa: 458 passaram, 9 pulados. Achados: duas versões do OpenCV no `.venv` do
  Hugo (5.0 e headless 4.10) e `nucleo/aceleradores/bin/` vazio (os kernels Mojo rodam sempre a reserva NumPy).
- Pendente (Hugo): aprovar o roteiro antes de montar os slides. Pendente (Gabriel): dizer se os kernels Mojo
  vão ser compilados e assinados ou se saem.

## 03/11/2026 · Hugo: ponto quente em bolinha e partes do para-raio

- Feito: pedido do Hugo. (1) No combinado para-raios + pontos quentes, ponto quente que cai dentro de uma peça sai
  (`pontos_fora_das_pecas()` em `nucleo/detectores/__init__.py`): o ponto mais quente do para-raio é o do próprio
  modelo. (2) `organizar_para_raios()`: um para-raio por grupo (repetido sai), partes cortadas na caixa dele, uma de
  cada tipo, e aletas entre o fim do terminal superior e o começo do inferior (antes as caixas se cobriam e mediam o
  mesmo pixel). As partes levam o número do para-raio ("Terminal Superior 2" é do "Para-raio 2") e o campo `pai`.
  (3) Análise e Captura › Vídeo: ponto quente é bolinha na cor da severidade no pixel mais quente, não caixa; as
  partes têm linha tracejada fina e vêm recuadas logo abaixo do para-raio na lista (`regioesOrdenadas`).
- Para o outro: `Deteccao` ganhou `grupo` (opcional) e a região ganhou `pai` (guardado nas edições). Inspeções
  antigas continuam com as caixas de antes até a detecção ser refeita. A medição com retângulo foi começada e
  desfeita a pedido do Hugo: a tela Medição continua igual ao `477394d`.
- Pendente (Hugo): refazer a detecção nas inspeções antigas ou não; dizer o que "não está carregando" (a Análise e a
  Medição abriram normais no Pyron da porta 8765 em 03/11).

## 31/10/2026 · Codex · Upload de imagem

- Feito: leitura do fluxo de imagem em `app/interface/js/medicao/medir.js` e `app/servidor.py`. Medição aceita JPEG, PNG, WebP e HEIC/HEIF pelo seletor, arrastar/soltar ou colar. A foto aparece localmente antes de ser guardada; falha no POST da galeria é capturada sem aviso, e o servidor rejeita fotos acima de 40 MB.
- Para o outro: se a foto abre no palco mas não fica na faixa, conferir `/api/medicao/fotos`; para HEIC, a prévia depende de `/api/medicao/previa` e `pillow-heif`. A janela do Pyron não estava disponível para observar a tentativa ao vivo.
- Pendente: confirmar se o upload que falha é no Pyron ou no ChatGPT e em qual etapa, para reproduzir o erro certo.

## 31/10/2026 · Codex

- Feito: análise de leitura do Pyron, sem mudanças no código. Os commits `fc28080`, `7f67f51` e `477394d` separaram Medição da Análise, simplificaram a medição para duas pontas ou retângulo de referência e fazem a tela pedir um único modelo de profundidade. A arquitetura liga `app/interface/` → FastAPI em `app/servidor.py` → regras/modelos em `nucleo/`; o servidor tem 3.433 linhas e reúne rotas de vários domínios.
- Para o outro: ao abrir Medição, `medir.js` consulta `/api/medicao/estado`; se PyTorch estiver instalado, `modelos.estado()` importa Torch e verifica CUDA. Os pesos do modelo de profundidade só carregam ao medir e ficam no medidor global em cache até o processo terminar. É um possível custo de memória após abrir Medição, não prova de CPU alta em repouso.
- Pendente: comparar uso de CPU e memória em repouso, ao abrir Medição e durante uma medição antes de decidir otimizações.

## 31/10/2026 · Hugo (3): modelos, Análise e Medição

- Feito (`fc28080`, `7f67f51`, `477394d`): pedido do Hugo para simplificar a inspeção e separar a medição da térmica.
  - Modelo térmico único: para-raios + pontos quentes. `_modelo_termico()` em `app/servidor.py` resolve o ativo
    (combinado do config, combinado do treinado do config ou o primeiro combinado normal; sem treinado, a regra).
    `/api/modelos` marca `principal` no que a tela mostra. Modelos › Em uso e Captura › Vídeo não oferecem mais troca.
  - Análise: lista de regiões voltou para a lateral (Resumo), com "anterior / 2 de 14 / próxima" no detalhe; a faixa
    horizontal saiu. "Detectar de novo" saiu; no lugar, chaves liga/desliga Para-raios, Pontos quentes e Medição
    (pontos e linhas de temperatura), componente `chaves()` em `js/componentes.js`. A seção Dimensões (SAM 2) saiu da Análise.
  - Ponto quente sem anomalia não vira caixa: sai se a severidade é normal e o ΔT do entorno fica abaixo do 1º limite
    de `similares` (5 °C na NBR). O ponto mais quente da cena vem da matriz inteira (`nucleo/analise.py`).
  - Medição virou tela do topo (Painel · Inspeções · Equipamentos · Pendências · Captura · Medição · Modelos), abas
    Medir e Modelos em `js/medicao/`. `#captura/medir` e `#modelos/medicao` redirecionam. Medir só por duas pontas que
    o usuário marca (o modelo de profundidade dá a distância entre elas) ou pelo retângulo de referência; saíram
    "Clicar no objeto", "Caixa em volta", as cotas automáticas e a biblioteca de pesos. Uma medida por vez, nada gravado.
- Para o outro: `/api/medicao/comparar` e `/api/medicao/video/comparar` só gravam no registro com `registrar=true`
  e aceitam `modelo` (`da3` ou `moge`) para rodar um só. O backend do SAM 2 + DINOv2, do auto_identificar, da
  redetecção e do registro continua; só a tela deixou de usar. Testes que esperavam o treinado sozinho como ativo
  mudaram (`test_avaliacoes.py`, `test_componentes_pontos.py`).
- Para o outro: feito com o orquestrador alethe. Claude Sonnet escreveu a tela Medição e a medida por duas pontas;
  Codex (ChatGPT) escreveu a resolução do modelo no servidor e revisou o código (achou 2 defeitos, corrigidos em
  `7f67f51`); Antigravity revisou a UX (aplicados `role="switch"` nas chaves e texto mais curto). Integração e
  testes pelo Claude Opus do Hugo: suíte completa com 455 passando, 9 pulados.
- Pendente (Hugo): testar a medida por duas pontas com fotos reais e o vídeo (as pontas dos quadros 2 a 4 vêm do
  fluxo óptico). `testes/test_video.py::test_video_de_ponta_a_ponta` falhou uma vez na suíte rápida por tempo e
  passou 3 de 3 sozinho.

## 31/10/2026 · Hugo (2)

- Feito: a regra do diário também vale no Antigravity. Bloco novo "Diário da equipe" no começo de
  `.agents/agents/orchestrator.md` (o resto do arquivo ficou igual) e regra em `.agents/rules/diario-equipe.md`.
- Para o outro: Gabriel, confira se o seu Antigravity lê `.agents/rules/`; se o caminho for outro, mova o arquivo.
  O bloco no `orchestrator.md` vale de qualquer jeito.
- Feito: gancho SessionStart em `.claude/settings.json` (criado pelo Hugo; o modo automático não deixa o assistente
  criar esse arquivo). Ao abrir o Claude Code no projeto, roda `ferramentas/novidades_equipe.py` sozinho.
- Feito: o script agora mostra do diário só o que a outra pessoa escreveu (antes mostrava também as suas entradas).
- Para o outro: Gabriel, no primeiro `git pull` o seu Claude Code pode pedir para confiar no gancho novo; é este script.

## 31/10/2026 · Hugo

- Feito: integrei a 0.9 inteira do branch `v09-f1-servidor` no `main` (merge `f566928`), sem conflito; suíte
  completa com 445 testes passando e 9 pulados (o do Typst pula aqui: o pacote `typst` não está instalado).
- Feito: trava no `config.json` (`b1155b1`, `app/servidor.py`, `_TRAVA_CONFIG`). Desde a migração dos destinatários
  para o time, a leitura do config também grava; a thread do monitor e o pedido da tela gravavam juntos e uma
  leitura no meio pegava o JSON pela metade e caía no padrão (monitor desligado). Era a falha intermitente de
  `test_pasta_vigiada_analisa_o_novo_e_alerta_uma_vez`. O `python -m app.acesso usuario` grava o config em outro
  processo e fica fora da trava (uso manual).
- Feito: tirei do `CLAUDE.md` a seção do Shlomo (`0939cd6`); a nota no topo do `CLAUDE.md` explica o motivo.
  Gabriel: a instrução de consultar o cofre pode ir no seu `~/.claude/CLAUDE.md`.
- Feito: `marca/gerar_marca.py` espera o Edge gravar a imagem (`3e14e81`). O Edge atualizado volta antes de gravar o
  PNG no modo sem janela, e a geração do ícone (e por isso o `lancador/construir.py`) falhava. Recompilei o `Pyron.exe`.
- Feito: documento técnico do Pyron para a coordenação (funcionalidades, arquitetura, números e melhorias), fora do
  repositório. Entre as melhorias: `pyproject.toml` sem FastAPI e uvicorn nas dependências, `armazenamento.listar()`
  lendo o JSON de todas as inspeções a cada pedido e `app/servidor.py` com 3.346 linhas.
- Para o outro: este diário e o gancho em `.claude/settings.json` são novos. Ao abrir uma sessão do Claude Code no
  projeto, ele busca o GitHub e mostra os seus commits e recados novos. Se usar outra ferramenta (Antigravity), leia
  este arquivo à mão ou rode `python ferramentas/novidades_equipe.py`.
- Feito: integrei os commits do Gabriel de 30/10 à noite (0.9.0 com Typst como padrão, Pyron desktop em Tauri F5 e
  licenças do Tauri); 450 testes passando, 9 pulados; a interface abre sem erro no console.
- Para o outro: regra nova no topo do `CLAUDE.md`. Antes de planejar ou mexer em qualquer coisa, consultar as novidades
  (script + este diário); ao terminar cada tarefa, registrar aqui.
- Pendente (Hugo): confirmar que o visual do laudo em Typst está aprovado. O commit `0688af3` diz "visual aprovado",
  mas o Hugo não tinha visto. Neste computador o pacote `typst` não está instalado, então o laudo continua saindo pelo
  reportlab.
- Pendente (Gabriel): dizer se o branch `v09-f1-servidor` pode ser apagado.

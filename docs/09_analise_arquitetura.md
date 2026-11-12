# Pyron: análise de arquitetura, otimização e adição de funções

Levantamento feito em 11 e 12/11/2026 no branch `pontos-quentes-para-raio` (commit `657ee27`), no notebook do
Hugo (RTX 3050 Laptop, Windows 11 com Controle Inteligente de Aplicativos ligado). Serve de base para decidir
o que reorganizar, o que otimizar e onde encaixar funções novas.

Parte do que já existia: a curadoria técnica de 07/11 (`docs/apresentacao/curadoria.md`, seções 15 a 17) e a
leitura do Codex de 31/10 (diário). O que está lá não é repetido aqui; os itens que continuam valendo são
citados pelo número da curadoria.

Como ler: o que tem número foi medido nesta data, nesta máquina. O que foi só lido no código está marcado
como "constatado". O que não foi verificado está na seção 9.

---

## 1. Resumo

1. A estrutura em camadas está correta e é respeitada: `nucleo/` não importa `app/`, a interface só fala com a
   API, o modelo treinado entra por um contrato (`cartao.json` + ONNX) que isola o treino do programa.
2. O maior problema de desempenho hoje é novo e barato de resolver: desde o `9666246`, toda análise importa o
   PyTorch por causa do módulo LAYA. Custa 4,5 s na primeira análise e 480 MB de memória, e o resultado não
   aparece em nenhuma tela (seção 5.1).
3. Há um erro de nome em `app/servidor.py:517` que derruba a segmentação e a classificação quando a inspeção
   não tem imagem colorida guardada (seção 5.2).
4. `app/servidor.py` concentra 127 rotas em 3.483 linhas e uma trava global usada em 18 pontos. É o que mais
   dificulta crescer: função nova, hoje, quase sempre significa mexer nesse arquivo (seção 5.4).
5. No modelo, o ganho que falta não está na arquitetura da rede: está em dados (163 fotos, uma subestação,
   uma câmera, uma classe de equipamento) e em validação contra especialista. Na velocidade, a placa já
   entrega 93 a 104 ms por imagem; o que sobra é a primeira imagem e a máquina sem placa (seção 6).
6. Existem dois conjuntos de medição dimensional e três de classificação/decisão em paralelo no `nucleo/`.
   Só um de cada está no caminho principal. Vale decidir o que é produto e o que é experimento (seção 5.6).

---

## 2. Arquitetura atual

### 2.1 Camadas

```
Janela            Pyron.exe (C#, WebView2)  |  Pyron desktop (Tauri v2, Rust)  |  navegador / tablet (PWA)
                                       |
Interface         app/interface/  (módulos ES sem build; tokens.css como fonte única)
                  app/estatico/   (interface antiga em /antiga; página do celular; marca)
                                       |  HTTP + WebSocket (celular)
API               app/servidor.py (FastAPI, 127 rotas /api)  +  app/acesso.py (perfil por grupo de rota)
                                       |
Serviços do app   armazenamento · objetos · pendencias · equipamentos · laudo(+typst) · monitoramento
                  celular · videos · treinos · avaliacoes · backup · cadastro_medidas · exportar_postgres
                                       |
Núcleo            entrada (flir | paleta | barra)  ->  detectores  ->  analise (NBR 15866)  ->  render
                  medicao/ (foto comum)   segmentacao/ + metrologia/ + pipeline/ (SAM 2)   classificacao/ (DINOv2, LAYA)
                                       |
Treino            ml/ (treinar, rfdetr_local, otimizar, avaliacao, pacote)  ->  modelos/<id>/ (cartao.json, modelo.onnx)
Dados             <dados>/inspecoes.sqlite (WAL, esquema 3)  +  imagens/, matrizes/  (ou S3)  +  config.json
```

### 2.2 Tamanho do código (linhas, arquivos no git)

| Área | Linhas | Observação |
|---|---|---|
| `nucleo/` (Python) | 13.089 | `medicao/` é a maior parte; `laya_aggregator.py` tem 1.032 |
| `app/` (Python) | 9.785 | `servidor.py` sozinho: 3.483 |
| `testes/` | 10.050 | 487 testes (469 sem os lentos) |
| `ml/` | 3.076 | |
| `scripts/` | 3.406 | geração de gráficos e benchmarks de apresentação, fora do produto |
| `apresentacao/` | 1.194 | aplicativo enxuto, código próprio |
| Interface nova (JS) | 9.061 em 51 arquivos | mais 1.888 de CSS |
| Interface antiga | 10.074 | `app.js` com 5.363; ainda servida em `/antiga` |
| Desktop (Rust) / Lançador (C#) | 555 / 915 | |

### 2.3 Caminho de uma análise

`POST /api/analises` → `_nova_analise()` (`app/servidor.py:582`):

1. **Leitura** (`nucleo/entrada.py`): JPEG radiométrico FLIR (temperatura medida) ou imagem com barra de
   escala (estimada por paleta e OCR). Sai sempre um `ImagemTermica` com a matriz em °C.
2. **Detecção** (`nucleo/detectores/`): o modelo térmico ativo. Padrão quando há modelo treinado:
   `Combinado` = RF-DETR (peças) + regra de contraste (pontos quentes). `_na_placa()` troca pela sessão da
   placa quando ela já carregou; até lá roda na CPU.
3. **Segmentação SAM 2** (só se o modelo escolhido tiver "sam2" e a fonte não for automática).
4. **Medição e severidade** (`nucleo/analise.py`): mede cada caixa, compara com semelhantes e com a MTA,
   classifica, monta o resumo e os avisos. Desde o `9666246`, também o pareamento trifásico e o LAYA.
5. **Gravação** (`app/armazenamento.py`): JSON completo na tabela `analises`, projeção em colunas e tabelas
   (`regioes`, `pendencias`, `parametros_medicao`), arquivos no armazém de objetos com SHA-256.

A abertura (`GET /api/analises/{id}`) refaz o passo 4 com o critério em vigor e devolve a matriz inteira.

### 2.4 Modelos e motores no código

| Peça | Onde | Estado nesta máquina |
|---|---|---|
| Pontos quentes por regra | `detectores/pontos_quentes.py` | em uso (NumPy + SciPy) |
| RF-DETR Medium, para-raios, 4 classes | `modelos/para-raios-rfdetr-local-20260930-1627` (ONNX 122,8 MB) | em uso; mAP50 0,891 em 27 fotos de teste |
| Mesmo modelo em INT8 | pasta `-int8` (43,5 MB) | instalado; usado no celular e no vídeo sem placa |
| DirectML / TensorRT / CUDA | `detectores/provedores.py`, `placa.py` | DirectML ativo; TensorRT só no servidor NVIDIA |
| OCR da escala | RapidOCR pelo ONNX Runtime | em uso no caminho estimado |
| Depth Anything 3 Metric, MoGe-2, SAM 2.1 (transformers) | `nucleo/medicao/` | pesos em `modelos/medicao/`; não exercitado neste levantamento |
| SAM 2 (pacote `sam2`) + Criminisi | `segmentacao/`, `metrologia/`, `pipeline/` | pacote `sam2` não instalado neste `.venv`: as rotas respondem 503 |
| DINOv2 + NOCTIS + Grounding DINO | `classificacao/dinov2_engine.py`, `detectores/sam2_dinov2.py` | depende de `torch` e `transformers`; não exercitado |
| LAYA | `classificacao/laya_aggregator.py` | pacote `laya` não instalado aqui; roda a implementação própria do módulo |
| Kernels Mojo | `nucleo/aceleradores/` | `bin/` vazio: roda sempre a reserva em NumPy |

---

## 3. O que está sólido

- **Contrato do modelo.** `cartao.json` diz o que a rede olha e como ler a saída. O programa não conhece
  PyTorch para usar um modelo. Trocar de modelo é instalar uma pasta.
- **Provedor escolhido num lugar só** (`provedores.py`), com a CPU como referência, conferência depois da
  primeira conta e motor do TensorRT montado em outro processo.
- **Armazenamento.** JSON como verdade, colunas e tabelas derivadas para consulta e BI, migração por
  `user_version` numa transação, WAL, arquivos com SHA-256 e armazém trocável (pasta ou S3).
- **Acesso.** Dependência global do FastAPI com grupo por rota; teste que falha se uma rota nova não tiver grupo.
- **Testes que guardam regra**, não só comportamento: CSS fora dos tokens, módulo fora da lista do `sw.js`,
  permissão indevida na página do servidor.
- **Camadas respeitadas.** `nucleo/` não importa `app/` (constatado por busca). A exceção é `ml/`, que
  importa `app.treinos` e `app.avaliacoes` em três pontos.

---

## 4. Medidas de 11/11/2026

Condições: cópia de `saida/dados_demo` (10 inspeções), imagem radiométrica de 160 × 120 (205 KB), modelo
`para-raios-rfdetr-local-20260930-1627+pontos-quentes`, chamadas pelo `TestClient` do FastAPI. Os dados reais
não foram tocados.

| O que | Resultado |
|---|---|
| `import app.servidor` | 2,0 s; 101 MB; carrega OpenCV, SciPy, reportlab e Pillow; não carrega PyTorch nem ONNX Runtime |
| Primeira análise, código atual | 9,4 s (leitura 37 ms, detecção 4,8 s, severidade 4,5 s); 1.336 MB ao final |
| Primeira análise, sem o import do LAYA | 2,5 s (leitura 16 ms, detecção 2,4 s, severidade 4 ms); 857 MB ao final |
| `analisar_regioes()` isolada, 3 regiões | 1ª chamada 5.251 ms e memória de 101 para 584 MB; seguintes 2,0 a 2,5 ms |
| Análise seguinte, modelo ainda na CPU | 377 ms (detecção 325 ms) |
| Análises seguintes, placa pronta (DirectML) | 133 a 158 ms (detecção 93 a 104 ms) |
| `GET /api/analises/{id}` | 13,5 ms; 106,8 KB, dos quais 7,5 KB são a inspeção e o resto a matriz em base64 |
| `GET /api/analises` (10 itens) | 17,7 ms; 29,6 KB |
| Laudo de 1 inspeção | 144 ms; 277 KB; motor reportlab (o pacote `typst` não está neste `.venv`) |
| Testes coletados | 487 no total; 469 com `-m "not lento"` |
| Rotas `/api` | 127: medição 28, análises 23, cadastro 11, vídeos 9, treinos 8, outras 48 |

Nota sobre a primeira análise: a diferença de 4,8 para 2,4 s na detecção entre as duas execuções é o arquivo
do modelo já em cache de disco na segunda, não o LAYA. O que é do LAYA é a etapa de severidade (4,5 s contra
4 ms) e os 480 MB.

---

## 5. Achados de estrutura, por prioridade

### 5.1 Toda análise importa o PyTorch (medido)

`nucleo/analise.py:636` importa `arbitrar_severidade_normativa_laya` de `laya_aggregator.py`, que importa
`torch` na linha 26. A função chamada só usa `math`: o `torch` é necessário apenas para a classe `LAYAHead`.

- Custo: 4,5 s na primeira análise de cada abertura do Pyron e 480 MB de memória enquanto ele estiver aberto.
- Risco: nesta máquina o Controle Inteligente bloqueia o PyTorch de forma intermitente. O `except Exception:
  pass` esconde a falha, então o comportamento muda de um dia para o outro sem aviso.
- Uso do resultado: `item["laya"]`, `resumo["laya"]` e `resumo["pareamento_trifasico"]` são gravados no JSON
  (1,4 KB por inspeção de 3 regiões) e nenhum arquivo de `app/` os lê. A severidade exibida continua sendo a
  determinística: o próprio módulo fixa `choice` nela.
- Calibração: as constantes da arbitragem (logito base de reflexo −3,2, acréscimos de 2,8, 1,2, 1,4, 0,9,
  escalas 1,2 / 2,2 / 4,0) estão escritas no código, não ajustadas em dados. O benchmark
  (`scripts/benchmark_laya_pyron.py`) usa dados gerados por `np.random`; os ganhos anunciados (ECE, falsos
  alarmes de reflexo, MAE em vídeo) valem para esse cenário sintético, não para inspeções reais.

O que fazer: separar a arbitragem (Python puro) da parte que precisa de `torch`, por exemplo um módulo
`nucleo/classificacao/arbitragem.py` sem `torch`, ou importar o `torch` dentro de `LAYAHead`. Esforço baixo.
Antes de mostrar "revisar" em tela, validar em inspeções reais rotuladas por alguém. O pedido ao Gabriel já
está no diário de 10/11.

### 5.2 Erro de nome em `_imagem_rgb_para_analise` (medido)

`app/servidor.py:517` usa `nucleo.paleta`, mas o arquivo só faz `from nucleo import analise, barra, ...`: o nome
`nucleo` não existe. Chamada com imagem ausente, a função levanta `NameError` (reproduzido). Atinge
`_obter_imagem_rgb()` quando a inspeção não tem a imagem colorida, ou seja, segmentação, classificação e
metodologia completa respondem 500 nesse caso. Correção: chamar `render.colorir(matriz, nome="ferro")` direto
(é o que a linha seguinte já faz) e cobrir com um teste. Esforço baixo.

### 5.3 Falhas engolidas (constatado)

Há 59 `except Exception` em `app/` e `nucleo/`, 12 seguidos de `pass`. Os que mais pesam: `analise.py:647`
(LAYA), `servidor.py:679` (uma região que falha no SAM 2 some sem aviso) e `servidor.py:532`. Regra sugerida:
`except` amplo só com registro em log e, quando muda o resultado, com aviso em `avisos_analise`.

### 5.4 `servidor.py` e a trava global (constatado; curadoria 2 e 6)

- 127 rotas e a regra de vários domínios no mesmo arquivo. Divisão natural por `APIRouter`: análises (23),
  medição (28), cadastro (11), vídeos (9), treinos e avaliações (13), celular (5), configuração e time,
  monitor e alertas, acesso. `_GRUPOS_DAS_ROTAS` e `testes/test_acesso.py` já garantem que nada fica sem perfil
  durante a mudança.
- `_trava` é usada em 18 pontos: uma análise, uma edição ou um recálculo de cada vez, para todos os usuários.
  No modo local não aparece; no modo servidor vira fila. O que precisa de exclusão é a sessão do modelo e a
  gravação da mesma inspeção, não o processo inteiro. Caminho: trava por inspeção para edição (a `revisao` já
  cobre o conflito) e uma fila de trabalhos para detecção.
- Estado em variáveis de módulo (`armazenamento`, `ocr`, `_segmentador_sam2`, `_classificador_dinov2`,
  `_registro_med`): funciona, mas obriga os testes a recarregar o módulo. Ao dividir em roteadores, passar a um
  objeto de contexto criado no `lifespan`.

### 5.5 Dados na ida e na volta (medido; curadoria 1 e 4)

- A matriz em base64 é 93 % da resposta de abrir uma inspeção (99 de 107 KB em 160 × 120). Uma rota binária
  (`/api/analises/{id}/matriz`) com `float32` cai para 75 KB e deixa o JSON em 7,5 KB; com cache no navegador,
  reabrir a inspeção não baixa a matriz de novo.
- `armazenamento.listar()` (`app/armazenamento.py:562`) abre o JSON completo de todas as inspeções. Em 10 itens
  são 3,8 ms; a curadoria mediu 884 ms e 12 MB em 6.000. As colunas para a lista já existem na tabela.
- `/api/pendencias` e `/api/equipamentos` partem da mesma lista completa: ganham junto.

### 5.6 Módulos em paralelo no núcleo (constatado)

| Assunto | Caminho principal | Em paralelo |
|---|---|---|
| Medida dimensional | `nucleo/medicao/` (DA3, MoGe-2, SAM 2.1 pelo `transformers`, homografia) | `nucleo/metrologia/` + `pipeline/` + `segmentacao/` (pacote `sam2`, Criminisi, pontos de fuga) |
| Semelhantes entre fases | grupo por classe em `analisar_regioes` | `agrupar_homologos_trifasicos` (afinidade DINOv2), que só muda a severidade para a classe genérica "componente" com DINOv2 |
| Decisão | severidade determinística da NBR 15866 | LAYA (probabilidades, conjunto conformal, rota de revisão) |
| Aceleração | NumPy / OpenCV | `nucleo/aceleradores/` (Mojo sem binário) |

Nada disso está errado como pesquisa. O custo é de manutenção e de leitura: quem chega não sabe qual é o
caminho do produto. Sugestão: marcar no cabeçalho de cada módulo "produto" ou "experimental", manter o
experimental fora do caminho de `analisar_regioes` e do import do servidor, e exigir medida em dado real para
promover.

`nucleo/analise.py` também cresceu para 763 linhas com três assuntos (medição, norma, relação entre peças).
Separar a norma (`severidade.py`) do resto facilita conferir o código contra a NBR.

### 5.7 Dependências e ambiente (constatado; curadoria 8 e 10)

- `pyproject.toml` declara só `numpy`, `pillow` e `scipy`. FastAPI, uvicorn, reportlab, OpenCV e ONNX Runtime
  não estão declarados; `nucleo.classificacao` falta na lista de pacotes do setuptools.
- `opencv-python` 5.0.0.93 e `opencv-python-headless` 4.10.0.84 continuam instalados juntos (mesmo módulo `cv2`).
- O motor padrão do laudo é o Typst, mas o pacote não está neste `.venv`: aqui o laudo sai pelo reportlab.
  Vale um aviso em Configurações › Sobre dizendo qual motor está em uso.
- `import app.servidor` carrega o OpenCV e o reportlab na subida. Importar o reportlab só ao gerar laudo por
  ele reduz a subida; ganho pequeno, a medir.

### 5.8 Repositório (constatado)

- `.agents/` tem 13.147 arquivos no git (6,6 MB). Pedido de retirada já no diário (Gabriel decide).
- `apresentacao_mvp/` guarda o `three.module.js` (53.044 linhas) em duas pastas idênticas; a pasta soma 10,9 MB.
- `docs/` e `testes/` têm 28,5 e 28,4 MB cada (capturas, relatórios visuais, gabarito). Considerar Git LFS ou
  manter fora do git o que é saída gerada (`testes/relatorios_visuais/`).
- Não há integração contínua (curadoria 11). Com dois autores e dois assistentes no mesmo `main`, é o item de
  processo com melhor retorno.
- `docs/como-trabalhar.md` (ainda fora do git) cita uma pasta `tests/` que não existe; só `testes/`.

### 5.9 Interface antiga (constatado; curadoria 7)

`app/estatico/` tem 10.074 linhas e ainda é necessária por três motivos: `/antiga`, a montagem `/marca` e a
página do celular (`app/celular.py` e o empacotador da apresentação apontam para ela). Para retirar a antiga:
mover `celular.*`, `medir_celular.*` e `marca/` para uma pasta própria e só então apagar o resto.

---

## 6. Otimização de modelo

### 6.1 Onde está o tempo

Com a placa pronta, uma imagem radiométrica leva 133 a 158 ms, dos quais 93 a 104 ms são a detecção
(pré-processamento, RF-DETR no DirectML, pontos quentes). Leitura (4 a 6 ms) e severidade (2 a 7 ms) não
pesam. No caminho estimado, o OCR domina (1,5 s na curadoria). Na CPU, 325 ms de detecção.

### 6.2 Velocidade

| # | Ação | Ganho esperado | Base | Esforço |
|---|---|---|---|---|
| 1 | Tirar o `torch` do caminho da análise (5.1) | −4,5 s na primeira análise, −480 MB | medido | baixo |
| 2 | Pré-aquecer modelo e OCR também no modo local, em outro fio, depois de a janela abrir | primeira análise de 2,5 s para cerca de 0,15 s | hoje só pré-aquece com monitor ligado ou no modo servidor | baixo |
| 3 | Sem placa, usar o INT8 também na importação manual | 483 para 329 ms, mesmo mAP50 (curadoria 3) | medido em 07/11 | baixo; a inspeção passa a registrar o INT8 |
| 4 | Liberar a sessão da CPU quando a da placa estiver conferida | memória (o processo fica em 857 MB com as duas) | a medir | baixo |
| 5 | ONNX em FP16 para o DirectML | tempo e memória da placa | a medir, com paridade; no TensorRT o FP16 perdeu uma detecção | médio; gerar na máquina do Gabriel (o pacote `onnx` é barrado aqui) |
| 6 | Entrada menor que 640 × 640 ou variante menor da família RF-DETR | tempo quase proporcional à área | a medir com `ml/avaliacao.py`; as variantes disponíveis precisam ser conferidas na documentação do RF-DETR | médio; exige novo treino |
| 7 | OCR só nos dois rótulos da escala, ou na placa (curadoria 5) | caminho estimado de 1,5 s | medido em 07/11 | médio |

Regra para qualquer item da tabela: medir com `python -m nucleo.detectores.benchmark --modelo <pasta>
--paridade` antes e depois, e registrar o resultado no `cartao.json` ou no relatório do modelo.

### 6.3 Acerto

O que limita o modelo hoje é o conjunto de dados, não a rede:

- 111 fotos de treino, 25 de validação e 27 de teste, de uma subestação e uma câmera (FLIR C5). O teste mede
  bem a memória daquele local e pouco a generalização.
- Uma classe de equipamento (para-raio e três partes). Bucha, conexão, seccionadora, TC e TP não têm modelo.
- Sem medida de concordância da severidade com especialista (meta 85 %) nem do erro contra o software da FLIR
  (meta 0,5 °C).
- O dataset é CC BY-NC-SA: uso comercial pede dados próprios.

Ações, em ordem de retorno:

1. **Conjunto de validação fixo e externo** (outra subestação ou outra câmera), nunca usado em treino, rodado
   a cada modelo novo. `ml/avaliacao.py` e a tela Modelos › Avaliação já comportam.
2. **Correções da Análise como rótulos.** Cada caixa movida, apagada ou reclassificada pelo usuário é um
   rótulo gratuito. Exportar em COCO a partir da tabela `regioes` (origem `modelo:` contra origem manual).
3. **Erro de Tmáx por peça como métrica principal.** Já existe em `ml/avaliacao.py`; é o que importa para o
   laudo e tolera caixa imperfeita.
4. **Limiar de confiança por classe** em vez de um só (0,5): terminais têm AP50 menor (0,84 e 0,73).
5. **Registro de versão do modelo em cada inspeção**: hoje fica o nome e o id; incluir o hash do ONNX permite
   reprocessar e comparar quando o modelo mudar.

### 6.4 Medição em foto comum

Não medido neste levantamento. O que a documentação registra: Depth Anything 3 em 2 s por foto com erro de
5,1 % (contra 20 s e 8,1 % do MoGe-2). Ponto de atenção constatado: `/api/medicao/estado` importa o `torch`
só para dizer se há CUDA, e o medidor fica em cache até o processo fechar (Codex, 31/10). Vale o mesmo
cuidado do item 5.1: consultar estado sem importar o `torch`.

---

## 7. Adição de funções

### 7.1 Onde cada tipo de função encaixa

| Quero acrescentar | Ponto de extensão | O que tocar |
|---|---|---|
| Classe nova de componente | modelo com `cartao.json` + `nucleo/referencias.py` (MTA e tipo de aquecimento) | `NOMES_CLASSES`, textos; sem mudança na análise |
| Detector novo | subclasse de `Detector` ou pasta em `modelos/` | `detectores.listar()` |
| Fonte nova de imagem | `nucleo/entrada.py` (devolver `ImagemTermica`) ou fonte automática em `monitoramento.py` | `FONTES_AUTOMATICAS` |
| Critério ou norma | dicionário de critérios (`CRITERIOS_PADRAO`, `CRITERIOS_NETA`) | Configurações › Critério; `site/teste.js` se mudar o padrão |
| Tela nova | arquivo em `js/telas/`, rota em `js/rotas.js`, textos em `textos.js` | lista `CASCA` do `sw.js` |
| Rota nova | hoje `servidor.py`; depois da divisão, o roteador do assunto | `_GRUPOS_DAS_ROTAS` em `acesso.py` |
| Campo novo na inspeção | o JSON aceita; para consultar, coluna nova e versão de esquema | `_indexar()`, `montar_dados()` do laudo se aparecer no PDF |
| Motor de placa | `provedores.py` | benchmark e paridade |

### 7.2 Candidatas

Esforço: baixo (até 2 dias), médio (até 2 semanas), alto (mais). "Depende de" indica o que deve vir antes.

| Função | Valor | O que já existe | Esforço | Depende de |
|---|---|---|---|---|
| Exportar correções da Análise como rótulos de treino | melhora o modelo com o uso | tabela `regioes` com `origem`; leitor COCO em `ml/dados.py` | baixo a médio | nada |
| Mais classes (bucha, conexão, seccionadora, TC/TP) | cobre o resto da subestação | contrato do modelo e biblioteca de componentes | alto (dados e rótulos) | conjunto de validação (6.3) |
| Fila de trabalhos para análise e laudo em lote | modo servidor sem fila única; lote | `run_in_threadpool`, fio da placa | médio | divisão do servidor (5.4) |
| Lista de inspeções paginada e por colunas | lista rápida com milhares de itens | colunas e índices no banco | baixo | nada |
| Matriz por rota binária | abrir inspeção com 7,5 KB de JSON | `objetos.matriz_para_bytes` | baixo | nada |
| Câmera fixa RTSP/ONVIF como fonte | monitoramento contínuo | `monitoramento.py`, caminho de vídeo em `nucleo/video.py` | médio | câmera para testar |
| API `/v1` com chave por cliente e webhook de severidade | integração com outros sistemas | OpenAPI do FastAPI, grupos de acesso | médio | divisão do servidor |
| Ordem de serviço em SAP PM ou Maximo | a pendência vira trabalho no sistema do cliente | pendências com status, prazo e histórico | alto | API `/v1` |
| Alerta automático por WhatsApp Business | tira o passo manual do `wa.me` | destinatários por nível no time | médio | conta e aprovação da Meta |
| Equipamento como cadastro, não texto digitado | histórico que não se parte por erro de digitação | tabelas `instalacoes` e `equipamentos`, `app/cadastro_medidas.py` | médio | nada |
| Tendência com intervalo de confiança e sazonalidade | previsão mais honesta que a reta | `equipamentos.tendencia()` e `projecao_mta()` (mínimos quadrados) | médio | séries reais longas |
| Sinal "conferir" do LAYA na Análise | aponta medida em fronteira de faixa | `item["laya"]["route"]` já calculado | baixo na tela | validação em dado real (5.1) |
| Várias empresas no mesmo servidor | hospedagem | perfis e sessões | alto | banco em PostgreSQL |
| Remover GPS do EXIF ao guardar | LGPD | leitura de EXIF em `entrada.py` | baixo | decisão do usuário |
| Integração contínua (`pytest -m "not lento"`) | segurança para dois autores | suíte de 469 testes em cerca de 85 s | baixo | nada |

### 7.3 Lista de conferência para função nova

1. Rota no grupo certo em `_GRUPOS_DAS_ROTAS` (senão o servidor responde 403 e o teste falha).
2. Módulo JS novo na lista `CASCA` do `sw.js`; texto em `textos.js`; cor e medida só por token.
3. Import pesado (`torch`, `transformers`, `sam2`) só dentro da função que usa, nunca no topo de módulo que
   o servidor ou `analise.py` importam. Conferir com `'torch' in sys.modules` depois de uma análise.
4. Dependência nova declarada no `pyproject.toml` com a licença conferida (MIT, Apache 2.0, BSD).
5. Campo que aparece no laudo: `laudo.py`, `montar_dados()` e o modelo Typst juntos.
6. Teste, e entrada no diário da equipe.

---

## 8. Ordem sugerida

1. **Correções de baixo custo:** 5.1 (import do `torch`), 5.2 (erro de nome), aviso do motor do laudo,
   pré-aquecimento no modo local.
2. **Dados na ida e na volta:** lista por colunas com paginação e matriz binária.
3. **Estrutura:** dividir `servidor.py` em roteadores; trava por inspeção; marcar módulos experimentais.
4. **Processo:** integração contínua; dependências declaradas; uma só versão do OpenCV; `.agents/` fora do git.
5. **Modelo:** conjunto de validação externo, exportação das correções como rótulos, depois classes novas.
6. **Plataforma:** fila de trabalhos, API `/v1`, câmera fixa.

---

## 9. Limites deste levantamento

- Leitura completa de `nucleo/analise.py`, `nucleo/detectores/__init__.py` e `onnx_modelo.py`; leitura parcial
  de `app/servidor.py` e `app/armazenamento.py`; os demais módulos foram lidos pelo cabeçalho, pelos imports e
  pela lista de funções. Não é revisão linha a linha.
- Medidas numa máquina, com 10 inspeções de demonstração e uma imagem radiométrica. O caminho estimado, a
  medição em foto, o SAM 2 e o DINOv2 não foram medidos (os dois últimos não rodam neste `.venv`).
- A interface não foi perfilada no navegador; a segurança do modo servidor não foi auditada.
- Os ganhos marcados "a medir" são hipótese até alguém medir.

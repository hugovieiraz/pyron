# Roteiro: revisão da arquitetura do Pyron (35 slides)

Proposta de 12/11/2026, a pedido do coordenador. É só o roteiro: o que cada slide mostra e diz. Nada foi montado.

Diferença para o `roteiro.md` de 07/11 (palestra de 50 min, "Pyron por dentro"): aquele conta uma história;
este é uma revisão por parte do sistema. Os números daquele roteiro foram reaproveitados e atualizados onde
mudaram (commits, linhas, rotas, testes).

Segunda versão (12/11): a primeira repetia a mesma ficha de cinco campos em 24 slides seguidos e ficou
monótona. Agora cada slide tem um elemento principal diferente (imagem, gráfico, tabela, fluxo, número) e a
ficha virou uma faixa fina no rodapé.

## Como os slides variam

**Um elemento principal por slide, e nunca o mesmo tipo duas vezes seguidas.** Nove tipos:

| Tipo | O que ocupa o slide | Quantos |
|---|---|---|
| Imagem | uma captura real ou foto, com uma frase | 3 |
| Mosaico | três ou quatro imagens pequenas em sequência | 4 |
| Antes e depois | duas imagens ou duas colunas lado a lado | 4 |
| Anotado | imagem, fórmula ou trecho de arquivo com setas e rótulos | 3 |
| Gráfico | barras, linha ou rosca, com os valores escritos | 7 |
| Tabela | poucas linhas, uma coluna em destaque | 3 |
| Fluxo | etapas ligadas por setas | 4 |
| Diagrama | blocos em camadas, régua ou matriz | 4 |
| Número | um número grande e uma frase | 3 |

**O título é uma afirmação, não um rótulo.** "A temperatura sai da física da câmera", e não "Radiométrico".

**Pouco texto no corpo:** no máximo três linhas curtas. O que explica é a fala.

**A ficha fica no rodapé dos slides de parte (8 a 31),** numa faixa só, sempre no mesmo lugar:
`Bibliotecas · Inspirado em · Onde no código`, mais a etiqueta de estado no canto (**em uso**, **opcional**,
**experimental**). Assim o coordenador acha a mesma informação em todo slide sem ela ser o slide.

**Aberturas de bloco** não são slides à parte: o nome do bloco aparece numa etiqueta acima do título.

## Blocos e tempo

| Bloco | Slides | Assunto | 45 min | 30 min |
|---|---|---|---|---|
| 0. Introdução | 1 a 3 | o que é, o problema, o caminho de uma inspeção | 3 | 2 |
| 1. Visão geral | 4 a 7 | camadas, formas de rodar, mapa do repositório, bibliotecas | 4 | 2 (slides 4 e 7) |
| 2. Do pixel à temperatura | 8 a 11 | entrada, radiométrico, estimado, vídeo | 5 | 3,5 (8, 9, 10) |
| 3. Detecção | 12 a 16 | contrato do modelo, regra, RF-DETR, combinado, motores | 6 | 4,5 (12, 13, 14, 16) |
| 4. Severidade e acompanhamento | 17 a 19 | norma, equipamentos e pendências, laudo | 4 | 2,5 (17, 18) |
| 5. Medição e modelos fundacionais | 20 a 23 | foto comum, referência e vídeo, SAM 2 + DINOv2, LAYA | 5 | 3,5 (20, 22, 23) |
| 6. Servidor, dados e interface | 24 a 29 | FastAPI, acesso, banco, captura, interface, janela | 6 | 3 (24, 26, 28) |
| 7. Treino e qualidade | 30 a 31 | treino e avaliação, testes | 2 | 1 (30) |
| 8. Otimização | 32 a 33 | o que já foi feito, o que falta | 3 | 2,5 |
| 9. Curiosidades e fecho | 34 a 35 | o código em números, próximos passos | 2 | 1,5 |
| Fala | | | 40 | 26 |
| Perguntas | | | 5 | 4 |

O tempo combinado é de 30 a 45 min. O arquivo de slides é um só, com os 35; muda quantos são apresentados.

- **45 min:** os 35 slides, cerca de 70 s por slide.
- **30 min:** 25 slides apresentados, cerca de 60 s por slide. Os outros 10 vão para o fim, como apêndice:
  5, 6, 11, 15, 19, 21, 25, 27, 29 e 31.
- **Entre os dois:** voltar do apêndice nesta ordem, um minuto cada: 5, 19, 31, 27, 15, 25, 6, 21, 29, 11.

---

## Slide a slide

Em cada slide: **tipo**, o **elemento** principal (com o arquivo que já existe, ou "a produzir"), o **texto**
que aparece, o **rodapé** e a **fala**.

### Bloco 0. Introdução

**1. Pyron: manutenção preditiva por termografia** · Imagem
- Elemento: termograma em tela cheia no palco grafite, com a logo (`site/img/termograma-transformador.webp`,
  `marca/vetor/pyron-logo-escuro.svg`).
- Texto: Revisão da arquitetura. Versão 0.9.0. Novembro de 2026. Hugo Vieira e Gabriel Sena.

**2. Da foto térmica ao laudo, sem planilha no meio** · Antes e depois
- Elemento: duas colunas. Esquerda, "Hoje": foto do técnico em campo (`site/img/tecnico-campo.webp`) e
  quatro passos manuais (câmera, análise a olho, planilha, laudo à mão). Direita, "Com o Pyron": a tela do
  Painel (`site/img/tela-painel.webp`).
- Texto: a imagem entra e sai com as peças, a temperatura de cada uma, a severidade, a pendência e o laudo.
- Fala: é um software de engenharia; a IA é uma das partes.

**3. O caminho de uma inspeção** · Fluxo
- Elemento: sete etapas em linha, com ícone: Capturar → Ler a temperatura → Achar as peças → Classificar →
  Acompanhar → Pendência → Laudo. Embaixo, menores: Medição, Modelos, Configurações.
- Texto: nenhum além dos nomes das etapas.
- Fala: os próximos slides seguem esta ordem. Cada etapa volta acesa, pequena, no canto do slide que trata
  dela (serve de "onde estamos").

### Bloco 1. Visão geral

**4. Seis camadas, cada uma só conhece a de baixo** · Diagrama
- Elemento: blocos empilhados: Janela → Interface → API → Serviços → Núcleo → Dados. Ao lado, solto, o
  Treino, com uma seta que entrega "modelo.onnx + cartao.json" ao Núcleo.
- Texto: uma palavra por camada e a tecnologia (C# ou Rust · JavaScript · FastAPI · Python · NumPy e ONNX ·
  SQLite).
- Fala: o núcleo não conhece o servidor; a interface só fala com a API.

**5. O mesmo código roda de três jeitos** · Mosaico
- Elemento: três capturas com legenda curta. Local (`docs/v09/capturas/f5/local-painel.jpg`), tablet no
  modo servidor (`docs/interface/capturas/v09/painel-820x1180.png`), tela de entrada com login
  (`docs/v09/capturas/f1/01-entrar-claro.png`).
- Texto: Local, sem internet e sem login · Tablet, como aplicativo · Servidor, com login e perfis.
- Fala: há ainda a versão enxuta para apresentações e o site com teste no navegador.

**6. Onde está o código** · Gráfico
- Elemento: barras horizontais, linhas por pasta. `nucleo/` 13.089 · `testes/` 10.050 · `app/` 9.785 ·
  `app/interface/` 9.061 · `scripts/` 3.406 · `ml/` 3.076 · `apresentacao/` 1.194 · `lancador/` 915 ·
  `desktop/` 582.
- Texto: uma frase sobre o papel de cada pasta, dentro da própria barra.
- Fala: o arquivo mais alterado do projeto é `app/servidor.py`, em 48 commits.

**7. Bibliotecas por papel** · Tabela
- Elemento: tabela de sete linhas, com a coluna "Papel" em destaque.

  | Papel | Bibliotecas |
  |---|---|
  | Web | FastAPI 0.141, Starlette, Uvicorn |
  | Conta e imagem | NumPy 2.4, SciPy 1.17, Pillow 12.3, OpenCV |
  | IA em uso | ONNX Runtime 1.24 (DirectML, TensorRT, CUDA), RapidOCR 1.4 |
  | Treino | PyTorch 2.14, RF-DETR, supervision |
  | Medição | Depth Anything 3, MoGe-2, SAM 2.1 (`transformers` 5.17) |
  | Laudo e dados | Typst, reportlab, `sqlite3`, boto3, psycopg |
  | Segurança | biblioteca padrão (scrypt, hmac, secrets) |

- Texto: regra de licença numa linha: MIT, Apache 2.0, BSD e OFL; nada GPL, AGPL ou CC BY-NC.
- Fala: a partir daqui, cada slide repete no rodapé só as bibliotecas daquela parte.

### Bloco 2. Do pixel à temperatura

**8. Toda imagem vira a mesma coisa: uma matriz de temperatura** · Fluxo
- Elemento: árvore de decisão com três saídas. "Tem dados da câmera?" → temperatura medida. "Tem barra de
  escala?" → temperatura estimada. "Nenhum dos dois" → só a imagem, severidade "Sem medida". As três setas
  chegam à mesma caixa: matriz em °C.
- Texto: 9 ms para ler um termograma radiométrico.
- Rodapé: Pillow, NumPy · decisão de projeto · `nucleo/entrada.py` · em uso.

**9. A temperatura sai da física da câmera** · Anotado
- Elemento: a fórmula grande no centro, T = B / ln(R1 / (R2 · (S + O)) + F) − 273,15, com uma seta para
  cada termo: S, o valor bruto do sensor (16 bits, 160 × 120); B, R1, R2, O e F, constantes gravadas no
  arquivo; e uma chave em S: "corrigido por emissividade, reflexo, atmosfera e janela".
- Texto: 1 ms a conversão.
- Rodapé: NumPy · Planck na forma da FLIR; exiftool; Thermimage (Tattersall, 2017) · `nucleo/flir.py` · em uso.
- Alternativa de elemento: o gráfico `testes/relatorios_visuais/mvp_25_plots/app1_plot1_inversao_planck_radiometrica.png`.

**10. Sem o arquivo da câmera, a cor conta a temperatura** · Antes e depois
- Elemento: à esquerda, a imagem colorida com a barra de escala, com a barra e os dois números contornados;
  à direita, a matriz de temperatura recuperada. Entre as duas, quatro passos pequenos: achar a barra, ler
  os números (OCR), casar cada cor com a barra, converter em °C. A produzir, com uma imagem do `pyron-demo`.
- Texto: 1,5 s por imagem · erro mediano de 0,5 °C por peça · acima do topo da escala a temperatura não volta.
- Rodapé: OpenCV, SciPy, RapidOCR · PP-OCR; inversão da paleta própria · `nucleo/paleta.py`, `nucleo/barra.py` · em uso.
- Alternativa: `mvp_25_plots/app1_plot3_reconstrucao_barra_vs_radiometrico.png`.

**11. O vídeo é a câmera ao vivo, quadro a quadro** · Número
- Elemento: o número de quadros por segundo em tamanho grande, sobre uma tira de quatro quadros do vídeo
  com as caixas (`docs/interface/capturas/etapa5c/video-analisando.png` como base).
- Texto: tabela de cor montada uma vez · OCR só quando a escala muda.
- Rodapé: OpenCV, NumPy · desenvolvimento próprio · `nucleo/video.py`, `app/videos.py` · em uso.
- A produzir: medir os quadros por segundo no `dados/video_demo.mp4`.

### Bloco 3. Detecção

**12. O modelo é uma pasta: trocar não muda o programa** · Anotado
- Elemento: à esquerda, a pasta `modelos/<id>/` com os dois arquivos; à direita, um trecho do `cartao.json`
  com quatro setas: "o que a rede olha" (`entrada.fonte`), "tamanho" (640 × 640), "como ler a saída"
  (`saida.formato`), "a partir de que confiança" (`limiar_confianca`).
- Texto: o Pyron usa o modelo sem precisar do PyTorch.
- Rodapé: ONNX Runtime · cartão de modelo; formato ONNX · `nucleo/detectores/` · em uso.

**13. Ponto quente sem IA: quatro passos de conta** · Mosaico
- Elemento: a mesma imagem em quatro quadros: termograma → equipamento separado do céu (Otsu) → diferença
  para a média da vizinhança → regiões marcadas. A produzir com `nucleo/detectores/pontos_quentes.py`.
- Texto: 4 °C acima da vizinhança · 1,9 ms por imagem.
- Rodapé: NumPy, SciPy · Otsu (1979) · `nucleo/detectores/pontos_quentes.py` · em uso.
- Alternativa: `mvp_25_plots/app2_plot2_detector_pontos_quentes_morfologico.png`.

**14. O modelo acha o para-raio e as partes dele** · Gráfico
- Elemento: à esquerda, a tela de Análise com as caixas (`docs/interface/capturas/v09/analise-1536x816.png`).
  À direita, barras do AP50 por parte: para-raio 0,99 · aletas 1,00 · terminal superior 0,84 · terminal
  inferior 0,73, com uma linha no geral, 0,891.
- Texto: RF-DETR Medium · 163 fotos (111, 25, 27) · 18 min de treino · erro de temperatura 0,0 °C na mediana.
- Rodapé: PyTorch e RF-DETR no treino, ONNX Runtime no uso · RF-DETR (2025); DETR (2020); DINOv2 (2023) ·
  `modelos/para-raios-rfdetr-local-20260930-1627` · em uso.
- Fala: uma subestação, uma câmera, uma classe de equipamento. Os terminais são a parte mais fraca.

**15. Cada pixel quente pertence a uma peça só** · Antes e depois
- Elemento: a mesma imagem duas vezes. Antes: as caixas do modelo, sobrepostas, com o mesmo pixel quente
  contado em três regiões. Depois: as partes cortadas dentro do para-raio e numeradas. A produzir.
- Texto: para-raio repetido sai · aletas ficam entre os terminais · ponto quente dentro de peça não repete.
- Rodapé: NumPy · regra vinda do uso · `Combinado` em `nucleo/detectores/__init__.py` · em uso.

**16. O mesmo modelo, quase sete vezes mais rápido na placa** · Gráfico
- Elemento: quatro barras horizontais em ms: processador 483 · processador com INT8 329 · placa pelo
  DirectML 71 · TensorRT 27. A última em outro tom e com a nota "GTX 1650, outra máquina".
- Texto: escolha automática: TensorRT > CUDA > DirectML > processador.
- Rodapé: ONNX Runtime, TensorRT 10 · quantização dinâmica; TensorRT · `provedores.py`, `placa.py` · em uso.
- Fala: o Controle Inteligente de Aplicativos barra DLL sem assinatura; por isso a placa entra pelo
  DirectML, assinado pela Microsoft.

### Bloco 4. Severidade e acompanhamento

**17. Três critérios, vale o pior** · Tabela
- Elemento: tabela com as cinco cores de severidade na primeira coluna.

  | Nível | ΔT entre fases | ΔT em para-raio e isolador | % da MTA | Reinspeção |
  |---|---|---|---|---|
  | Normal | abaixo de 5 °C | abaixo de 2 °C | abaixo de 60 % | 365 dias |
  | Atenção | 5 °C | 2 °C | 60 % | 90 dias |
  | Programar | 10 °C | 5 °C | 70 % | 30 dias |
  | Urgente | 20 °C | 10 °C | 80 % | 7 dias |
  | Imediato | 40 °C | | 100 % | 1 dia |

  A tabela arredonda: no código os cortes são 5,0 · 10,1 · 20,1 · 40,1 °C e 60,1 · 70,1 · 80,1 · 100,1 %.
- Texto: o ΔT é corrigido pela carga: (100 / carga)².
- Rodapé: NumPy · NBR 15866, NBR 15572, NETA MTS, Infraspection, IEC 60099-5 · `nucleo/analise.py` · em uso.
- Fala: falta conferir os limites contra a edição vigente da norma e medir a concordância com um
  especialista.

**18. O equipamento ao longo do tempo** · Imagem
- Elemento: a tela do Equipamento, com o gráfico da temperatura no tempo, os pontos na cor da severidade
  (`docs/manual/imagens/m_equipamento.png`).
- Texto: tendência em °C por mês · projeção até 100 % da MTA, sempre como estimativa.
- Rodapé: biblioteca padrão · elevação projetada da NBR 15866 · `app/equipamentos.py`, `app/pendencias.py` · em uso.

**19. O laudo: mesmo conteúdo, dois motores** · Antes e depois
- Elemento: as duas páginas lado a lado, reportlab e Typst (`docs/v09/laudo/lado-1-p01.jpg`).
- Texto: 111 → 32 ms por inspeção · texto do usuário entra só como dado, nunca como código.
- Rodapé: Typst, reportlab, Noto Sans · separar conteúdo de forma · `app/laudo_typst.py`, `app/laudo.py` · em uso.

### Bloco 5. Medição e modelos fundacionais

**20. Medir um objeto numa foto de celular** · Anotado
- Elemento: a tela de Medição com o resultado (`docs/interface/capturas/medicao/medir_resultado_claro.png`),
  com três rótulos: "duas pontas marcadas", "profundidade por pixel", "distância em 3D".
- Texto: 2 s por foto com o Depth Anything 3 · a focal vem do EXIF.
- Rodapé: PyTorch, `transformers`, OpenCV · Depth Anything 3 (2025); MoGe-2 (2025); SAM 2 (2024) ·
  `nucleo/medicao/` · opcional.

**21. Um post-it de 8 cm reduz o erro a um quarto** · Gráfico
- Elemento: barras agrupadas, erro mediano em %. Sem referência: Depth Anything 3 19,8 · MoGe-2 29,6. Com
  post-it: Depth Anything 3 5,1 · MoGe-2 8,1.
- Texto: 31 fotos, 55 medidas, um Galaxy S23.
- Rodapé: OpenCV, NumPy · homografia (Hartley e Zisserman); Lucas-Kanade; Zhang · `referencia_auto.py`,
  `plano_ref.py`, `video_keyframes.py` · opcional.
- Fala: não dá para pôr post-it em equipamento energizado; por isso existe o caminho por vídeo e por plano.

**22. Medir só a peça, não a caixa em volta** · Mosaico
- Elemento: quatro quadros: caixa do detector (pega céu e estrutura) → máscara do SAM 2 → contorno →
  temperatura só dos pixels da peça (`testes/relatorios_visuais/real_01_segmentacao_sam2_defectsam_flir.png`
  ou `mvp_25_plots/app2_plot1_efeito_ceu_sam2_vs_bbox.png`).
- Texto: 1 a 8 s por imagem no processador · roda sob demanda, no botão Medir.
- Rodapé: PyTorch, `sam2`, `transformers` · SAM 2; DINOv2; Grounding DINO; Criminisi et al. (2000); NOCTIS;
  AnomalyDINO · `segmentacao/`, `classificacao/`, `metrologia/`, `pipeline/` · experimental.
- Fala: depende do pacote `sam2`, que não está em todas as máquinas; ainda sem medida de acerto em
  inspeções reais.

**23. Quando a medida cai na fronteira, pedir revisão** · Diagrama
- Elemento: uma régua de ΔT com as faixas coloridas (5, 10, 20, 40 °C) e um ponto em 19,9 °C, colado na
  fronteira de "urgente". Acima do ponto, cinco barrinhas de probabilidade, duas delas altas. Uma etiqueta:
  "revisar". A produzir.
- Texto: a severidade exibida continua sendo a da norma.
- Rodapé: PyTorch, NumPy · LAYA (Vessio); predição conformal; calibração por temperatura ·
  `nucleo/classificacao/laya_aggregator.py` · experimental.
- Fala: calculado e gravado em cada inspeção; ainda não aparece em tela; avaliado só em dados sintéticos.

### Bloco 6. Servidor, dados e interface

**24. 127 rotas, e a medição é a maior família** · Gráfico
- Elemento: rosca ou barras: medição 28 · análises 23 · cadastro 11 · vídeos 9 · treinos 8 · outras 48.
- Texto: a análise roda fora do laço de eventos · abrir uma inspeção leva 13,5 ms.
- Rodapé: FastAPI, Starlette, Uvicorn · ASGI; OpenAPI · `app/servidor.py` · em uso.

**25. Quem pode o quê** · Tabela
- Elemento: matriz com os perfis nas colunas e as ações nas linhas, marcadas com ponto.

  | | Técnico | Engenheiro | Engenheiro que assina |
  |---|---|---|---|
  | Ver, enviar imagem, comentar | sim | sim | sim |
  | Mudar pendência que não seja urgente nem imediata | sim | sim | sim |
  | Revisar: editar regiões, reprocessar, apagar | | sim | sim |
  | Emitir laudo | | | sim |

  Abaixo da matriz, uma linha: Administrador é uma marca à parte, em qualquer perfil, e libera
  configurações, modelos, treinos e backup.
- Texto: rota nova sem grupo de acesso responde 403 e derruba um teste.
- Rodapé: biblioteca padrão · scrypt (RFC 7914); cookie HttpOnly e SameSite · `app/acesso.py` · em uso.

**26. O JSON é a verdade; as tabelas servem à consulta** · Diagrama
- Elemento: três blocos ligados. Inspeção em JSON (SQLite, modo WAL) → tabelas derivadas (regiões,
  pendências, parâmetros) → BI. No terceiro bloco, um recorte do painel
  (`testes/relatorios_visuais/recortes_dashboard_powerbi/recorte_01_p1_visao_executiva_completa.png`). Ao
  lado, os arquivos pesados com SHA-256: pasta local ou S3.
- Texto: esquema na versão 3, com migração numa transação.
- Rodapé: `sqlite3`, boto3, psycopg · esquema estrela para o BI · `app/armazenamento.py`, `app/objetos.py`,
  `app/exportar_postgres.py` · em uso.

**27. O celular vira câmera pelo QR** · Imagem
- Elemento: a tela com o QR e o celular ligado (`docs/interface/capturas/etapa5c/celular-ligado.png`); se
  houver, uma foto real do celular apontado para a câmera térmica.
- Texto: 5 a 15 quadros por segundo · HTTPS gerado na hora · só as rotas do celular ficam abertas na rede.
- Rodapé: FastAPI (WebSocket), OpenCV · câmera do navegador exige conexão segura · `app/celular.py`,
  `app/monitoramento.py` · em uso.

**28. Nove telas, nenhuma biblioteca de interface** · Mosaico
- Elemento: quatro capturas: Painel, Inspeções, Análise, Pendências (`docs/interface/capturas/v09/`,
  arquivos `painel-1536x816.png`, `inspecoes-1024x768.png`, `analise-1536x816.png`, `pendencias-820x1180.png`).
- Texto: 51 módulos · 9.061 linhas de JavaScript · uma fonte única de cores e medidas.
- Rodapé: nenhuma · WCAG 2.2 AA; FLIR como referência de sobriedade · `app/interface/` · em uso.

**29. Um executável de 100 KB** · Número
- Elemento: "100 KB" em tamanho grande, ao lado de "390 KB" riscado com a legenda "barrado pelo Windows".
  Embaixo, a janela aberta (`docs/v09/capturas/f5/local-painel.jpg`).
- Texto: janela própria, sem a barra do Windows · versão em Tauri pronta, esperando assinatura.
- Rodapé: WebView2, Tauri v2 · restrição do Controle Inteligente de Aplicativos · `lancador/`, `desktop/` · em uso.

### Bloco 7. Treino e qualidade

**30. Do rótulo ao modelo instalado** · Fluxo
- Elemento: cinco etapas com ícone: rotular no CVAT → separar treino e teste por sessão de captura →
  treinar → exportar para ONNX e conferir → instalar a pasta no Pyron. Na segunda etapa, um destaque:
  "fotos quase iguais não ficam dos dois lados".
- Texto: a métrica do projeto é o erro da temperatura máxima por peça.
- Rodapé: PyTorch, RF-DETR, torchvision · AP50 no padrão VOC · `ml/`, `app/treinos.py` · em uso.
- Fala: o conjunto ScienceDB 10185 é CC BY-NC-SA, só para estudo.

**31. 487 testes, e alguns guardam regra de projeto** · Número
- Elemento: "487" em tamanho grande. Ao lado, quatro linhas com ícone de cadeado: rota sem grupo de acesso
  falha · cor fora do sistema de design falha · módulo fora do cache do aplicativo falha · página do
  servidor nunca roda comando.
- Texto: 469 rodam em cerca de 85 s.
- Rodapé: pytest · dois autores no mesmo ramo principal · `testes/` · em uso.

### Bloco 8. Otimização

**32. O que já foi otimizado** · Gráfico
- Elemento: barras pareadas, antes em cinza e depois na cor de destaque, cada par com o fator escrito:
  leitura da escala (OCR) 1,4 → 0,9 s · cor para posição na barra 350 → 40 ms · modelo na placa
  483 → 71 ms · laudo 111 → 32 ms · profundidade 20 → 2 s. Como as unidades diferem, cada par tem a sua
  própria escala (cinco gráficos pequenos lado a lado).
- Texto: todos medidos; a fonte de cada um está no fim do roteiro.

**33. O que ainda dá para otimizar** · Diagrama
- Elemento: matriz de esforço (horizontal) por ganho (vertical), com seis pontos rotulados.
  Baixo esforço e ganho alto: primeira análise (9,4 → 2,5 s e 480 MB a menos); lista de inspeções
  (884 → 58 ms com 6.000). Baixo esforço e ganho médio: abrir inspeção (107 → 7,5 KB mais a matriz à parte).
  Esforço médio: dividir o servidor (127 rotas num arquivo) e tirar a trava global. Esforço alto e ganho
  alto: mais dados para o modelo; validação com especialista.
- Texto: o quadrante de cima à esquerda é o que vem primeiro.
- Fala: detalhes em `docs/09_analise_arquitetura.md`.

### Bloco 9. Curiosidades e fecho

**34. O código em números** · Gráfico
- Elemento principal: uma barra empilhada das linguagens, de ponta a ponta do slide. Python 59,8 % ·
  JavaScript 23,7 % · CSS 7,2 % · HTML 6,2 % · C# 1,3 % · Rust 0,8 % · outras 1,0 %.
- Elemento secundário: três barras de commits por mês: setembro 4 · outubro 144 · novembro 16.
- Texto, em quatro números soltos: 72,7 mil linhas · 164 commits em 25 dias de trabalho · 763 arquivos ·
  Hugo 100, Gabriel 42, assistente 22.
- Fala: há mais linha de teste do que de servidor; 124 commits têm coautoria de assistente de IA.

**35. Próximos passos** · Fluxo
- Elemento: linha do tempo com três trechos. Curto: correções de baixo custo e lista paginada. Médio:
  servidor dividido, fila de trabalhos, integração contínua, validação externa do modelo. Longo: classes
  novas, instalador assinado, API para outros sistemas.
- Texto: Perguntas.

---

## Material a produzir

Tudo o que não existe ainda, para quem for montar:

| Slide | O que falta | Como |
|---|---|---|
| 3, 4, 8, 30, 35 | diagramas | desenhar com as cores do Pyron |
| 9 | fórmula anotada | texto e setas, sem imagem |
| 10 | par de imagens: colorida com barra e matriz recuperada | rodar `nucleo/entrada.py` numa imagem do `pyron-demo` e salvar as duas |
| 11 | quadros por segundo | medir no `dados/video_demo.mp4` |
| 13 | quatro etapas da regra | salvar os passos intermediários de `pontos_quentes.py` |
| 15 | caixas antes e depois de organizar | rodar o modelo com e sem `organizar_para_raios` |
| 23 | régua com a medida na fronteira | desenhar; valores de `CRITERIOS_PADRAO` |
| 6, 14, 16, 21, 24, 32, 34 | gráficos | os valores estão no próprio slide |
| 33 | matriz de esforço por ganho | desenhar |
| 27 | foto real do celular apontado para a câmera | tirar, se der |

Os 25 gráficos de `testes/relatorios_visuais/mvp_25_plots/` (Gabriel) servem de alternativa em vários slides.
Antes de usar qualquer um, conferir se os números dele batem com os deste roteiro.

## Pontos para decidir

1. Qual dos dois tempos vale no dia (30 ou 45 min), para ensaiar a versão certa.
2. Os slides 22 e 23 (linha experimental) ficam separados ou viram um só.
3. Quem apresenta cada bloco. Sugestão: slides 22, 23 e 26 com o Gabriel.
4. Demonstração ao vivo depois do slide 3 (3 min no `pyron-demo`) ou só capturas.
5. Direção visual: reaproveitar a do `roteiro.md` de 07/11 (fundo claro, palco grafite na capa, a chama da
   marca só nos números) ou outra.
6. Usar os gráficos prontos do Gabriel ou refazer todos num estilo só.

## Referências a conferir antes de ir para o slide

Estão no repositório, com endereço ou citação:

| Referência | Onde está citada |
|---|---|
| Thermimage (Tattersall, 2017) e exiftool | `nucleo/flir.py` |
| NOCTIS (Gandyra et al., 2025), D-NOCTIS (BMVC 2025), AnomalyDINO (2025) | `nucleo/classificacao/dinov2_engine.py`, `nucleo/detectores/sam2_dinov2.py` |
| UniVAD, SAM-LAD, DefectSAM | `nucleo/analise.py`, `nucleo/pipeline/pyron_pipeline.py` (só o nome, sem autor e ano) |
| LAYA (Vessio) | `nucleo/classificacao/laya_aggregator.py` (sem título do artigo) |
| Single View Metrology (Criminisi et al.) | `nucleo/metrologia/criminisi_metrology.py` |
| MoGe (arXiv 2410.19115), MoGe-2 (arXiv 2507.02546), Depth Pro, UniDepth V2 | `docs/05_pesquisa_medicao_dimensional.md` |
| ABNT NBR 15572, NBR 15866, NETA MTS, Infraspection Institute, IEC 60099-5 | `docs/04_referencias_de_temperatura.md` |
| Conducting Thermographic Inspections in Electrical Substations: A Survey (MDPI, doi 10.3390/app122010381) | `docs/04_referencias_de_temperatura.md` |
| ScienceDB 10185 (doi 10.57760/sciencedb.10185) | `docs/02_estudo_dataset_subestacao.md` |

Não estão citadas no repositório; são as referências de origem dos métodos e foram postas de memória.
Conferir título, autores e ano antes de usar:

- Otsu (1979), limiar por histograma.
- DETR (Carion et al., 2020); RF-DETR (Roboflow, 2025); DINOv2 (Oquab et al., 2023).
- SAM 2 (Ravi et al., 2024); Grounding DINO (Liu et al., 2023); Depth Anything 3 (ByteDance, 2025).
- PP-OCR, base do RapidOCR.
- Hartley e Zisserman (homografia); Lucas e Kanade (fluxo óptico); Zhang (2000, calibração de câmera).
- scrypt (Percival, RFC 7914).
- Predição conformal e calibração por temperatura (base do slide 23).

Para os itens do Gabriel (UniVAD, SAM-LAD, DefectSAM, LAYA), pedir a ele a referência completa.

## Fontes dos números

| Número | Fonte |
|---|---|
| Linhas por linguagem e por pasta, arquivos, commits, autores | `git ls-files` e `git log` em 12/11/2026, sem `.agents/`, sem bibliotecas de terceiros copiadas e sem `PowerBI_Dashboard/` |
| 127 rotas, 487 testes, primeira análise, 107 KB e 7,5 KB, 13,5 ms | medidos em 11/11/2026 (`docs/09_analise_arquitetura.md`, seção 4) |
| 9 ms, 1 ms, 1,5 s, 1,9 ms, 483, 329 e 71 ms, 884 e 58 ms | medidos em 07/11/2026 (`docs/apresentacao/curadoria.md`) |
| mAP50, AP50 por parte, erro de Tmáx | `modelos/para-raios-rfdetr-local-20260930-1627/relatorio.json` e `cartao.json` |
| TensorRT 27 ms | `docs/v09/4-tensorrt.md` |
| Typst 111 → 32 ms | `docs/v09/3-laudo.md` |
| Medição 19,8 %, 29,6 %, 5,1 %, 8,1 %, 2 s e 20 s | `docs/medicao/relatorio_postit.md` |
| OCR 1,4 → 0,9 s; 350 → 40 ms | comentários em `nucleo/entrada.py` e `nucleo/paleta.py` |
| Faixas de severidade | `CRITERIOS_PADRAO` em `nucleo/analise.py` |

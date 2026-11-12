# Roteiro: revisão da arquitetura do Pyron (35 slides)

Proposta de 12/11/2026, a pedido do coordenador. É só o roteiro: o que cada slide diz. Nada foi montado.

Diferença para o `roteiro.md` de 07/11 (palestra de 50 min, "Pyron por dentro"): aquele conta uma história;
este é uma revisão por parte do sistema. Cada parte ocupa um slide no mesmo formato, para o coordenador
conseguir comparar uma com a outra. Os números daquele roteiro foram reaproveitados e atualizados onde
mudaram (commits, linhas, rotas, testes).

## Formato fixo dos slides de parte (slides 8 a 31)

Cada slide de parte tem os mesmos cinco campos, sempre na mesma posição:

- **O que faz:** uma ou duas frases.
- **Como:** a arquitetura ou o método.
- **Bibliotecas:** o que é de terceiros.
- **Inspirado em:** artigo, norma ou projeto de origem.
- **Número:** um dado medido, com a data.

No rodapé de cada um: a pasta ou o arquivo no repositório. No canto, uma etiqueta de estado: **em uso**,
**opcional** (precisa de instalação) ou **experimental** (no código, fora do caminho principal).

## Blocos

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

## Tempo: de 30 a 45 minutos

O tempo combinado é de 30 a 45 min (resposta do Hugo em 12/11). O arquivo de slides é um só, com os 35; muda
quantos são apresentados.

- **45 min:** os 35 slides, 40 min de fala (cerca de 70 s por slide) e 5 de perguntas.
- **30 min:** 25 slides apresentados, 26 min de fala (cerca de 60 s por slide) e 4 de perguntas. Os outros 10
  vão para o fim, como apêndice, e só aparecem se alguém perguntar: 5 (formas de rodar), 6 (mapa do
  repositório), 11 (vídeo), 15 (peças e calor), 19 (laudo), 21 (referência e vídeo), 25 (acesso),
  27 (captura), 29 (janela) e 31 (testes).
- **Entre os dois:** voltar do apêndice nesta ordem, um minuto cada: 5, 19, 31, 27, 15, 25, 6, 21, 29, 11.

O que cada slide cortado deixa de dizer cabe numa frase do slide vizinho: o 5 no 4, o 15 no 14, o 19 no 18,
o 21 no 20, o 25 no 24, o 27 no 24, o 31 no 30.

Para caber em 60 a 70 s, cada slide de parte mostra os cinco campos em uma linha cada. O campo "Como" deste
roteiro é o texto de fala; no slide entra só a primeira frase dele.

---

## Slide a slide

### Bloco 0. Introdução

**1. Capa**
- Pyron: manutenção preditiva por termografia.
- Revisão da arquitetura. Versão 0.9.0. Novembro de 2026.
- Hugo Vieira e Gabriel Sena.

**2. O que é e que problema resolve**
- Hoje: câmera térmica, análise a olho, planilha, laudo montado à mão.
- No Pyron: a imagem entra e sai com as peças identificadas, a temperatura de cada uma, a severidade pela
  NBR 15866, a pendência com prazo e o laudo em PDF.
- Roda no computador do inspetor, sem internet. Também roda como servidor para a equipe, com tablet.
- Fala: é um software de engenharia, não um modelo de IA com tela. A IA é uma das partes.

**3. O caminho de uma inspeção**
- Capturar (arquivo FLIR, pasta monitorada, celular, vídeo) → Ler a temperatura → Achar as peças →
  Classificar a severidade → Acompanhar o equipamento no tempo → Pendência → Laudo e alerta.
- Ao lado do caminho: Medição em foto comum, Modelos (treino e avaliação), Configurações.
- Fala: os próximos slides seguem esta ordem. Cada parte aparece no mesmo formato: o que faz, como,
  bibliotecas, inspiração e um número medido.

### Bloco 1. Visão geral

**4. Camadas**
- Janela (Pyron.exe, desktop Tauri ou navegador) → Interface (`app/interface`, JavaScript sem build) →
  API (FastAPI, `app/servidor.py`) → Serviços (`app/`) → Núcleo de cálculo (`nucleo/`) → Dados (SQLite e
  arquivos).
- Treino (`ml/`) fica fora do dia a dia: entrega uma pasta com `modelo.onnx` e `cartao.json`.
- Regra que vale no código: o núcleo não conhece o servidor; a interface só fala com a API.
- Diagrama: o da seção 2.1 de `docs/09_analise_arquitetura.md`.

**5. Três formas de rodar**
- Local: `Pyron.exe`, endereço 127.0.0.1, sem login, sem internet. É o padrão.
- Servidor: login e perfis (técnico, engenheiro, quem assina, administrador), tablet como aplicativo (PWA),
  HTTPS pelo Tailscale, placa NVIDIA com TensorRT.
- Apresentação: versão enxuta (`apresentacao/`) e o site com teste no navegador (`site/`).
- Fala: o mesmo código serve aos três; muda a forma de subir.

**6. Mapa do repositório**
- Tabela com pasta, papel e linhas de Python:
  `nucleo/` cálculo (13.089) · `app/` servidor e serviços (9.785) · `testes/` (10.050) · `ml/` treino (3.076)
  · `scripts/` gráficos e benchmarks (3.406) · `apresentacao/` (1.194).
- Fora do Python: `app/interface/` (9.061 linhas de JavaScript em 51 arquivos), `desktop/` (Rust),
  `lancador/` (C#), `site/`, `marca/`, `docs/`.
- Fala: o arquivo mais alterado do projeto é `app/servidor.py`, em 48 commits.

**7. Bibliotecas por papel** (todas juntas, uma tabela)
- Web: FastAPI 0.141, Starlette, Uvicorn.
- Conta e imagem: NumPy 2.4, SciPy 1.17, Pillow 12.3, OpenCV.
- IA em uso: ONNX Runtime 1.24 (DirectML; TensorRT e CUDA no servidor), RapidOCR 1.4.
- Treino: PyTorch 2.14, RF-DETR, supervision.
- Medição: Depth Anything 3, MoGe-2, SAM 2.1 pelo `transformers` 5.17.
- Laudo: Typst e reportlab. Dados: `sqlite3`, boto3 (S3), psycopg (PostgreSQL).
- Segurança: só a biblioteca padrão (scrypt, hmac, secrets).
- Regra de licença: MIT, Apache 2.0, BSD e OFL. Nada GPL, AGPL ou CC BY-NC.
- Fala: cada slide de parte repete só as bibliotecas daquela parte.

### Bloco 2. Do pixel à temperatura

**8. Entrada única** · em uso · `nucleo/entrada.py`
- O que faz: recebe qualquer imagem térmica e devolve sempre o mesmo objeto, com a matriz de temperatura
  em °C e a indicação de como ela foi obtida.
- Como: três caminhos, nesta ordem. (1) JPEG radiométrico: temperatura medida. (2) Imagem com barra de
  escala: temperatura estimada. (3) Sem nenhum dos dois: entra só a imagem, e a severidade fica "Sem medida".
- Bibliotecas: Pillow, NumPy.
- Inspirado em: decisão de projeto (o resto do sistema não sabe de onde veio a temperatura).
- Número: 9 ms para ler um termograma radiométrico (07/11).

**9. Radiométrico: a física da câmera** · em uso · `nucleo/flir.py`
- O que faz: converte o valor bruto do sensor em temperatura, pixel a pixel.
- Como: o JPEG da FLIR traz, em segmentos APP1, o valor bruto de 16 bits (160 × 120 na C5) e as constantes
  da câmera. T = B / ln(R1 / (R2 · (S + O)) + F) − 273,15, com S corrigido pela emissividade, pela
  temperatura refletida, pela atmosfera e pela janela. Emissividade e distância podem ser trocadas depois.
- Bibliotecas: NumPy e a leitura de bytes da biblioteca padrão.
- Inspirado em: lei de Planck na forma usada pela FLIR; mesma formulação do exiftool e do pacote R
  Thermimage (Tattersall, 2017).
- Número: 1 ms a conversão, 9 ms a leitura completa (07/11).

**10. Estimado pela barra de cores** · em uso · `nucleo/paleta.py`, `nucleo/barra.py`
- O que faz: recupera a temperatura de uma imagem comum, a partir da cor de cada pixel e da escala impressa.
- Como: acha a barra (posição fixa na C5, ou em qualquer lugar por programação dinâmica), lê máximo e mínimo
  com OCR, leva cada cor ao espaço CIELAB, acha a cor mais próxima na barra (árvore KD) e converte posição
  em temperatura pela radiância.
- Bibliotecas: OpenCV, SciPy (árvore KD), RapidOCR sobre ONNX Runtime.
- Inspirado em: RapidOCR é a família PP-OCR; a inversão da paleta é desenvolvimento próprio.
- Número: 1,5 s por imagem, quase tudo OCR; erro mediano de 0,5 °C por peça (07/11).
- Limite a dizer: acima do topo da escala a temperatura não volta. O arquivo original da câmera é sempre o
  caminho recomendado.

**11. Vídeo térmico** · em uso · `nucleo/video.py`, `app/videos.py`
- O que faz: analisa um vídeo da tela da câmera quadro a quadro, como se ela estivesse ao vivo.
- Como: o mesmo caminho da imagem estimada, com dois atalhos: tabela de cor de 64³ montada uma vez por
  paleta, e OCR só quando o rótulo da escala muda. Dois modos: no relógio (mostra quantos quadros por
  segundo o computador aguenta) ou um quadro a cada N segundos.
- Bibliotecas: OpenCV, NumPy.
- Inspirado em: desenvolvimento próprio.
- Número: a medir para o slide (quadros por segundo no vídeo `dados/video_demo.mp4`).

### Bloco 3. Detecção

**12. Contrato do modelo** · em uso · `nucleo/detectores/__init__.py`, `modelos/<id>/`
- O que faz: permite trocar de modelo sem mudar o programa.
- Como: todo detector recebe a matriz de temperatura (ou a imagem colorida) e devolve caixas com classe e
  confiança. Modelo treinado é uma pasta com `modelo.onnx` e `cartao.json`, que diz o que a rede olha, como
  ler a saída e qual o limiar.
- Bibliotecas: ONNX Runtime.
- Inspirado em: a ideia de cartão de modelo (model cards); formato ONNX.
- Número: 2 modelos treinados instalados (original, 122,8 MB; INT8, 43,5 MB) e 2 detectores por regra.
- Fala: o Pyron não precisa do PyTorch para usar um modelo. Isso separa treino de uso.

**13. Pontos quentes por regra** · em uso · `nucleo/detectores/pontos_quentes.py`
- O que faz: acha trechos mais quentes que o equipamento em volta, sem modelo treinado.
- Como: limiar de Otsu separa equipamento e céu; média local só do equipamento; marca o que passa 4 °C da
  vizinhança; junta os vizinhos em regiões e fica com as mais intensas.
- Bibliotecas: NumPy, SciPy (`ndimage`).
- Inspirado em: Otsu (1979), limiar por histograma; contraste local é prática de termografia.
- Número: 1,9 ms por imagem (07/11).

**14. Modelo de para-raios: RF-DETR** · em uso · `modelos/para-raios-rfdetr-local-20260930-1627`
- O que faz: identifica o para-raio e três partes dele (aletas, terminal superior, terminal inferior).
- Como: RF-DETR Medium, detector da família DETR com base DINOv2, entrada 640 × 640 na imagem colorida.
  Rotulado no CVAT; 111 fotos de treino, 25 de validação, 27 de teste; 18 min de treino na RTX 3050.
- Bibliotecas: PyTorch e RF-DETR no treino; ONNX Runtime no uso.
- Inspirado em: RF-DETR (Roboflow, 2025); DETR (Carion et al., 2020); DINOv2 (Oquab et al., 2023).
- Número: mAP50 0,891; precisão 0,888; revocação 0,898. Por parte: para-raio 0,99, aletas 1,0, terminal
  superior 0,84, terminal inferior 0,73. Erro da temperatura máxima: 0,0 °C na mediana.
- Limite a dizer: uma subestação, uma câmera, uma classe de equipamento.

**15. Peças e calor juntos** · em uso · `Combinado` em `nucleo/detectores/__init__.py`
- O que faz: junta o modelo de peças com os pontos quentes e diz em qual peça está o calor.
- Como: para-raio repetido sai; cada parte fica cortada dentro do seu para-raio e as aletas ficam entre os
  terminais; ponto quente dentro de uma peça sai, porque a peça já mede o seu ponto mais quente; o ponto
  mais quente da cena vem da matriz inteira.
- Bibliotecas: NumPy.
- Inspirado em: regra de projeto, vinda do uso (as caixas do modelo se sobrepunham e mediam o mesmo pixel).
- Número: na imagem de teste, 3 regiões; medição e severidade em 2 a 7 ms (11/11).

**16. Motores de inferência** · em uso · `nucleo/detectores/provedores.py`, `placa.py`
- O que faz: escolhe onde o modelo roda: placa de vídeo quando há, processador quando não.
- Como: ordem automática TensorRT > CUDA > DirectML > CPU. A CPU é a referência; a placa carrega em outro
  fio e é conferida depois da primeira conta. O motor do TensorRT é montado em outro processo e guardado em
  cache. Versão INT8 para máquina sem placa.
- Bibliotecas: ONNX Runtime (DirectML), TensorRT 10 no servidor.
- Inspirado em: quantização dinâmica do ONNX Runtime; documentação do TensorRT.
- Número: CPU 483 ms → INT8 329 ms → DirectML 71 ms (07/11); TensorRT 27 ms na GTX 1650.
- Fala: o Controle Inteligente de Aplicativos do Windows barra DLL sem assinatura. Por isso a placa entra
  pelo DirectML, assinado pela Microsoft, e não pelo PyTorch com CUDA.

### Bloco 4. Severidade e acompanhamento

**17. Severidade pela norma** · em uso · `nucleo/analise.py`, `nucleo/referencias.py`
- O que faz: transforma temperatura em nível de severidade e em ação.
- Como: três avaliações, vale a pior. Relativa: ΔT contra a mesma peça das outras fases, corrigido pela
  carga, (100/carga)². Absoluta: temperatura projetada para plena carga em % da máxima admissível (cortes
  em 60, 70, 80 e 100 %). Ambiente (opcional): ΔT sobre o ar. Para-raio e isolador têm faixa própria
  (2, 5 e 10 °C) e só se comparam com a peça igual.
- Bibliotecas: NumPy.
- Inspirado em: ABNT NBR 15866 e NBR 15572; NETA MTS; Infraspection Institute; IEC 60099-5 para para-raios.
- Número: 2 ms por imagem (11/11). Cinco níveis: normal, atenção, programar, urgente, imediato.
- Limite a dizer: os limites seguem o que o código declara como prática da norma; falta conferir contra a
  edição vigente e medir a concordância com um especialista.

**18. Equipamentos, tendência e pendências** · em uso · `app/equipamentos.py`, `app/pendencias.py`
- O que faz: agrupa as inspeções por equipamento, mostra a evolução e cria a pendência com prazo.
- Como: série da temperatura máxima pela data da captura; tendência em °C por mês por mínimos quadrados
  (só com 3 inspeções ou mais, em pelo menos um mês); projeção de quando chegaria a 100 % da MTA; prazo de
  reinspeção por nível (365, 90, 30, 7 e 1 dia); histórico da pendência com autor.
- Bibliotecas: biblioteca padrão.
- Inspirado em: a elevação projetada para plena carga da NBR 15866, para comparar inspeções com cargas
  diferentes.
- Número: a projeção aparece como estimativa, nunca como previsão.

**19. Laudo em PDF** · em uso · `app/laudo_typst.py`, `app/laudo.py`
- O que faz: gera o laudo da inspeção, assinado por quem tem registro profissional.
- Como: dois motores com a mesma entrada. Typst (padrão): modelo em `app/laudo/modelo.typ`, texto do
  usuário só entra por um arquivo de dados, nunca como código. reportlab: reserva quando o Typst não está
  instalado. No modo servidor, cada laudo emitido fica registrado com autor.
- Bibliotecas: Typst (Apache 2.0), reportlab (BSD), fontes Noto Sans (OFL).
- Inspirado em: decisão de projeto (separar conteúdo de forma).
- Número: 111 → 32 ms por inspeção com o Typst; 1.944 → 1.024 ms em 50 inspeções.

### Bloco 5. Medição e modelos fundacionais

**20. Medição em foto comum** · opcional · `nucleo/medicao/`
- O que faz: mede um objeto qualquer numa foto de celular.
- Como: o usuário marca as duas pontas; o modelo de profundidade dá um ponto 3D por pixel; a medida é a
  distância 3D entre as pontas (mediana de 5 × 5 pixels em cada uma). A focal vem do EXIF. O contorno do
  objeto sai do SAM 2.1.
- Bibliotecas: PyTorch, `transformers`, Depth Anything 3 Metric (padrão), MoGe-2 (reserva), OpenCV.
- Inspirado em: Depth Anything 3 (ByteDance, 2025); MoGe e MoGe-2 (Microsoft, arXiv 2410.19115 e
  2507.02546); SAM 2 (Ravi et al., 2024).
- Número: 31 fotos e 55 medidas num Galaxy S23. Sem referência: erro mediano de 19,8 % (DA3) e 29,6 %
  (MoGe-2). 2 s e 20 s por foto na CPU.

**21. Referência, plano e vídeo** · opcional · `referencia_auto.py`, `plano_ref.py`, `video_keyframes.py`
- O que faz: corrige a escala da medida e reduz o erro com vários quadros.
- Como: um post-it rosa de 8 cm, achado sozinho pela cor, corrige a escala da cena. Sem modelo instalado:
  retângulo de tamanho conhecido e homografia, com a margem calculada por Monte Carlo. Em vídeo: escolhe os
  quadros mais nítidos (variância do Laplaciano), segue a marcação por fluxo óptico e fica com a mediana.
- Bibliotecas: OpenCV, NumPy.
- Inspirado em: homografia planar (Hartley e Zisserman); fluxo óptico de Lucas-Kanade; calibração de câmera
  pelo método de Zhang.
- Número: com o post-it, erro mediano de 5,1 % (DA3) e 8,1 % (MoGe-2).
- Limite a dizer: não dá para pôr post-it em equipamento energizado.

**22. Segmentação e classificação por modelos fundacionais** · experimental · `segmentacao/`, `classificacao/`, `metrologia/`, `pipeline/`
- O que faz: mede a temperatura só dentro do contorno da peça e classifica peças sem treino específico.
- Como: Grounding DINO ou SAM 2 propõem regiões; SAM 2 recorta a peça; DINOv2 compara com protótipos por
  classe; a metrologia de vista única estima altura e diâmetro; a temperatura é medida só nos pixels da
  máscara.
- Bibliotecas: PyTorch, pacote `sam2`, `transformers`, OpenCV.
- Inspirado em: SAM 2 (Ravi et al., 2024); DINOv2 (Oquab et al., 2023); Grounding DINO (Liu et al., 2023);
  Single View Metrology (Criminisi, Reid e Zisserman, 2000); NOCTIS (Gandyra et al., 2025); AnomalyDINO
  (2025); UniVAD, SAM-LAD e DefectSAM, como citados no código.
- Número: 1 a 8 s por imagem na CPU para o SAM 2; o detector completo leva até minutos por imagem.
- Estado a dizer: fica sob demanda (botão Medir da Análise). Depende do pacote `sam2`, que não está em
  todas as máquinas. Ainda sem medida de acerto em inspeções reais.

**23. Decisão calibrada (LAYA)** · experimental · `nucleo/classificacao/laya_aggregator.py`
- O que faz: acrescenta à severidade uma probabilidade por nível e um sinal de "revisar" quando a medida
  está perto da fronteira entre duas faixas da norma, ou quando há suspeita de reflexo do sol.
- Como: distribuição sobre os cinco níveis a partir do ΔT e do % da MTA; conjunto preditivo conformal;
  rota "automática" ou "revisão". A severidade exibida continua sendo a determinística da norma.
- Bibliotecas: PyTorch (para a agregação por camadas), NumPy.
- Inspirado em: LAYA, agregação por atenção entre camadas (Vessio, citado no código); predição conformal;
  calibração por temperatura.
- Número: benchmark em dados sintéticos (`scripts/benchmark_laya_pyron.py`).
- Estado a dizer: calculado e gravado em cada inspeção; ainda não aparece em tela; falta validar em
  inspeções reais antes de mostrar ao usuário.

### Bloco 6. Servidor, dados e interface

**24. Servidor FastAPI** · em uso · `app/servidor.py`
- O que faz: liga a interface ao núcleo e guarda o resultado.
- Como: 127 rotas em `/api`, mais 9 no servidor do celular. Maiores famílias: medição 28, análises 23,
  cadastro 11, vídeos 9, treinos 8. A análise roda fora do laço de eventos; ao subir, retoma a pasta
  monitorada e pré-aquece o modelo; a interface é servida como arquivos estáticos.
- Bibliotecas: FastAPI, Starlette, Uvicorn.
- Inspirado em: padrão ASGI; a documentação OpenAPI sai sozinha.
- Número: abrir uma inspeção leva 13,5 ms; a lista, 17,7 ms com 10 itens (11/11).

**25. Acesso e modo servidor** · em uso · `app/acesso.py`
- O que faz: no servidor, controla quem entra e o que cada perfil pode fazer.
- Como: uma dependência global confere sessão e perfil em toda rota. Cada rota pertence a um de sete
  grupos (público, leitura, envio, revisão, laudo, administração, só local). Rota nova sem grupo responde
  403 e derruba um teste. Edição simultânea da mesma inspeção devolve conflito (409).
- Bibliotecas: biblioteca padrão (scrypt, hmac, secrets).
- Inspirado em: scrypt (Percival, RFC 7914); cookie de sessão HttpOnly e SameSite.
- Número: até 20 pessoas no time; no modo local a conferência não faz nada.

**26. Dados** · em uso · `app/armazenamento.py`, `app/objetos.py`, `app/exportar_postgres.py`
- O que faz: guarda inspeções, arquivos e histórico, e exporta para BI.
- Como: SQLite em modo WAL. O JSON completo da inspeção é a verdade; colunas e tabelas derivadas (regiões,
  pendências, parâmetros de medição) servem à consulta. Esquema versionado, migração numa transação.
  Arquivos pesados num armazém por chave, com SHA-256: pasta local ou bucket S3. Exportação para
  PostgreSQL em esquema estrela, para Power BI e Grafana.
- Bibliotecas: `sqlite3`; boto3 e psycopg, opcionais.
- Inspirado em: modelagem dimensional (esquema estrela) para o BI.
- Número: esquema na versão 3; backup agendado por `python -m app.backup`.

**27. Captura: celular, pasta monitorada e alertas** · em uso · `app/celular.py`, `app/monitoramento.py`
- O que faz: traz imagens sem o usuário importar uma a uma, e avisa quando um nível é atingido.
- Como: celular: um segundo servidor só com as rotas do celular, em HTTPS com certificado gerado na hora
  e código novo a cada vez, mostrado num QR; quadros por WebSocket, sempre o mais novo. Pasta monitorada:
  cada arquivo novo é analisado. Alerta: mensagem pronta para o WhatsApp de quem recebe aquele nível.
- Bibliotecas: FastAPI (WebSocket), OpenCV (QR), OpenSSL.
- Inspirado em: decisão de projeto (o navegador só libera a câmera em conexão segura).
- Número: 5 a 15 quadros por segundo no celular, conforme o computador.

**28. Interface** · em uso · `app/interface/`
- O que faz: as telas de trabalho: Painel, Inspeções, Análise, Equipamentos, Pendências, Captura, Medição,
  Modelos, Configurações.
- Como: módulos ES sem etapa de build; uma tela por arquivo; `tokens.css` como fonte única de cor, espaço e
  tipo; textos num arquivo só; salvamento automático com Desfazer. No servidor, vira aplicativo de tablet
  (PWA) com gestos de toque.
- Bibliotecas: nenhuma. JavaScript, CSS e HTML puros.
- Inspirado em: WCAG 2.2 AA (conferido com axe); a FLIR como referência de sobriedade.
- Número: 51 módulos, 9.061 linhas de JavaScript e 1.888 de CSS.
- Imagem: captura real da tela de Análise.

**29. Janela do aplicativo** · em uso (C#) e pronto, sem assinatura (Tauri) · `lancador/`, `desktop/`
- O que faz: abre o Pyron como programa do Windows, sem navegador à vista.
- Como: `Pyron.exe` em C# com WebView2, sem a barra de título do Windows; o topo da interface vira a barra.
  Desktop em Tauri v2 (Rust): o Python local roda num Job Object e morre junto com o aplicativo; a página
  do servidor nunca ganha acesso a arquivos ou comandos.
- Bibliotecas: WebView2 (Microsoft), Tauri v2.
- Inspirado em: restrição do ambiente: o Controle Inteligente de Aplicativos barrou uma versão de 390 KB;
  o executável fica em cerca de 100 KB.
- Número: 915 linhas de C#, 582 de Rust.

### Bloco 7. Treino e qualidade

**30. Treino e avaliação** · em uso · `ml/`, `app/treinos.py`, `app/avaliacoes.py`
- O que faz: treina um modelo com rótulos do CVAT e o instala no Pyron.
- Como: separação entre treino e teste por sessão de captura, para fotos quase iguais não caírem dos dois
  lados; exportação para ONNX conferida contra o PyTorch; o treino roda como processo separado, um por vez.
  Pacote para treinar fora (Colab ou outro computador com placa).
- Bibliotecas: PyTorch, RF-DETR, torchvision.
- Inspirado em: AP50 no padrão do VOC; a métrica própria do projeto é o erro da temperatura máxima por
  peça, que é o que importa para o laudo.
- Número: 18 min de treino; INT8 com o mesmo mAP50 (0,859 e 0,859, medido do mesmo jeito).
- Limite a dizer: o conjunto de dados ScienceDB 10185 é CC BY-NC-SA, só para estudo.

**31. Testes como regra** · em uso · `testes/`
- O que faz: impede que uma mudança quebre o que já funcionava e que regras de projeto sejam esquecidas.
- Como: além do comportamento, os testes guardam regras: rota sem grupo de acesso falha; CSS fora dos
  tokens falha; módulo JavaScript fora do cache do aplicativo falha; a página do servidor nunca ganha
  acesso a comandos.
- Bibliotecas: pytest.
- Inspirado em: prática de equipe com dois autores no mesmo ramo principal.
- Número: 487 testes em 53 arquivos; 469 rodam em cerca de 85 s no dia a dia.

### Bloco 8. Otimização

**32. O que já foi otimizado** (tabela antes → depois)
- OCR da escala: 1,4 s → 0,9 s.
- Cor para posição na barra: 350 → 40 ms.
- Modelo na CPU com INT8: 483 → 329 ms; arquivo de 122,8 → 43,5 MB; mesmo mAP50.
- Modelo na placa (DirectML): 483 → 71 ms.
- Servidor NVIDIA (TensorRT): 27 ms na GTX 1650.
- Laudo em Typst: 111 → 32 ms.
- Profundidade com Depth Anything 3: 20 → 2 s por foto, com erro menor.
- Fala: todos medidos, com a fonte no fim do roteiro. Os tempos de dias diferentes não se comparam entre si.

**33. O que ainda dá para otimizar** (por prioridade)
- Primeira análise: 9,4 s hoje, 2,5 s sem o carregamento do PyTorch que a análise não usa; e 480 MB a menos.
- Lista de inspeções: lê tudo a cada pedido; 884 ms com 6.000 inspeções, 58 ms lendo só as colunas.
- Abrir inspeção: 107 KB de resposta, dos quais 7,5 KB são a inspeção; o resto é a matriz em texto.
- Servidor: 127 rotas num arquivo de 3.483 linhas e uma trava global; no modo servidor, uma análise por vez.
- Modelo: o que limita é o dado (163 fotos, uma subestação, uma classe), não a rede.
- Validação: falta medir a concordância com um especialista e o erro contra o software da FLIR.
- Fala: detalhes e ordem de trabalho em `docs/09_analise_arquitetura.md`.

### Bloco 9. Curiosidades e fecho

**34. O código em números**
- Linguagens, por linhas (72,7 mil de código): Python 59,8 % · JavaScript 23,7 % · CSS 7,2 % · HTML 6,2 % ·
  C# 1,3 % · Rust 0,8 % · outras 1,0 % (Typst, Mojo, SQL).
- Gráfico de barras horizontais com as sete fatias.
- 164 commits em 25 dias de trabalho, de 28/09 a 12/11/2026; 144 deles em outubro.
- Por autor: Hugo 100, Gabriel 42, assistente 22. 124 commits têm coautoria de assistente de IA.
- 763 arquivos versionados; 45 documentos em Markdown, com 8,2 mil linhas.
- 127 rotas, 487 testes, 51 módulos de interface, 2 modelos treinados.
- Fala: há mais linha de teste (10 mil) do que de servidor (9,8 mil).

**35. Próximos passos e perguntas**
- Curto prazo: as correções de baixo custo e a lista paginada.
- Médio prazo: dividir o servidor, fila de trabalhos, integração contínua.
- Modelo: conjunto de validação externo; correções do usuário como rótulos; classes novas (bucha, conexão,
  seccionadora, TC e TP).
- Plataforma: instalador assinado, servidor em contêiner, API para outros sistemas.
- Perguntas.

---

## Pontos para decidir

1. Tempo de fala: decidido, de 30 a 45 min (ver a seção "Tempo"). Falta saber qual dos dois vale no dia,
   para ensaiar a versão certa.
2. Os slides 22 e 23 (linha experimental) ficam separados ou viram um só? Separados, o coordenador vê o
   estado de cada um; juntos, sobra espaço para uma demonstração.
3. Quem apresenta cada bloco. Sugestão: blocos 5 (slides 22 e 23) e 6 (slide 26, BI) com o Gabriel.
4. Demonstração ao vivo depois do slide 3 (3 min no `pyron-demo`) ou só capturas.
5. Direção visual: reaproveitar a do `roteiro.md` de 07/11 (fundo claro, palco grafite nas aberturas, a
   chama da marca só nos números) ou outra.
6. O slide 11 ainda não tem número: medir os quadros por segundo no vídeo de demonstração antes de montar.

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
| Linhas por linguagem, arquivos, commits, autores | `git ls-files` e `git log` em 12/11/2026, sem `.agents/`, sem bibliotecas de terceiros copiadas e sem `PowerBI_Dashboard/` |
| 127 rotas, 487 testes, primeira análise, 133 a 158 ms, 107 KB e 7,5 KB, 13,5 e 17,7 ms | medidos em 11/11/2026 (`docs/09_analise_arquitetura.md`, seção 4) |
| 9 ms, 1 ms, 1,5 s, 1,9 ms, 483, 329 e 71 ms, 884 e 58 ms | medidos em 07/11/2026 (`docs/apresentacao/curadoria.md`) |
| mAP50, precisão, revocação, por parte, erro de Tmáx | `modelos/para-raios-rfdetr-local-20260930-1627/relatorio.json` e `cartao.json` |
| INT8 0,859 e 0,859 | relatório do modelo `-int8` |
| TensorRT 27 ms | `docs/v09/4-tensorrt.md` |
| Typst 111 → 32 ms | `docs/v09/3-laudo.md` |
| Medição 19,8 %, 5,1 %, 2 s e 20 s | `docs/medicao/relatorio_postit.md` |
| OCR 1,4 → 0,9 s; 350 → 40 ms | comentários em `nucleo/entrada.py` e `nucleo/paleta.py` |

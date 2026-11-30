# Teste integrado do OCR latino no Mac Studio — 29/11/2026

**Resultado operacional: 8/8 extrações concluídas.** O OCR novo corrigiu os rótulos de julho/agosto que motivaram a mudança. As cinco construtoras preservaram os dados tabulares e gráficos comparados. Ainda há imperfeições de leitura em julho/agosto; a extração não é 100% fiel em todos os caracteres.

## Execução

- Cliente local: `DoclingPipelineClient.run_extract_file_command`, enviando os bytes de cada PDF a `POST /extract-file` em `http://10.0.0.10:8081`.
- Perfil identificado em todos os logs: `latin_PP-OCRv5_rec_mobile.onnx` com ONNX Runtime.
- OCR, gráficos e estruturação textual habilitados, como no ambiente normal. Processamento sequencial; nenhum Docker/Docling completo executado no notebook.
- PDFs e baselines anteriores copiados em modo somente leitura do MinIO de produção; SHA256 de cada PDF conferido antes do envio.
- Sem escrita no MinIO/RustFS e sem disparar DAGs de resolução, fallback ou ingestão. O Mac Studio criou somente as pastas normais dos jobs de teste.
- Branch esperada: `feat/docling-ocr-v5-latino`, commit `d018699`, instalada pelo usuário antes deste teste. Não houve novo push ou troca de configuração durante o lote.
- Serviço respondeu ao `/healthz` antes e depois das oito extrações.

## Amostra e artefatos

| PDF | Páginas | Tempo | Tabelas | Gráficos | Arquivos | Comparação anterior |
|---|---:|---:|---:|---:|---:|---|
| [abecip-2026-08](../extracoes/ocr-v5-integrado-2026-11-29/novo/abecip-2026-08/extraction/) | 8 | 203.20 s | 8 | 11 | 93 | Mudanças de OCR detalhadas abaixo; gráficos 11/11 idênticos |
| [abecip-2026-07](../extracoes/ocr-v5-integrado-2026-11-29/novo/abecip-2026-07/extraction/) | 8 | 241.52 s | 8 | 11 | 93 | Sem extração anterior armazenada; controle por referência parcial do PDF |
| [abecip-2026-09](../extracoes/ocr-v5-integrado-2026-11-29/novo/abecip-2026-09/extraction/) | 8 | 221.64 s | 7 | 13 | 97 | Tabelas e gráficos idênticos (7/7 e 13/13) |
| [cury-3T26](../extracoes/ocr-v5-integrado-2026-11-29/novo/cury-3T26/extraction/) | 15 | 92.36 s | 7 | 9 | 81 | Tabelas e gráficos idênticos (7/7 e 9/9) |
| [direcional-3T26](../extracoes/ocr-v5-integrado-2026-11-29/novo/direcional-3T26/extraction/) | 6 | 109.08 s | 5 | 3 | 49 | Tabelas e gráficos idênticos (5/5 e 3/3) |
| [pacaembu-3T26](../extracoes/ocr-v5-integrado-2026-11-29/novo/pacaembu-3T26/extraction/) | 8 | 34.66 s | 5 | 10 | 77 | Tabelas e gráficos idênticos (5/5 e 10/10) |
| [plano-plano-3T26](../extracoes/ocr-v5-integrado-2026-11-29/novo/plano-plano-3T26/extraction/) | 13 | 42.01 s | 5 | 7 | 65 | Tabelas e gráficos idênticos (5/5 e 7/7) |
| [tenda-3T26](../extracoes/ocr-v5-integrado-2026-11-29/novo/tenda-3T26/extraction/) | 10 | 83.86 s | 6 | 9 | 77 | 5 tabelas idênticas; 1 com acentos/espaços recuperados; gráficos 9/9 idênticos |

Total: **76 páginas, 51 tabelas, 73 gráficos e 632 arquivos**. Tempo remoto acumulado: 1028.33 s (aproximadamente 17 minutos). Os tempos incluem todas as etapas habilitadas e não constituem um benchmark isolado do OCR.

Todos os JSON/JSONL foram lidos sem erro; todos os caminhos de artefatos referenciados pelo manifesto existem. O número de páginas informado pela extração corresponde ao PDF original em todos os casos.

## Conferência da ABECIP

Foi usada referência independente dos valores publicados no próprio PDF, sem chamar resolução/LLM para gerar a referência.

| PDF | Escopo | Resultado |
|---|---|---|
| Agosto/2026 | 202 números e 6 ausências nas coleções financeiras selecionadas | 208/208 conferências corretas |
| Julho/2026 | 60 números da página 7: séries de janeiro a julho e anos fechados, comuns a julho/agosto e conferidos nas imagens dos PDFs | 60/60 corretos; instituições da página 8 não auditadas valor a valor |
| Setembro/2026 | 194 números e 8 ausências nas coleções financeiras selecionadas | 202/202 conferências corretas |

Assim, foram conferidos **456 números e 14 ausências**, sem divergências nos valores dessa referência. Isso não cobre todos os percentuais, gráficos ou trechos narrativos dos PDFs. Valores e escalas foram comparados como publicados, sem corrigir inconsistências do autor.

### Correções confirmadas

- Em agosto, `Jul` foi recuperado nas duas tabelas da página 7, substituindo os antigos `Im`/`m`. Os três cabeçalhos das tabelas por instituição passaram de `AG0/2026` para `AGO/2026`.
- Em julho, os dois `Jul` e os três cabeçalhos `JUL/2026` estão corretos. Em setembro, rótulos e tabelas permaneceram iguais aos anteriores.
- Os 62 gráficos com baseline disponível (sete PDFs; julho não tinha baseline) mantiveram esquema e linhas idênticos aos anteriores.

### Imperfeições ainda observadas

1. **`Out → ino`**: julho, `table003.json` e `table004.json`, e agosto, `table004.json`, linha de índice 9 (décima linha de dados). No PDF está impresso `Out`. Nessa linha há dados históricos do ano anterior; as colunas do ano corrente ainda estão vazias. Não afeta os números do período corrente conferidos acima. Em agosto, a extração anterior tinha `Out` correto: é uma regressão de leitura desse rótulo. Julho não tinha baseline armazenada para comparação.
2. **Ponto e vírgula indevido em porcentagens da página 6**: julho, `table002.json`, linha 4/coluna 7: `;-10,36%`, onde o PDF imprime `-10,36%` (Ibovespa/2024). Agosto, a mesma tabela, linha 5/coluna 7: `;-24,95%`, onde imprime `-24,95%` (Índice Imobiliário/2024). Índices começam em zero. As imagens originais da página 6 foram conferidas visualmente; o sinal e os dígitos foram preservados, mas existe um caractere extra. Essa tabela de rentabilidade não faz parte da referência financeira de 202 números de agosto.
3. **Traços como células vazias**: as seis ausências auditadas de agosto eram `-` no PDF/extração anterior e chegaram como `""`. Não viraram zero; continuam ausência, mas a representação literal do traço não foi preservada.

Nenhuma dessas diferenças foi corrigida artificialmente ou publicada no armazenamento de produção.

## Construtoras — 3T26

Cury, Direcional, Pacaembu e Plano & Plano mantiveram todas as tabelas idênticas, incluindo nomes, esquemas e linhas. Na Tenda, cinco tabelas ficaram idênticas; a sexta (`table003.json`, página 5, VGV bruto por faixa de renda) preservou seus limites e melhorou a escrita:

| Antes | Depois |
|---|---|
| `ConjuntodeRendas` | `Conjunto de Rendas` |
| `CenarioAntigo` | `Cenário Antigo` |
| `Novo Cenario` | `Novo Cenário` |
| `0-2850`, `2850-4700`, `4700-8600` | `0 - 2850`, `2850 - 4700`, `4700 - 8600` |
| `0-3200`, `3200-5000`, `5000-9600` | `0 - 3200`, `3200 - 5000`, `5000 - 9600` |

A página 5 do PDF foi conferida visualmente e corresponde à nova escrita. A comparação normalizada apenas por espaços/acentos confirmou igualdade de cabeçalhos e linhas. O comparador literal marcou a tabela como removida/nova; isso não representa perda de dados neste caso.

Os 38 gráficos das cinco construtoras mantiveram esquema e linhas idênticos. Não houve remoção/adição de dígitos numéricos nas tabelas comparadas. Isso é uma avaliação de regressão contra as extrações anteriores, não uma auditoria individual de todos os valores dos cinco PDFs.

## Cobertura e limitações

A triagem de números da camada nativa do PDF manteve os mesmos alertas anteriores nas construtoras: Cury 1, Direcional 6, Pacaembu 7, Plano & Plano 9 e Tenda 3 ocorrências não encontradas textualmente pelo comparador. Não surgiram novas ocorrências. Essa triagem pode sinalizar diferenças de formato e não prova, sozinha, perda de informação; os alertas preexistentes não foram investigados aqui.
As extrações novas e os baselines disponíveis contêm zero `text_structures`, apesar de a opção de estruturação textual estar habilitada. Os candidatos textuais foram gerados. Esse comportamento já existia antes da troca e não comprova que as respostas de cada chamada LLM estão corretas. O teste não aprofundou essa etapa nem fez alterações nela.
O processamento completo do Docling foi executado, mas não as DAGs de resolução, criação de assinatura ou ingestão. O teste confirma compatibilidade operacional e preservação dos dados comparados; não confirma fidelidade perfeita em todos os caracteres.

## Localização e repetição

- [Amostra, hashes e chaves de origem](../extracoes/ocr-v5-integrado-2026-11-29/amostra.json)
- [Análise estruturada completa](teste-integrado-ocr-v5-2026-11-29.json)
- [Comparação literal completa com os baselines](../extracoes/ocr-v5-integrado-2026-11-29/comparacao-completa.md)
- Pastas de cada PDF: `eval/docling/extracoes/ocr-v5-integrado-2026-11-29/novo/<slug>/extraction/`.
- No Mac Studio, os jobs ficam em `~/ocr-data/pipeline-tmp/jobs/<execution_id>/`. Os IDs estão na tabela abaixo.
- Artefatos brutos e PDFs são locais e ignorados pelo Git. Nenhum commit foi publicado durante o lote.

```sh
python eval/docling/scripts/testar_ocr_runner_local.py \
  --manifesto eval/docling/extracoes/ocr-v5-integrado-2026-11-29/amostra.json \
  --saida eval/docling/extracoes/ocr-v5-integrado-2026-11-29/novo \
  --runner http://10.0.0.10:8081
```

O script verifica SHA256 e é retomável: entradas com sucesso são puladas, evitando repetir extrações e chamadas já concluídas.

| PDF | Início (Brasília) | ID do job remoto |
|---|---|---|
| abecip-2026-08 | 2026-11-29 22:40:05 -0300 | `teste-ocr-v5-abecip-2026-08-20261130T014005Z` |
| abecip-2026-07 | 2026-11-29 22:43:28 -0300 | `teste-ocr-v5-abecip-2026-07-20261130T014328Z` |
| abecip-2026-09 | 2026-11-29 22:47:30 -0300 | `teste-ocr-v5-abecip-2026-09-20261130T014730Z` |
| cury-3T26 | 2026-11-29 22:51:11 -0300 | `teste-ocr-v5-cury-3T26-20261130T015111Z` |
| direcional-3T26 | 2026-11-29 22:52:44 -0300 | `teste-ocr-v5-direcional-3T26-20261130T015244Z` |
| pacaembu-3T26 | 2026-11-29 22:54:33 -0300 | `teste-ocr-v5-pacaembu-3T26-20261130T015433Z` |
| plano-plano-3T26 | 2026-11-29 22:55:07 -0300 | `teste-ocr-v5-plano-plano-3T26-20261130T015507Z` |
| tenda-3T26 | 2026-11-29 22:55:49 -0300 | `teste-ocr-v5-tenda-3T26-20261130T015549Z` |

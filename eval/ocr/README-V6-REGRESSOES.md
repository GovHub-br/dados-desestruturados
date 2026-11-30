# PP-OCRv6 médio: comparação dos problemas encontrados no V5

Teste de 29/11/2026, diretamente no Mac, sem Docker ou Docling completo.
O serviço do Mac Studio e os dados do MinIO/RustFS não foram alterados.

## Conclusão

O V6 melhora os rótulos de meses e remove os caracteres extras encontrados
em algumas porcentagens pelo V5. Porém, introduz uma perda de vírgula:
`9,33%` vira `933%`. A amostra não justifica substituir imediatamente o V5.
O próximo teste de integração, se realizado, deve conferir essa célula no
resultado final do Docling, além dos PDFs das construtoras.

## Amostra e método

- ABECIP julho e agosto de 2026, páginas 6, 7 e 8: oito regiões de imagens.
- Preparação aproximada à do Docling 2.95: seleção/dilatação de regiões,
  renderização PDFium a 4,5 e redução para escala 3. A origem das caixas de
  imagens é PDFium; não é uma reprodução exata do backend docling-parse.
- Mesmas imagens e ordem para todos os processos; entrada RGB, dois threads
  de CPU, ONNX Runtime 1.32.0 e limite monitorado de 10.240 MiB por processo.
- V5: detector V4 mobile, classificador V4 mobile e reconhecedor V5 latino
  mobile, RapidOCR 3.8.1. V6: detector/reconhecedor V6 medium, mesmo tipo de
  classificador, RapidOCR 3.10.0. Nenhum modelo foi treinado ou ajustado.
- Controle adicional: V5 executado com RapidOCR 3.10.0. Os textos de todos os
  tokens das oito imagens foram idênticos aos do V5 com 3.8.1.
- Números de referência de agosto: 202 células transcritas independentemente
  em experimento anterior, incluindo séries mensais/anuais e instituições.
- Conferência ampliada: todos os 48 rótulos de meses das duas tabelas por PDF
  e todas as 126 porcentagens da tabela de indicadores da página 6 dos dois
  PDFs, com referência visual independente. As caixas dos meses foram
  localizadas pelos tokens do V5, sem usar seu texto como verdade.
- A comparação de porcentagens exige texto exato, ignorando apenas espaços.
  Caracteres extras e perda de vírgula contam como erro. Os 202 números
  financeiros seguem a comparação numérica brasileira do experimento anterior.

## Resultados

| Conferência | V5 latino | V6 médio |
|---|---:|---:|
| Valores financeiros de agosto | 202/202 | 202/202 |
| Rótulos de meses julho/agosto | 45/48 | 48/48 |
| Porcentagens da página 6 | 123/126 | 125/126 |
| Rótulos críticos anteriores (Jul e AGO) | 5/5 | 5/5 |
| Palavras dos cabeçalhos de agosto | 8/8 | 8/8 |
| Traços de ausência detectados | 0/6 | 0/6 |
| Tempo de OCR nas oito imagens | 19,9 s | 104,7 s |
| Pico de memória do processo | 1.122 MiB | 1.871 MiB |

Tempos são de uma execução, excluindo inicialização, sem afirmar desempenho
do pipeline completo. O V5 com RapidOCR 3.10.0 manteve os mesmos acertos.
Os traços ausentes não foram tratados como zeros ou como acertos.

## Diferenças concretas

O V6 corrigiu estes erros observados no OCR isolado do V5:

| PDF / tabela | PDF original | V5 | V6 |
|---|---|---|---|
| Julho p.7, poupança | Out | ino | Out |
| Julho p.7, financiamentos | Out | ino | Out |
| Agosto p.7, financiamentos | Out | ano | Out |
| Julho p.6, Ibovespa 2024 | -10,36% | ;-10,36% | -10,36% |
| Julho p.6, Índice Imobiliário 2024 | -24,95% | 6-24,95% | -24,95% |
| Agosto p.6, Índice Imobiliário 2024 | -24,95% | ;-24,95% | -24,95% |

O V6 introduziu este erro:

| PDF / tabela | PDF original | V5 | V6 |
|---|---|---|---|
| Agosto p.6, Fundo Referenciado DI 2026 | 9,33% | 9,33% | 933% |

O erro foi confirmado visualmente no recorte original. Não há regra de
correção aplicada. A página 6 está fora das 202 células financeiras avaliadas
anteriormente; ampliar a referência tornou possível identificar a regressão.
As porcentagens são da tabela de outros indicadores, não da série mensal de
financiamentos. Mesmo assim, são relevantes para a fidelidade da extração.

Nos artefatos do Docling completo, a variante de outubro de agosto havia sido
`ino`; neste teste isolado foi `ano`. Ambos são incorretos. Não se deve
extrapolar cada token do OCR isolado para a tabela final sem nova integração.

## Artefatos e reprodução

Resumo versionável: [comparacao-v6-regressoes-2026-11-29.json](comparacao-v6-regressoes-2026-11-29.json).
Referência ampliada: [reference_v6_regressions.json](reference_v6_regressions.json).
Entradas renderizadas, manifestações, recortes visuais e saídas completas dos
três processos estão em `eval/ocr/artefatos/v6-regressoes-2026-11-29/`, ignorado
pelo Git. O resumo contém hashes dos PDFs e dos modelos.

Prepare as imagens, com o ambiente que contém PDFium e SciPy:

```sh
python eval/ocr/prepare_rendered.py julho.pdf /tmp/ocr/julho --page 6 --page 7 --page 8
python eval/ocr/prepare_rendered.py agosto.pdf /tmp/ocr/agosto --page 6 --page 7 --page 8
```

Execute cada configuração em seu próprio processo, repetindo `--input` para
as oito imagens, sem incluir as prévias de inspeção:

```sh
python eval/ocr/benchmark.py --engine rapid-v6-medium --channel-order rgb \
  --memory-limit-mib 10240 --input IMAGEM_1 --input IMAGEM_2 --output v6.json
```

Use `rapid-v5-latin` para o V5. O V6 requer o ambiente separado descrito em
`requirements-next.txt`; os tipos mobile/medium são definidos explicitamente
para evitar que mudanças nos padrões da biblioteca alterem os modelos.

```sh
python eval/ocr/evaluate.py v5.json v6.json \
  --reference eval/ocr/reference_v6_regressions.json --output regressions.json
python eval/ocr/evaluate.py v5.json v6.json \
  --render-manifest MANIFESTO_AGOSTO --output financial.json
```

O manifesto de agosto é o JSON gerado pelo preparador. A avaliação dos
cabeçalhos usa `--reference eval/ocr/reference_headers_august.json` junto do
mesmo manifesto. Não foram executados os oito PDFs completos no Mac Studio
com V6, nem etapas de resolução, fallback ou publicação nesta rodada.

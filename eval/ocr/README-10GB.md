# Segunda rodada de OCR: limite de 10 GiB

Experimento de 29/11/2026, autorizado após a primeira rodada limitada a 2 GiB.
Executado diretamente no macOS, sequencialmente, com dois threads de CPU nos
executores RapidOCR. Não executa Docker, Docling completo, gráficos ou LLM.
Nenhum serviço/configuração ou dado de produção foi alterado.

O limite de cada processo foi `--memory-limit-mib 10240` (10 GiB). O monitor
amostra RSS a cada 100 ms e encerra o processo ao ultrapassar esse valor;
não é uma reserva rígida de memória. Todos os testes desta rodada concluíram.

## Resultado

O **PP-OCRv5 latino leve com ONNX Runtime continua sendo a recomendação para
validação no Docling do Mac Studio**. O PP-OCRv6 médio e o detector PP-OCRv5
maior com reconhecimento latino empataram em acertos na amostra de agosto,
com maior consumo de memória e tempo de execução.

| Configuração | Números fiéis | Rótulos críticos | Palavras dos cabeçalhos | Traços | Pico de RSS | Tempo de OCR |
|---|---:|---:|---:|---:|---:|---:|
| PP-OCRv4 mobile / PyTorch | 195/202 | 0/5 | 1/8 | 0/6 | 2369 MiB | 99.6 s |
| PP-OCRv5 latino leve / ONNX | 202/202 | 5/5 | 8/8 | 0/6 | 1070 MiB | 17.2 s |
| PP-OCRv5 server / ONNX | 197/202 | 3/5 | 1/8 | 0/6 | 3945 MiB | 103.8 s |
| Detector server + latino / ONNX | 202/202 | 5/5 | 8/8 | 0/6 | 4205 MiB | 27.4 s |
| PP-OCRv6 médio / ONNX | 202/202 | 5/5 | 8/8 | 0/6 | 2228 MiB | 108.5 s |

Os números ignoram espaços/separadores de milhar e interpretam a vírgula
decimal. As diferenças numéricas do PP-OCRv4 e PP-OCRv5 server foram somente
trocas de vírgula por ponto; os 202 conjuntos de dígitos foram preservados.
Isso mede fidelidade da transcrição, sem afirmar que todos esses casos virariam
valores errados depois da normalização do pipeline.

Os seis traços de ausência (`-`) não foram detectados por nenhuma configuração
RapidOCR avaliada. Não foram contados como acertos por estarem sem token.
Esse aspecto continua exigindo conferência na montagem das tabelas do Docling.

Tempos são de uma execução por configuração nas mesmas seis regiões de
julho/agosto, excluindo inicialização e download dos modelos. Não são médias
estatísticas. Memória é o pico de RSS do processo, não a RAM total do Mac.

## Reprodução do erro de produção

Com **RapidOCR 3.8.1 + PP-OCRv4 mobile + PyTorch 2.12.0**, nas imagens preparadas
de forma semelhante ao Docling:

- Julho: os dois rótulos `Jul` foram reconhecidos corretamente.
- Agosto, tabela de poupança: `Jul` foi reconhecido como `Im` (confiança 0,57821).
- Agosto, tabela de financiamentos: `Jul` foi reconhecido como `m` (0,82763).
- Agosto, os três cabeçalhos: `AGO/2026` foi reconhecido como `AG0/2026`.

Essa é a mesma combinação de erros observada nos artefatos de produção. Foi
reproduzida antes de TableFormer, assinatura, contrato ou resolução semântica.
O pico foi 2.369 MiB; a tentativa anterior, limitada a 2.048 MiB, havia sido
interrompida antes de concluir agosto. Aumentar o limite permitiu completar
a reprodução; a leitura errada persistiu.

Não identificamos um defeito geral do PyTorch. O experimento mostra que essa
combinação de modelos, executor e preparação das imagens produz o erro; a
versão ONNX dos modelos da mesma família não reproduziu `Im/m`, embora tenha
reproduzido os zeros nos cabeçalhos. As imagens nativas dos dois recortes `Jul`
são idênticas entre julho e agosto; o posicionamento/renderização no PDF difere.

## Configurações comparadas

- **Referência:** detector/reconhecedor PP-OCRv4 mobile, classificador antigo
  PP-OCRv4 mobile, PyTorch CPU, RapidOCR 3.8.1.
- **Latino leve:** mantém detector/classificador PP-OCRv4 mobile e usa o
  reconhecedor latino PP-OCRv5 mobile, ONNX CPU, RapidOCR 3.8.1.
- **PP-OCRv5 server:** detector e reconhecedor PP-OCRv5 server; classificador
  PP-OCRv4 mobile; ONNX CPU, RapidOCR 3.8.1. O reconhecedor desse catálogo usa
  a variante `ch`; não é uma versão server do reconhecedor latino.
- **Server + latino:** detector PP-OCRv5 server, reconhecedor latino PP-OCRv5
  mobile e classificador PP-OCRv4 mobile; ONNX CPU, RapidOCR 3.8.1.
- **PP-OCRv6 médio:** detector e reconhecedor multilíngues medium, incluindo
  português no catálogo, classificador PP-OCRv4 mobile; ONNX CPU,
  RapidOCR 3.10.0 em ambiente separado. A rota usa `lang_type=ch` para o mesmo
  modelo multilíngue do catálogo; não restringe o reconhecimento a chinês.

Cada configuração rodou em um processo próprio. Todos receberam as mesmas
imagens RGB, com as mesmas posições de avaliação e limite de memória. A
diferença de versão no caso PP-OCRv6 significa que comparamos configurações
completas de OCR, não somente os pesos de reconhecimento isoladamente.

## Referência independente e limites

Foram avaliados 202 números, seis traços e cinco rótulos críticos de agosto
com a [referência inicial](reference_august.json), além de oito palavras dos
cabeçalhos, incluindo acentos com uma [referência complementar](reference_headers_august.json).
As palavras incluem `EVOLUÇÃO`, `POUPANÇA`, `NÚMERO`, `Construção` e `Aquisição`.
São textos lidos visualmente no PDF, usados somente na avaliação. Nenhuma
referência é fornecida aos modelos durante o reconhecimento.

Julho foi usado como controle de leitura, sem auditoria numérica completa nesta
rodada. Não concluímos que o candidato é superior em todos os PDFs, idiomas,
porcentagens, textos ou construtoras. A preparação das imagens aproxima o
Docling 2.95 com PDFium, sem importar docling-parse ou carregar o pipeline
completo; veja as limitações na [primeira rodada](README.md).

## Repetição

Use o ambiente da primeira rodada para PP-OCRv4/v5. PyTorch requer o arquivo
opcional `requirements-torch.txt`. PP-OCRv6 usa um ambiente separado:

```sh
uv venv --python 3.12 /private/tmp/abecip-ocr-next-venv
uv pip install --python /private/tmp/abecip-ocr-next-venv/bin/python -r eval/ocr/requirements-next.txt
```

Após preparar as imagens com `prepare_rendered.py`, um exemplo completo:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 /private/tmp/abecip-ocr-next-venv/bin/python eval/ocr/benchmark.py \
  --engine rapid-v6-medium --channel-order rgb --memory-limit-mib 10240 \
  --input /private/tmp/abecip-ocr-rendered/abecip-prod-2026-07-p7-region0-scale3.png \
  --input /private/tmp/abecip-ocr-rendered/abecip-prod-2026-07-p8-region0-scale3.png \
  --input /private/tmp/abecip-ocr-rendered/abecip-prod-2026-07-p8-region1-scale3.png \
  --input /private/tmp/abecip-ocr-rendered/abecip-prod-2026-07-p8-region2-scale3.png \
  --input /private/tmp/abecip-ocr-rendered/abecip-prod-2026-08-p7-region0-scale3.png \
  --input /private/tmp/abecip-ocr-rendered/abecip-prod-2026-08-p8-region0-scale3.png \
  --output eval/ocr/artefatos/resultados/rapid-v6-medium-10g-rendered.json
```

Para os modelos anteriores, use `/private/tmp/abecip-ocr-venv/bin/python` e
`--engine rapid-v4 --backend torch`, `rapid-v5-latin`, `rapid-v5-server` ou
`rapid-v5-server-latin`, mantendo os demais argumentos. O padrão de segurança
do script continua em 2 GiB; 10 GiB precisa ser informado explicitamente.

O avaliador pode ser executado com cada referência separadamente:

```sh
/private/tmp/abecip-ocr-venv/bin/python eval/ocr/evaluate.py \
  eval/ocr/artefatos/resultados/rapid-v6-medium-10g-rendered.json \
  --render-manifest /private/tmp/abecip-ocr-rendered/abecip-prod-2026-08-scale3.json \
  --output eval/ocr/artefatos/resultados/avaliacao-v6.json
```

Acrescente `--reference eval/ocr/reference_headers_august.json` e troque o
arquivo de saída para avaliar as palavras dos cabeçalhos.

As saídas completas e ambientes resolvidos estão em `artefatos/`, ignorado
pelo Git. Os resumos versionáveis estão em
[comparacao-10gb-2026-11-29.json](comparacao-10gb-2026-11-29.json) e
[cabecalhos-10gb-2026-11-29.json](cabecalhos-10gb-2026-11-29.json).

## Próximo passo

O perfil do projeto foi implementado na branch `feat/docling-ocr-v5-latino`.
Além dos testes isolados, o adaptador OCR real do Docling 2.95 foi instanciado
localmente com as opções da implementação e aplicado às duas imagens de agosto:
202/202 números, 5/5 rótulos, 8/8 palavras dos cabeçalhos e 0/6 traços.
Resultados: [avaliação do adaptador](validacao-adaptador-docling-2026-11-29.json)
e [cabeçalhos](validacao-adaptador-cabecalhos-2026-11-29.json).
Esse teste não carrega layout/TableFormer/gráficos e não substitui a conversão
integrada no Mac Studio. O procedimento de atualização e retorno está em
[operação do runner](../../docs/operations/docling-runner-launchd.md).

Validar o reconhecedor latino PP-OCRv5/ONNX no Docling completo do Mac Studio,
conferindo a reconstrução das tabelas, valores, rótulos e ausências. A mudança
de extração envolve configurar explicitamente o OCR e instalar ONNX Runtime
no ambiente do serviço. Não exige ampliar contrato ou assinatura.

## Pesquisa de modelos

- [PaddleOCR: reconhecimento PP-OCRv5 multilíngue e português](https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)
- [RapidOCR: modelos e variantes disponíveis](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/)
- [Catálogo RapidOCR 3.10.0: rotas/modelos PP-OCRv6](https://github.com/RapidAI/RapidOCR/blob/v3.10.0/python/rapidocr/default_models.yaml)

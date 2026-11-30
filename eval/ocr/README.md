# Comparação local de OCR — ABECIP

**Atualização:** a [segunda rodada, com limite de 10 GiB](README-10GB.md),
concluiu a referência PyTorch, reproduziu `Jul → Im/m` e ampliou os modelos
avaliados. Os resultados abaixo descrevem a primeira rodada, limitada a 2 GiB.

Experimento de 29/11/2026, diretamente no macOS, sem Docker, Docling completo,
modelos de gráficos, LLM ou escrita nos armazenamentos de produção.

## Resultado

O reconhecimento **PP-OCRv5 mobile latino, executado pelo ONNX Runtime**, foi
o melhor candidato desta amostra. Ele manteve o detector e o classificador
PP-OCRv4; a mudança de modelo foi somente no reconhecimento do texto.
Isso ainda não autoriza concluir que o pipeline completo está corrigido.

Foram executadas três configurações em sete imagens (julho, agosto e setembro)
e nas seis regiões renderizadas de julho/agosto: 39 entradas concluídas.
Julho e setembro serviram como controles exploratórios; a avaliação quantitativa
abaixo está restrita às células de agosto com referência independente.

### Imagens renderizadas com preparação semelhante à do Docling

| Configuração | Números fiéis¹ | Rótulos críticos | Traços de ausência | Pico de RSS do processo | Tempo de OCR² |
|---|---:|---:|---:|---:|---:|
| PP-OCRv4 mobile, ONNX | 194/202 | 2/5 | 0/6 | 1.076 MiB | 17,7 s |
| PP-OCRv5 latino, ONNX | 202/202 | 5/5 | 0/6 | 1.073 MiB | 16,6 s |
| Apple Vision, accurate, pt-BR/en-US | 201/202 | 5/5 | 3/6 | 316 MiB | 3,3 s |

¹ Comparação numérica por célula: ignora espaços/separadores de milhar e
interpreta vírgula decimal. As oito diferenças do PP-OCRv4 foram trocas de
vírgula por ponto; os dígitos foram preservados. Isso é uma diferença de
transcrição, não evidência de oito valores errados em produção. A Apple leu
`15` onde o PDF contém `5` na quantidade acumulada de BANPARÁ/construção.

² Soma de inferência das seis imagens, sem inicialização/download de modelos.
Tempos de uma execução, sem aquecimento ou análise estatística. RSS é do
processo Python, não toda a memória unificada nem serviços do macOS.
Valores exatos estão no [JSON da comparação](comparacao-2026-11-29.json).

### Imagens originais embutidas no PDF

| Configuração | Números fiéis | Rótulos críticos | Traços de ausência | Pico de RSS do processo |
|---|---:|---:|---:|---:|
| PP-OCRv4 mobile, ONNX | 202/202 | 5/5 | 0/6 | 1.312 MiB |
| PP-OCRv5 latino, ONNX | 202/202 | 5/5 | 0/6 | 1.313 MiB |
| Apple Vision | 197/202 | 5/5 | 0/6 | 344 MiB |

Nas imagens originais, a Apple teve três diferenças de separadores, leu
`148.614` onde consta `748.614` e não detectou a quantidade `2` de BANRISUL.
Não recomendamos escolhê-la apenas por acertar os rótulos e consumir menos RAM.

## O que aprendemos sobre o erro

- Os dois recortes nativos contendo `Jul`, comparados pixel a pixel, são
  idênticos entre julho e agosto. O texto impresso não mudou nessas regiões.
- O PP-OCRv4 isolado leu `Jul` e `AGO/2026` corretamente nas imagens nativas.
- Com preparação semelhante à do Docling, o mesmo PP-OCRv4/ONNX leu
  `AG0/2026`, com zero, nos três cabeçalhos de agosto. O PP-OCRv5 latino
  acertou os três nas mesmas imagens.
- A seleção aproximada de regiões gerou três recortes separados na página 8
  de julho e um recorte unificado na de agosto. O posicionamento dos elementos
  influencia o que chega ao OCR, mesmo com tabelas visualmente semelhantes.
- `Im`/`m` no lugar de `Jul` **não foram reproduzidos no executor ONNX**.
  A reprodução exata desse erro foi obtida depois com PyTorch na segunda rodada.

Portanto, há evidência de interação entre preparação da imagem e reconhecimento.
Não há evidência suficiente para atribuir tudo à resolução do PDF, ao modelo
sozinho ou ao TableFormer. Os artefatos de produção já continham os rótulos
errados antes da resolução semântica.

## Proteção de memória

Cada configuração rodou em processo separado, sequencialmente. Os executores
RapidOCR usaram dois threads de CPU. O monitor encerra o processo acima de
2.048 MiB de RSS, amostrado a cada 100 ms; não é uma reserva rígida de RAM.

Uma tentativa adicional com PP-OCRv4/PyTorch 2.12.0 concluiu as quatro regiões
de julho e ultrapassou o limite ao iniciar agosto. Foi encerrada com código 70,
sem aumentar o limite ou executar o Docling. Esse resultado parcial não entra
na tabela. Após autorização, a segunda rodada usou limite de 10 GiB e concluiu
esse teste localmente; o Docling completo continua sem execução local.

## Referência e limites

[reference_august.json](reference_august.json) contém 213 verificações:
202 números, seis traços de ausência e cinco rótulos (`Jul` duas vezes e
`AGO/2026` três vezes). Os valores foram transcritos/conferidos no PDF oficial
na auditoria independente anterior; não vieram da saída dos OCRs em comparação.
As regiões são retângulos nas imagens nativas, usados somente para avaliação.
Não há lista de meses ou substituições corretivas alimentando o reconhecimento.

O avaliador procura o token no local da célula; não faz reconstrução de tabelas,
não considera ausência de token um acerto para `-` e não altera letras/dígitos.
As porcentagens e todos os demais textos do PDF não foram auditados por ele.

A preparação segue o código da versão 2.95.0: regiões de bitmap dilatadas,
cobertura >75% convertida em página inteira e renderização PDFium a 4,5x,
seguida de redução para 3x (216 dpi). Usa limites de imagens obtidos por PDFium
como aproximação dos limites obtidos por docling-parse. Também reproduz o envio
do array RGB pelo adaptador do Docling. **Não é uma reprodução idêntica da
produção:** não carrega docling-parse, o executor principal é ONNX, e versões
de Python/PDFium podem diferir. O pipeline completo, os traços de ausência e
a reconstrução das tabelas ainda precisam de verificação no Mac Studio.

Os scripts, a referência e o resumo são versionáveis. PDFs, imagens e saídas
completas estão em `artefatos/`, ignorado pelo Git. Nenhuma configuração de
produção, contrato, assinatura ou dado publicado foi alterado.

## Repetir sem Docker

Crie um ambiente próprio; **não instale o requirements.txt da raiz**:

```sh
uv venv --python 3.12 /private/tmp/abecip-ocr-venv
uv pip install --python /private/tmp/abecip-ocr-venv/bin/python -r eval/ocr/requirements.txt
```

Extraia as imagens nativas com Poppler; os nomes precisam corresponder à referência:

```sh
pdfimages -f 7 -l 8 -png /private/tmp/abecip-prod-2026-08.pdf /private/tmp/abecip-aug-native
```

Execute uma configuração por vez (troque `rapid-v5-latin` por `rapid-v4` ou `apple`):

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 /private/tmp/abecip-ocr-venv/bin/python eval/ocr/benchmark.py \
  --engine rapid-v5-latin \
  --input /private/tmp/abecip-aug-native-000.png \
  --input /private/tmp/abecip-aug-native-001.png \
  --input /private/tmp/abecip-aug-native-002.png \
  --input /private/tmp/abecip-aug-native-003.png \
  --output eval/ocr/artefatos/resultados/local-native.json

/private/tmp/abecip-ocr-venv/bin/python eval/ocr/evaluate.py \
  eval/ocr/artefatos/resultados/local-native.json \
  --output eval/ocr/artefatos/resultados/local-avaliacao.json
```

Para a variante renderizada:

```sh
/private/tmp/abecip-ocr-venv/bin/python eval/ocr/prepare_rendered.py \
  /private/tmp/abecip-prod-2026-08.pdf eval/ocr/artefatos/renderizadas

OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 /private/tmp/abecip-ocr-venv/bin/python eval/ocr/benchmark.py \
  --engine rapid-v5-latin --channel-order rgb \
  --input eval/ocr/artefatos/renderizadas/abecip-prod-2026-08-p7-region0-scale3.png \
  --input eval/ocr/artefatos/renderizadas/abecip-prod-2026-08-p8-region0-scale3.png \
  --output eval/ocr/artefatos/resultados/local-rendered.json

/private/tmp/abecip-ocr-venv/bin/python eval/ocr/evaluate.py \
  eval/ocr/artefatos/resultados/local-rendered.json \
  --render-manifest eval/ocr/artefatos/renderizadas/abecip-prod-2026-08-scale3.json \
  --output eval/ocr/artefatos/resultados/local-rendered-avaliacao.json
```

`requirements-torch.txt` e `--backend torch` são opcionais, para a referência de
produção. A sequência PyTorch atingiu o limite local; não é necessária para
repetir o teste do candidato ONNX. Na versão RapidOCR 3.8.1, o catálogo de
reconhecimento latino PP-OCRv5 está disponível em ONNX e não em PyTorch.

## Próximo passo recomendado

Confirmar PP-OCRv5 latino/ONNX no Docling completo do Mac Studio, com os PDFs
de controle, verificando tabelas, números, rótulos e os traços. Só depois
configurar explicitamente o OCR do serviço e sua dependência ONNX Runtime.
Essa mudança é na extração; não exige ampliar contrato ou assinatura.

## Fontes da pesquisa

- [RapidOCR: modelos disponíveis](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/)
- [RapidOCR: catálogo fixado em 3.8.1](https://github.com/RapidAI/RapidOCR/blob/v3.8.1/python/rapidocr/default_models.yaml)
- [ocrmac: OCR nativo da Apple](https://github.com/straussmaximilian/ocrmac)
- [Docling 2.95: adaptador RapidOCR](https://github.com/docling-project/docling/blob/v2.95.0/docling/models/stages/ocr/rapid_ocr_model.py)
- [Docling 2.95: seleção das regiões](https://github.com/docling-project/docling/blob/v2.95.0/docling/models/base_ocr_model.py)
- [Docling 2.95: renderização do PDF](https://github.com/docling-project/docling/blob/v2.95.0/docling/backend/docling_parse_backend.py)

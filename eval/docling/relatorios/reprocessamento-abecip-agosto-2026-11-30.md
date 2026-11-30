# Reprocessamento ABECIP agosto/2026 — 30/11/2026

Este relatório registra o diagnóstico anterior à correção do resolvedor.
A correção e os testes locais posteriores estão documentados em
[Resolução dos valores comuns](../../abecip/resolucao-valores-comuns-2026-11-30.md).
A implantação e a ingestão efetiva em produção continuam pendentes.

## Resultado

Extração, resolução, fallback e revalidação concluídos com sucesso no Airflow.
A ingestão raw concluiu somente em simulação. **Nenhum arquivo de agosto foi
publicado no RustFS:** o inventário de `data-lake-mcid/raw/abecip/2026-08/`
estava vazio antes e continuou vazio ao final.

O OCR V5 latino corrigiu os dois rótulos `Jul` e os três cabeçalhos `AGO/2026`.
Os 202 valores financeiros e seis ausências auditados coincidem com a referência
visual independente do PDF, tanto na extração quanto no schema resolvido.

## Execuções

- Documento: `2026-11-29_15-47-48Z__d5cd08f48fbe6534dc0fbefdafcb2934`.
- Extração: `dag_detecta_pdf_e_extrai__abecip__2026-08__20261130T124901Z`.
- DAG de extração: `manual__2026-11-30T12:48:57.625496+00:00` (success).
- Resolução inicial: `manual__2026-11-30T12:52:22.796370+00:00` (success).
- Fallback: `manual__2026-11-30T12:52:30.356213+00:00` (success).
- Revalidação: `manual__2026-11-30T12:56:23.406830+00:00` (success).
- Raw: `manual__agosto_v5_simulacao__20261130T1300Z` (success, `simular=true`).

A DAG de extração foi executada com `airflow dags test` no scheduler da VM,
usando `FORCE_EXTRACT=true` somente nesse processo e a chave exata do manifesto
de agosto. Os disparos seguintes seguiram pelo scheduler normalmente. Não houve
mudança permanente de configuração, código, agendamento ou estado de pausa das
DAGs. `RAW_AUTO_INGEST_DOMAINS=construtoras` continua sem ingestão automática ABECIP.
Os artefatos anteriores foram preservados; a nova extração criou 94 objetos no
MinIO, incluindo o manifesto. Os logs confirmam o modelo V5 latino.

## Pendência encontrada antes da publicação

Os 36 registros de `financiamentos_imobiliarios.por_modalidade_e_instituicao`
ficaram com `periodo.rotulo_publicado` e `periodo.tipo_periodo` nulos no schema.
Não é um erro do OCR: as três tabelas têm `AGO/2026` corretamente, e o fragmento
da LLM e o candidato persistido declaram:

```json
"valores_fixos": {
  "periodo.rotulo_publicado": "AGO/2026",
  "periodo.tipo_periodo": "mensal"
}
```

O mapeamento utiliza `tipo_origem=linhas_de_tabelas`. Em
`source_mapping_resolvers.py`, `_resolve_table_rows_from_sources_mapping`
encaminha cada fonte separadamente para `_resolve_table_rows_mapping`, sem
propagar os valores fixos comuns. Como estes estão no nível da coleção, o
resolvedor deixa de aplicá-los. A validação atual aprovou as cinco coleções e
registrou zero falhas de mapeamento, sem detectar essa perda de contexto.

Reprodução local com as mesmas três tabelas e o mesmo candidato: 36/36 linhas
perdem o período. Como controle, declarar os mesmos valores fixos em cada fonte
recupera o período nas 36 linhas e mantém todos os outros campos idênticos.
Esse controle foi apenas local: não alterou o candidato ou dados de produção.

Também permanece nulo `competencia_referencia.rotulo_publicado` no schema;
a ingestão consegue obter `2026-08` do manifesto. Já os campos de período por
instituição seriam publicados nulos pela transformação atual. Por isso o
sucesso técnico da simulação não foi tratado como autorização para publicar
um resultado incompleto.

A próxima correção indicada é genérica no resolvedor: aplicar os valores fixos
comuns também em coleções compostas por várias tabelas, preservando a precedência
dos valores específicos de cada fonte/segmento. Não requer repetir o Docling,
alterar o contrato ou criar regra específica para ABECIP. Após corrigir e testar,
revalidar o candidato existente e conferir novamente antes da ingestão efetiva.

## Imperfeições conhecidas do OCR

- `Out → ino` na tabela mensal histórica, sem afetar os valores de janeiro a
  agosto selecionados pelo contrato.
- `;-24,95%` na tabela de outros indicadores, fora das coleções financeiras auditadas.
- Seis traços de ausência representados por células vazias, preservando ausência.

## Evidência local

JSONs de extração, schema, auditorias, candidato e reprodução estão em
`/private/tmp/abecip-agosto-reprocessado-20261130/`. Os artefatos completos de
produção estão no MinIO nos prefixos da extração acima e do fallback:

```text
fallback/abecip/abecip/
  document_id=2026-11-29_15-47-48Z__d5cd08f48fbe6534dc0fbefdafcb2934/
  execution_id=dag_valida_e_fallback_llm__manual__2026-11-30T12_52_30.356213_00_00/
```

A assinatura foi publicada pelo fallback no MinIO; essa publicação é distinta
da ingestão dos registros no RustFS, que não foi executada em modo de escrita.

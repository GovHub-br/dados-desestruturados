# Resolução local dos valores comuns — ABECIP agosto/2026

## Resultado

A correção genérica do resolvedor preencheu `periodo.rotulo_publicado=AGO/2026`
e `periodo.tipo_periodo=mensal` nos 36 registros por modalidade e instituição.
Foram alterados exatamente esses 72 campos antes nulos. Todos os demais campos
do schema ficaram idênticos ao resultado anterior.

Os 202 valores numéricos e as seis ausências foram conferidos novamente com a
referência independente já auditada do PDF: 208 verificações corretas, sem
divergências. Os rótulos abrangidos por essa auditoria também passaram.

## Entradas e execução

- Documento: `2026-11-29_15-47-48Z__d5cd08f48fbe6534dc0fbefdafcb2934`.
- Extração V5 existente: `dag_detecta_pdf_e_extrai__abecip__2026-08__20261130T124901Z`.
- Candidato existente: fallback de `2026-11-30T12:52:30.356213+00:00`.
- Contrato local: `infra/minio-bootstrap/contracts/abecip/v2.5.0/contrato_semantico_abecip.json`,
  a mesma versão indicada pelo manifesto de extração.
- A assinatura foi mantida intacta e as cinco coleções foram resolvidas pelo
  `ResolveSchemaUseCase.resolve_canonical_mapping` local.

O teste reutilizou cópias locais dos artefatos anteriores. Não executou Docling,
LLM, Docker ou DAGs, nem acessou ou escreveu MinIO/RustFS. A mudança no prompt
foi verificada no código e pela suíte; nenhuma nova resposta de LLM foi gerada.

## Alteração e precedência

Em `linhas_de_tabelas`, o resolvedor combina os valores em memória para cada
fonte. A ordem é: campos extraídos, `valores_fixos` da coleção,
`valores_fixos` da fonte, `valores_por_segmento` da fonte e
`valores_por_segmento` do segmento. O mais específico prevalece no campo em
conflito; campos irmãos são preservados. O prompt documenta a mesma regra,
sem adicionar conhecimento específico sobre ABECIP ou períodos.

Os testes novos usam um contrato genérico e cobrem caminhos com pontos,
objetos aninhados, múltiplas fontes, conflitos por fonte/segmento, preservação
da assinatura e compatibilidade com instruções antigas de uma ou várias tabelas.

## Verificação do projeto

- `pytest tests/unit`: 477 aprovados e três ignorados por ausência de `rapidocr`
  no ambiente de testes de qualidade.
- `ruff check src tests/unit scripts/validate_repository_structure.py`: aprovado.
- `python scripts/validate_repository_structure.py`: aprovado.
- Os testes novos reproduziram três falhas antes da correção; após a mudança,
  todos passaram.

## Arquivos locais para conferir

Os resultados completos estão em `eval/relatorios/resolucao-abecip-agosto-2026-11-30/`,
diretório de relatórios derivados já ignorado pelo Git:

- `schema_saida_resolvido.json`: resultado local completo.
- `comparacao.json`: os 72 campos corrigidos, com antes e depois.
- `auditoria_valores.json`: as 208 comparações com a referência do PDF.
- `auditoria_resolucao.json`: origens e resultados dos cinco mapeamentos.
- `validacao_layout_signature.json`: validação das regras declaradas no candidato.
- `resumo.json`: identificação das entradas, hash da assinatura e contagens.

O candidato não declara regras de detecção de mudança; por isso a validação
marca compatibilidade com zero regras executadas. A evidência da correção vem
da comparação integral dos schemas e da auditoria explícita dos períodos e
valores, além dos testes de regressão.

## Limites

O campo raiz `competencia_referencia.rotulo_publicado` continua nulo como antes;
esta correção aplica apenas os valores efetivamente declarados na coleção.
As imperfeições de OCR já registradas no relatório de reprocessamento não são
modificadas por esta mudança. O código ainda precisa ser implantado para afetar
as execuções de produção. Nenhum commit ou publicação foi realizado neste teste.

## Teste posterior no Airflow local

Em 30/11/2026, a correção também foi exercitada no Airflow local 3.0.2:

1. Foram copiadas, em leitura de produção, somente as entradas do documento de
   agosto: 94 artefatos da extração, PDF, candidato e contrato. Os artefatos foram
   carregados no MinIO local; candidato e contrato ficaram em
   `testes/airflow-abecip-agosto-2026-11-30/`. Nenhum objeto divergente foi sobrescrito.
2. `dag_resolve_schema_saida` foi disparada pelo CLI e executada pelo scheduler,
   com um único `manifest_key`, contrato explícito e assinatura existente.
   Execução: `manual__teste_valores_comuns_abecip_agosto_20261130`, estado `success`.
3. A tarefa mapeada de resolução executou uma vez, as cinco coleções foram
   resolvidas com zero falhas e `disparar_remapeamento_llm` ficou `skipped`.
4. O schema realmente persistido no MinIO local ficou exatamente igual ao teste
   direto anterior: 36 períodos corretos e 208 verificações de valores/ausências
   aprovadas. Não foi executada nova extração ou chamada LLM.
5. `dag_ingere_raw` foi executada com `airflow dags test`, `simular=true` e a
   chave exata do schema novo. Execução:
   `manual__2026-11-30T16:48:58.385488+00:00`, estado `success`, duas tarefas
   aprovadas. Para esse processo apenas, o destino foi configurado como MinIO
   local (`minio:9000`, bucket `ocr-cidades`, prefixo `raw`); o RustFS não foi
   acessado. A DAG permaneceu pausada e nenhuma configuração persistente mudou.

A simulação preparou seis arquivos para `raw/abecip/2026-08/`: financiamentos
mensais (8 linhas), histórico anual (16), instituições (36), saldos (8),
captações (8) e recursos livres (0, coleção não mapeada pelo contrato atual).
As 36 linhas por instituição preservam `periodo_rotulo=AGO/2026` e
`tipo_periodo=mensal`. Nenhum objeto raw foi gravado.

Evidências e prévias tabulares completas estão no diretório local ignorado
`eval/relatorios/airflow-abecip-agosto-2026-11-30/`: configurações usadas,
estados das tarefas, schema persistido, auditorias, recibo de simulação, log e
`previa_arquivos_raw/`. O MinIO local conserva os resultados em
`execucoes/abecip/resolucao/abecip/document_id=2026-11-29_15-47-48Z__d5cd08f48fbe6534dc0fbefdafcb2934/execution_id=dag_detecta_pdf_e_extrai__abecip__2026-08__20261130T124901Z/resolution/`.

Esse teste valida a DAG de resolução e a ingestão simulada usando o resultado
real anterior do fallback. Ele não executa novamente coleta, Docling, geração
de assinatura ou publicação de layout, nem valida escrita efetiva no RustFS.

## Regressão com três PDFs anteriores no Airflow local

Foram executadas mais três resoluções pelo scheduler local, utilizando
extrações e assinaturas existentes. A seleção usou candidatos com resultado
histórico completo (cinco mapeamentos resolvidos e nenhuma falha):

| PDF | Organização do período na assinatura | Resultado comparado ao schema histórico |
| --- | --- | --- |
| Julho/2026 | `valores_por_segmento` em cada fonte; tabelas 006–008 | Schema integralmente idêntico; 36 instituições com `JUL/2026` e `mensal` |
| Junho/2026 | `valores_por_segmento` em cada fonte; tabelas 005–007 | Schema integralmente idêntico; 30 instituições com `JUN/2026` e `mensal` |
| Novembro/2025 | `valores_fixos` comuns à coleção | Somente 60 campos antes nulos foram preenchidos: rótulo e tipo de período em 30 instituições, com `Nov/2025` e `mensal` |

Julho e junho utilizaram os candidatos dos experimentos históricos
`exp-contrato-texto-periodo`, tentativa `r2`; novembro utilizou
`exp-faixas-rotulos-2`, tentativa `r2`. As chaves completas das entradas estão
registradas em `casos.json`. O contrato usado explicitamente foi o ativo local
`v2.5.0`, sem alterar o contrato histórico indicado nos manifestos.

As execuções de `dag_resolve_schema_saida` foram:

- `manual__regressao_valores_comuns_abecip_202607_20261130`.
- `manual__regressao_valores_comuns_abecip_202606_20261130`.
- `manual__regressao_valores_comuns_abecip_202511_20261130`.

Todas terminaram em `success`, com uma tarefa mapeada de resolução, cinco
coleções resolvidas e zero falhas. Em todas, `disparar_remapeamento_llm` ficou
`skipped`. Não houve coleta, extração, nova chamada de LLM ou ingestão raw.

Os 560 valores numéricos presentes nos três schemas históricos permaneceram
iguais. Essa é uma comparação de compatibilidade integral entre schemas;
não representa uma nova auditoria visual dos PDFs. As assinaturas e os schemas
históricos no MinIO foram lidos novamente após a execução e continuaram intactos.

Os novos resultados ficaram separados em
`testes/airflow-abecip-regressao-2026-11-30/<competencia>/resolution/` no MinIO
local. As cópias locais, diferenças campo a campo, configurações, estados das
tarefas e script de conferência estão em
`eval/relatorios/airflow-abecip-regressao-2026-11-30/` (ignorado pelo Git).

Esta amostra não apresentou regressão e confirmou outro caso real de valores
comuns antes ignorados, além de agosto. O novo prompt não foi exercitado com
uma chamada de modelo; ele orientará gerações futuras de assinatura.

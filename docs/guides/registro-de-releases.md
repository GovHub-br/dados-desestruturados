# Registro de releases de experimento

Este registro cobre o "Plano da Assinatura de Layout" nos dominios calibrados
(bancos, construtoras): mudanca de codigo/contrato/prompt medida contra a
release anterior, **nos mesmos documentos**. Para a exploracao de dominios
novos fora desse plano (siderurgia_mineracao, petroleo_gas, varejo — sem
release anterior para comparar, ainda em criacao inicial de layout), ver
[registro-de-releases-setores-novos.md](registro-de-releases-setores-novos.md).

O campo `release` de cada trace no Langfuse e a **chave de agrupamento** usada por
`scripts/comparar_releases_langfuse.py` para separar duas condicoes experimentais.
Ele nao guarda o estado do codigo: e apenas um rotulo. Quem garante que o rotulo
significa alguma coisa e este registro.

Sem `ATLAS_RELEASE`, o rotulo sai de git (`dev-<branch>-<sha>[-dirty]`). Isso so
discrimina mudancas **commitadas**. Nao discrimina:

- arvore suja (o sufixo `-dirty` e booleano; 1 ou 17 arquivos alterados dao o mesmo rotulo);
- variavel de ambiente (`FALLBACK_LLM_FRAGMENT_MAX_TOKENS`, por exemplo);
- artefato externo (contrato semantico no MinIO, prompt no Langfuse).

Por isso todo experimento declara o rotulo a mao.

## Como rotular uma execucao

`ATLAS_RELEASE` e lido do ambiente do container e `resolve_release` e memoizada
com `lru_cache`. Exportar na shell depois que os servicos subiram nao tem efeito:
e preciso recriar os servicos.

```bash
ATLAS_RELEASE="exp-gramatica-seletor" docker compose up -d airflow-scheduler airflow-worker
docker compose exec -T airflow-scheduler bash -lc 'echo "$ATLAS_RELEASE"'   # confirme antes de disparar
```

Depois da execucao:

```bash
python scripts/comparar_releases_langfuse.py --base base-contrato-v2 --novo exp-gramatica-seletor
```

## Lotes 1-3 e linha de base (10-14/09): fundacoes do harness

Antes do plano da assinatura de layout, tres lotes corrigiram a base
metodologica e o pipeline de resolucao. Todos resolvidos, sem influencia nas
releases atuais — resumo:

- **Lote 1** (8 hipoteses rotuladas, 10/09): primeira tentativa de rotular
  execucoes para separar hipoteses. Confirmou que o rotulo automatico
  `dev-<branch>-<sha>` nao discrimina arvore suja nem contrato — motivou a
  disciplina de "Como rotular uma execucao" (acima).
- **Lote 2** (`exp-lote-completo`, 11/09): Itau publicou layout com
  `regras_total: 0` e 29 campos `null`; Santander gastou 4 tentativas em
  gramatica de path. Tres causas corrigidas: o resolvedor so aceitava linha
  por rotulo (`seletor_linha.valor_aceito`, nao indice); `valores` exigia
  seletor proprio ausente na maioria das instrucoes; `&` num filtro era
  recusado sem diagnostico. Gabarito dos 4 itens `candidato::bancos::*`
  corrigido em 12/09. **Resolvido.**
- **Lote 3 / ADR 0011** (`exp-contrato-dirige-resolucao`, 13/09): contrato
  passou a dirigir a resolucao (celula projetada pelo tipo do contrato,
  contexto semantico pelos seletores do path, `chaves_de_item` no lugar de
  nomes fixos no codigo). Provas locais bateram byte a byte com o codigo
  anterior nas 7 entidades com layout vigente. Ver
  [docs/adr/0011-resolucao-dirigida-pelo-contrato-e-legado-por-ausencia.md](../adr/0011-resolucao-dirigida-pelo-contrato-e-legado-por-ausencia.md)
  para o detalhe arquitetural. **Resolvido.**
- **Linha de base** (10/09): a execucao `dev-feat-prep_realease-42fd719-dirty`
  ficou misturada com duas outras do mesmo dia sob contrato diferente — por
  isso os numeros abaixo, e nao o rotulo automatico, sao a referencia de
  partida do projeto:

| unidade | precisao | revocacao | igualdade exata | desfecho |
| --- | --- | --- | --- | --- |
| itau / percentuais | 1,00 | 0,50 | 0 | aceito |
| itau / monetarios | 0,00 | 0,00 | 0 | conteudo vazio, 1 tentativa |
| santander / percentuais | 0,00 | 0,00 | 0 | 4 tentativas, gramatica de path |
| santander / monetarios | — | — | — | nao executou |

## Lote 4: pre-requisitos e fase 0 (`exp-prereq-fase0`, 13-14/09)

Contrato ganhou `chaves_de_item{chave, origem_valor}`, `papeis` e
`evidencia_esperada`; layout signature passou a ter um pre-filtro de
evidencia. **Aprovada com ressalva** em 14/09: `assinatura_f1_filtro_chave_declarada`
foi de 0,954 para 1,000, `assinatura_f0_selecao_precisao` de 0,635 para
0,783, nenhuma guarda regrediu de verdade. Virou a base de referencia da
epoca (depois substituida pelo lote 5). Deixou pendente: corrigir o gabarito
do Plano&Plano (seletores por papel) e regravar `assinatura_*` — herdado
pelo lote 5 e ainda aberto hoje (ver pendencias do lote 8, abaixo).

## Lote 5: prompt de construtoras, contratos no Langfuse, pre-filtro completo (`exp-prereq-fase0.1`, 17/09)

Tres mudancas no mesmo branch, medidas juntas:

- **5.1** — prompt de construtoras passou a explicar `chaves_de_item`/
  `origem_das_chaves`/`evidencia_esperada` ja na 1a tentativa (antes so
  aparecia no reparo, depois de ja ter sido rejeitado) — igualando ao prompt
  de bancos, que ja fazia isso.
- **5.2** — contratos semanticos passaram a ser versionados no Langfuse
  (`scripts/sincronizar_contratos_langfuse.py`, mesmo padrao dos prompts),
  fechando uma lacuna de observabilidade. Nao afeta o pipeline (sem
  `ATLAS_RELEASE`).
- **5.3** — o pre-filtro de evidencia passou a ler o artefato completo do
  MinIO quando o resumo do inventario nao decide, em vez de empurrar tudo
  como `amostra_incompleta` sem verificacao.

**Aprovada com ressalva** em 17/09: `selecao_prefiltro_reducao` foi de 0,076
para 0,645, tokens da selecao -15 %, custo total -17 %, nenhuma guarda
regrediu de verdade (as duas quedas aparentes — EZTEC e Santander — eram
gabarito desatualizado e variancia de LLM, ambas confirmadas por `__r2`).
Virou a base de referencia (usada pelos lotes 6, 7 e 8). Pendencias que
deixou, ainda abertas hoje: gabarito EZTEC/Plano&Plano (filtro por slug vs.
nome de exibicao — candidato usa slug, gabarito usa nome), regravar
`assinatura_*` das bases depois da correcao, comparador preferir o run
`__r2` automaticamente quando existir, contrato de bancos sem exigir
periodos historicos de `inadimplencia_90_dias` (item 3.6).

## Lotes 6 e 7: colecao por evidencia — duas tentativas reprovadas (18/09)

- **Lote 6** (`exp-colecao-fragmento`): tentou fazer a colecao por evidencia
  (uma `linhas_de_tabela` cobrindo varias linhas) ser aceita na 1a resposta,
  sem depender do reparo. Funcionou no caso que motivou (Santander
  percentuais: 1 tentativa, 5 periodos), mas a LLM tambem usou colecao
  posicional nos monetarios do Santander e publicou dado errado
  (`current.json` v1.4.0 com valores trocados) porque o gate de publicacao
  aprovava mesmo com campo obrigatorio nao resolvido. **Reprovada**; ponteiro
  revertido para v1.3.0.
- **Lote 7** (`exp-colecao-chave-coluna`): corrigiu o buraco do lote 6 (a
  colecao so e aceita quando a chave do item vem de uma coluna, nunca de um
  valor fixo) e implementou um gate de publicacao que bloqueia quando algum
  campo obrigatorio fica sem valor
  (`OBRIGATORIOS_NAO_RESOLVIDOS_NA_REVALIDACAO`). O alvo de bancos foi
  atingido (percentuais mantiveram 1 tentativa, monetarios voltaram a
  celula com rotulo), mas 3 documentos de construtoras/bancos trocaram de
  linha ou artefato por decisao livre da LLM: Direcional usou
  `identidade_documento` como o proprio *valor* do filtro (em vez de um
  nome real) e ancorou a linha errada; Plano&Plano e Itau ancoraram em
  rotulo/grafico plausivel mas errado. Regressao real, publicada e revertida
  nos 3 (`current.json` de volta a v1.3.0/v1.5.0 conforme o caso).
  **Reprovada.**

Licao que os dois lotes deixaram, e que motivou a Fase 1 (lote 8, abaixo):
prompt fecha um caminho de erro e abre outro (`identidade_documento` como
valor nunca tinha aparecido em 4 rodadas anteriores); a correcao que
funciona e mecanismo em codigo (enumerar as chaves, travar o valor do
filtro de identidade), nao instrucao em texto. **Nota para quem for
reimplementar o gate por obrigatorios**: o C3 do lote 7 ja fez isso
(`evaluate_revalidation_result` bloqueando com
`OBRIGATORIOS_NAO_RESOLVIDOS_NA_REVALIDACAO`) mas foi revertido junto com o
resto do lote — a logica existiu e funcionou, so nao esta mais no codigo.
Reimplementa-la e o item 6.3/6.4 do plano, ainda pendente (ver pendencias do
lote 8).

## Reversao para `exp-prereq-fase0.1` (18/09)

Depois de duas releases reprovadas seguidas (lotes 6 e 7), reversao completa
(nao parcial) para o estado do lote 5, em vez de manter partes como rede de
seguranca:

| item | como |
| --- | --- |
| codigo | `git revert` dos 2 commits (M1-M5 e C1-C3); registro de releases preservado como historico |
| prompts no Langfuse | `comum-contrato`/`unit-mapping-escopo` republicados como versao nova = texto da v1, rotulo `production` |
| `layouts/<dominio>/<entidade>/current.json` | republicado na versao do lote 5 em cada entidade; ponteiros substituidos guardados como `current.rollback-2026-09-18.<versao>.json` |
| `ATLAS_RELEASE` | `base-fase0.1-revertido` (rotulo neutro, para um run acidental nao entrar em `exp-prereq-fase0.1`) |
| scores no Langfuse | mantidos (lotes 6 e 7 seguem consultaveis como evidencia); nada apagado |

Base de referencia voltou a ser **`exp-prereq-fase0.1`**. Nenhuma execucao
nova foi disparada nesta reversao.

## Lote 8: Fase 1 — entradas-alvo enumeradas pelo codigo (`exp-fase1-entradas-esperadas`)

Incremento 3 do roteiro do plano da assinatura. Base de comparacao:
`exp-prereq-fase0.1` (Santander pelo `__r2`), codigo `3ac2478`, contratos
construtoras v1.9.0 e bancos v2.2.0, sem mudanca de contrato. Origem: a leitura
que atravessa os lotes 5-7 — a cada rodada a LLM troca um filtro, um valor de
identidade ou um modo de array por decisao livre, e prompt fecha um caminho
abrindo outro (`empresa=identidade_documento` na Direcional, colecao posicional
no Santander). O contrato ja declara tudo o que a chave precisa; a Fase 1 tira a
montagem da chave da LLM.

| rotulo | itens | hipotese | metrica-alvo | guarda | custo |
| --- | --- | --- | --- | --- | --- |
| `exp-fase1-entradas-esperadas` | F1.1-F1.7, validador chave a chave, prompt `comum-contrato` | com a lista fechada de chaves no payload (`entradas_esperadas`) e o validador exigindo exatamente essas chaves, a LLM deixa de errar estrutura e identidade; o que sobra para ela e o valor do filtro de evidencia e a ancoragem | `assinatura_f1_chaves_fora_das_esperadas` = 0; `assinatura_f1_filtro_valor_identidade_correto` = 1,0; `assinatura_f1_estrutura_valida` = 1,0; `assinatura_f1_entradas_obrigatorias_cobertas@primeira_tentativa` >= 0,98; `llm_acerto_1a_tentativa` da etapa `layout_signature_candidato` sobe | `assinatura_f1_cobertura_obrigatorios`, `assinatura_f0_selecao_revocacao`, `assinatura_f3_arquivo_origem_correto`, `resolucao_cobertura_obrigatorios`, `e2e_apto_para_bronze`; **construtoras: valores resolvidos identicos a base** (a lista fecha as mesmas 12 chaves que a base ja produzia; so o filtro de identidade pode mudar de grafia para o slug) | `e2e_tokens_llm` <= base +10 % (a lista acrescenta entrada ao prompt: 12 entradas em construtoras, 39 em bancos); `llm_tentativas` nao pode subir |

- **F1.1-F1.7** — `domain/fallback/target_enumeration.py`: `TargetEntry`,
  `enumerate_target_entries(contract_context, document_identity)`,
  `match_mapping_keys`, `describe_unexpected_key`. Le o recorte projetado ou o
  contrato bruto (mesmo resultado nos dois: provado nos tres contratos). Uma
  entrada por observacao (valor) e por campo de contexto dinamico (contexto),
  herdando `obrigatorio`; filtro de `seletor_observacao` copiado do seletor;
  filtro de `identidade_documento` preenchido com o slug; filtro de `evidencia`
  fica pendente com o marcador `<evidencia>` (a LLM instancia um por rotulo);
  requisito no proprio array vira `colecao`; folhas dinamicas fora de arrays que
  nao sao derivadas nem fixas entram como `livre`, opcionais. Enumeracao nos
  contratos publicados: construtoras 12 chaves (as mesmas dos layouts
  vigentes), bancos 39 modelos + 2 livres, ABECIP 5 colecoes + 7 livres.
- **Contrato** — `chaves_de_item.<path>.atributo_identidade` (opcional, so com
  origem `identidade_documento`) escolhe `periodo` no lugar da entidade; nenhum
  contrato publicado precisa dele. Projecao ganha
  `estrutura_schema_saida.paths_derivados` e `atributos_identidade`; o subesquema
  por unidade carrega `origem_das_chaves`, `atributos_identidade` e
  `paths_derivados`.
- **Identidade** — `context_loading._document_identity`: `entidade` = slug da
  conf (nunca o `entity_name` do manifesto, que a baseline0 mostrou nao ser
  confiavel), `entidade_nome` quando houver, `periodo` = `candidate.period_label`
  so quando publicado. Contrato que exija atributo ausente falha na enumeracao,
  antes da LLM.
- **Payload e mensagens** — `entradas_esperadas` + `identidade_documento` no
  payload de geracao (candidato e fragmento; cada unidade ve so as suas), no
  mesmo bloco `user` de `contrato_e_alvos`/`unidade_e_contrato`, logo apos
  `comum-contrato`. A selecao de artefatos nao recebe a lista.
- **Validador** — `_validate_candidate_matches_expected_entries`: refaz a
  enumeracao (nao confia no payload) e recusa chave que nao seja entrada
  esperada, dizendo a chave certa para o mesmo campo ou mandando remover
  (chave de item, derivacao, fixo). Correcao parcial mantem as chaves do layout
  base. Sem identidade no contexto a regra nao se aplica.
- **Prompts** — `comum-contrato` reescrito (explica `entradas_esperadas`,
  `papel_no_alvo`, `modo_array`, `filtros_pendentes`; mantem a instrucao antiga
  para payload sem a lista); `candidato-repair` e `unit-mapping-repair` ganham
  uma frase ("as chaves continuam sendo exatamente as da lista"). Os tres
  blocos precisam ser publicados com `sincronizar_prompts_langfuse.py
  --empurrar` antes do disparo (novas versoes; a v4 = v1 de `comum-contrato`
  fica no historico).
- **Harness** — `expected_entries_metrics` em `signature_evaluation.py`:
  `assinatura_f1_entradas_obrigatorias_cobertas` (maior), `_chaves_fora_das_esperadas`
  (menor), `_contexto_irmao_presente` (maior), `_filtro_valor_identidade_correto`
  (maior), com a identidade vinda do gabarito (`entidade` = slug, `identidade.periodo`);
  registradas no comparador. Podem ser recalculadas sobre as releases anteriores
  (`avaliar_assinatura_layout.py --release exp-prereq-fase0.1`) para ter a base.
- **Provas locais (2026-09-18)** — o candidato bom de construtoras com as 12
  chaves exatas passa; `[empresa=identidade_documento]` (Direcional, lote 7) e
  recusado nomeando `[empresa=cury]`; `dados[empresa=cury].empresa` (extras da
  MRV/Tenda) e recusado com "remova a chave"; fragmento de bancos com dois
  periodos instanciados (`valores[periodo=Mar/26]`, `valores[periodo=Jun/26]`)
  e aceito; colecao posicional no path do array continua recusada pela regra
  do campo terminal. Testes: `tests/unit/domain/test_target_enumeration.py`
  (25), `tests/unit/application/test_expected_entries_flow.py` (12), 4 casos
  novos em `test_signature_evaluation.py`; suite 130 -> 171 unit, ruff limpo.
- **Fora deste lote** — Plano&Plano (brutas x liquidas) e Itau (`chart002` x
  `chart004`) sao escolha de linha/artefato: Fase 3.2 e 3.1, nao Fase 1. Gate
  por obrigatorios (6.3/6.4) e resposta vazia como retry (7.3) seguem
  pendentes.

### Como rodar e comparar

1. `python scripts/sincronizar_prompts_langfuse.py --verificar` deve acusar
   `comum-contrato`, `candidato-repair` e `unit-mapping-repair` divergentes;
   `--empurrar` publica as tres versoes com o rotulo `production`.
2. `ATLAS_RELEASE=exp-fase1-entradas-esperadas docker compose up -d
   airflow-scheduler airflow-worker` e confirmar o rotulo no container.
3. Mesmos 10 documentos, criacao inicial forcada, com `caffeinate -i`; nenhuma
   outra DAG sob o rotulo.
4. `python scripts/avaliar_assinatura_layout.py --release exp-fase1-entradas-esperadas`
   e, se ainda nao existir, `--release exp-prereq-fase0.1` para os scores novos
   da base; depois `comparar_releases_langfuse.py --base exp-prereq-fase0.1
   --novo exp-fase1-entradas-esperadas` (Santander pelo `__r2`, pendencia 1 do
   lote 5).
5. Conferir `current.json` de cada entidade depois do veredito.

### Resultado do lote 8 (comparacao em 2026-09-18)

Rodada 14:53-15:25 UTC, codigo `325f923`, em fila (`max_active_runs=1`),
prompts `comum-contrato` v5, `candidato-repair` v3, `unit-mapping-repair` v2
(publicados com `--empurrar` antes do disparo; `--verificar` = 18 iguais).
Release limpa: 10 `atlas.fallback` + 9 revalidacoes, nenhuma outra DAG sob o
rotulo. Harness rodado uma vez (362 scores; e a primeira release com as
quatro metricas novas de F1, que por isso aparecem no comparador como
"ausente em uma das releases" e sao lidas pelo valor absoluto). Base:
`exp-prereq-fase0.1` — cujo rotulo esta poluido (32 traces: ABECIP manual,
Santander duas vezes e 14 `atlas.resolucao` de modo normal), entao os deltas
de `e2e_*`, `selecao_prefiltro_*` e `resolucao_campos_obrigatorios` do
comparador cru sao composicao, nao regressao; os numeros abaixo vem do
relatorio local por documento (Santander da base pelo `__r2`) e dos
`schema_saida_resolvido.json` de cada execucao.

Desfecho e2e identico: 9/10 publicados (Cyrela verdadeiro negativo nas duas).

**Alvos — o mecanismo da Fase 1 fez o que prometeu, por construcao:**

| metrica | papel | meta | base | novo | leitura |
| --- | --- | --- | --- | --- | --- |
| `assinatura_f1_chaves_fora_das_esperadas` | alvo | 0 | — | **0** em 10/10, nas duas etapas | nenhuma chave fora da lista fechada, nem na 1a tentativa |
| `assinatura_f1_filtro_valor_identidade_correto` | alvo | 1,0 | — | **1,0** em 8/8 construtoras | filtro de identidade sempre com o slug; o caso Direcional do lote 7 nao pode mais acontecer |
| `assinatura_f1_estrutura_valida` | alvo | 1,0 | 1,0 | **1,0** em 10/10 | mantido (ja era 1,0 na base) |
| `assinatura_f1_contexto_irmao_presente` | diag F1.3 | 1,0 | — | **1,0** em 10/10 | campo de contexto sempre acompanha o valor |
| `assinatura_f1_entradas_obrigatorias_cobertas@primeira_tentativa` | alvo | >= 0,98 | — | **0,871** | **nao atingido**: Itau 0,21 (2 respostas vazias no fragmento de monetarios, item 7.3) e Cyrela 0,5 (teto: metade das entradas nao existe no documento). Os outros 8: 1,0 |
| `assinatura_f1_entradas_obrigatorias_cobertas@final` | — | — | — | 0,950 | so Cyrela abaixo de 1,0 (teto) |
| `llm_acerto_1a_tentativa` | alvo | sobe | 0,85 (limpo) | **0,90** | Santander 0,5 -> 1,0, Cyrela 0 -> 0,5; Itau 1,0 -> 0,5 (transporte) |
| `llm_tentativas` / `fallback_tentativas_llm_total` | guarda | nao sobe | 1,18 / 3,0 | 1,17 / 2,8 | ok |

**Guardas — o comparador cru reprova tres; abertas por documento:**

| metrica | base | novo | rotulo | leitura |
| --- | --- | --- | --- | --- |
| `assinatura_f1_cobertura_obrigatorios` | 0,950 | 0,912 | **medicao + ambiente** | `@final` 0,950 = 0,950 (identico, documento a documento). A media caiu porque o comparador mistura etapas e `@primeira_tentativa` do Itau foi 0,25: duas respostas "Conteudo da LLM nao e JSON valido" no fragmento de monetarios, 4a rodada seguida com resposta vazia no Itau (item 7.3). Reparo recuperou tudo |
| `assinatura_f3_arquivo_origem_correto` | 0,770 | 0,733 | **real (Plano&Plano), fora da Fase 1** | unico documento que mudou: Plano&Plano 0,33 -> 0. Vendas ancoradas em "Vendas Liquidas 100% (Unid.)" (3.105 / 3.136 / 3.351) em vez de "Vendas Contratadas Brutas (Unidades)" (3.570 / 3.536 / 3.601 = base = gabarito). E a mesma troca de linha do lote 7 (2 de 4 rodadas): escolha semantica da LLM entre dois rotulos, item 3.2. Lancamentos identicos a base. Parte do 0 e medicao: o gabarito guarda `empresa=Plano&Plano` e o candidato agora usa o slug (mesmo artefato do EZTEC) |
| `e2e_apto_para_bronze` / `e2e_sucesso` | 0,969 | 0,947 | **medicao** | 14 traces `atlas.resolucao` de modo normal inflam a base; limpo e 18/19 nas duas (Cyrela) |
| `resolucao_cobertura_obrigatorios` | 1,0 | 1,0 | ok | |
| `assinatura_f0_selecao_revocacao` | 1,0 | 1,0 | ok | precisao 0,813 = 0,813 documento a documento |
| construtoras: valores resolvidos | — | — | **7/8 identicos** | cury, eztc3, direcional, tenda, pacaembu, mrv byte a byte; Cyrela sem valores nas duas; Plano&Plano acima |
| `e2e_tokens_llm` (orcamento +10 %) | 31,9k (limpo) | 33,5k (+5 %) | ok | sem o Itau (56k -> 86k, 2 vazias + 1 reparo de selecao): 28,1k -> 27,7k. A lista `entradas_esperadas` custa nada mensuravel; EZTEC +26 % (25,6k -> 32,1k) sem reparo, a olhar |
| `e2e_duracao_segundos` | 109 | 154 | ambiente | provedor; chamadas cairam |

Bancos, por `(indicador, periodo)`:

- **Santander**: 5 monetarios identicos (714.769 / 15.341 / 16.058 / 718 /
  3.014) e `inadimplencia_90_dias` Jun/26 = 3,3 identico; perdeu os 4
  periodos historicos que o `__r2` da base tinha. Igual ao run original da
  base: 1a resposta aceita com 1 periodo. n = 4 agora no padrao "resultado
  completo so quando a 1a resposta e rejeitada" (item 3.6: o contrato so
  exige o periodo de referencia). Variancia, nao Fase 1.
- **Itau**: 5 monetarios identicos; `inadimplencia_90_dias` jun/26 = 1,9
  identico (= gabarito, `chart004`; nao repetiu o `chart002` do lote 7) e
  **+8 periodos historicos** (jun/24..mar/26) — a LLM instanciou uma chave por
  rotulo lido, que e o que o marcador `<evidencia>` da Fase 1 permite. Perdeu
  os opcionais `capital_principal` (12,3) e ROE (24,5): a selecao de
  percentuais foi rejeitada na 1a tentativa por ancoras nao literais
  ("ROE recorrente gerencial¹", "Capital principal (CET I)" — nota de rodape e
  parenteses) e o reparo deixou `table001` de fora. Mecanismo pre-existente
  da Fase 0 (ancora literal), nao Fase 1; `cobertura_opcionais` 1,0 -> 0,5.

**Confirmacao por `__r2` (18/09, 17:04-17:08 UTC).** Redisparo so de
Plano&Plano e Santander, mesmo rotulo `exp-fase1-entradas-esperadas`, mesmo
`document_id`/`execution_id`. Harness rodado so nessas duas traces (script
avulso, sem tocar nos scores dos outros 9 documentos ja gravados; relatorio em
`eval/relatorios/exp-fase1-entradas-esperadas__r2.json`). Valores resolvidos
(`schema_saida_resolvido.json`), por `(indicador, periodo)`:

- **Plano&Plano**: vendas voltaram a **3.570 / 3.536 / 3.601** — identico a
  base e ao gabarito. A troca para "Vendas Liquidas" no run original era
  variancia pura da LLM (mesma ambiguidade do lote 7), nao uma regressao
  causada pela Fase 1. Lancamentos ja eram identicos. **8/8 construtoras agora
  byte a byte iguais a base.**
- **Santander**: os 5 monetarios e os 5 periodos de `inadimplencia_90_dias`
  (Dez/25, Jun/25, Jun/26, Mar/26, Set/25 = 3,1/2,6/3,3/3,3/2,8) saem
  **identicos ao `__r2` da base**. A perda dos 4 periodos historicos no run
  original tambem era variancia (1a resposta aceita sem reparo), nao efeito da
  Fase 1.

**Veredito: aprovada.** As tres invariantes da Fase 1 seguem 100 % em 10/10;
com os `__r2`, **0 regressoes reais restam** — a unica candidata (Plano&Plano)
se confirmou como variancia, exatamente como a regua previa. Custo dentro do
orcamento. `exp-fase1-entradas-esperadas` passa a ser a base de referencia
para o proximo lote.

Ponteiros apos o `__r2`: a DAG 3 publica uma versao nova sempre que a
revalidacao aprova, entao os proprios runs `__r2` ja sobrescreveram os
ponteiros de v1.6.0 para **v1.7.0** — conferido em `current.json`, valores
identicos a base. **Plano&Plano e Santander nao precisam de rollback**; ja
estao corretos. Cury, eztc3, direcional, tenda, pacaembu e mrv seguem em
v1.6.0 (identicos a base em valor). **Itau em v1.6.0** com +8 periodos
historicos e -2 opcionais: **decisao do usuario em 18/09 — manter**. Ganho
liquido positivo (8 periodos historicos, `<evidencia>` funcionando como
projetado, e acertou `chart004`) contra 2 campos opcionais (nao obrigatorios)
perdidos por um bug pre-existente da Fase 0 (ancora literal, pendencia 4),
nao por efeito da Fase 1. Reverter nao corrigiria o bug, so esconderia o
sintoma neste documento; a versao anterior fica no MinIO como evidencia, entao
a decisao e reversivel se a pendencia 4 nao for resolvida logo.

Pendencias que o lote abriu ou manteve:

1. Gabaritos EZTEC e Plano&Plano: filtro `empresa` com o slug (o candidato
   agora usa sempre o slug, por decisao da Fase 1); Plano&Plano tambem
   seletores por papel. Depois regravar `assinatura_*` das bases.
2. Comparador: filtrar por `name` (so `atlas.fallback` + revalidacoes),
   preferir `__r2`, separar `@primeira_tentativa` de `@final`.
3. Itau: resposta vazia como retry de transporte (item 7.3) — 4 rodadas.
4. Ancora literal da selecao (Fase 0): rotulo com nota de rodape/parenteses
   reprova a escolha certa e o reparo perde o artefato.
5. ~~Itau: decidir se o ponteiro v1.6.0 fica~~ — decidido em 18/09: fica
   (ganho liquido positivo; ver acima).
6. ~~EZTEC: +26 % de tokens sem reparo, causa nao investigada.~~ — investigado
   em 18/09, comparando `reasoning_content` (persistido em `output` da
   observation `fallback.layout_signature_candidato` no Langfuse **e** em
   `resposta_llm_layout_signature_candidato.json` no MinIO, nas duas
   releases). `mapeamento_canonico` final tem o mesmo numero de chaves (10)
   nas duas rodadas — nao e a lista `entradas_esperadas` inflando por chave
   extra. Dois efeitos opostos: (a) a duvida sobre o valor do filtro
   `empresa` sumiu (base gastava ~25 linhas de reasoning inferindo a empresa
   a partir do `execution_id`, ja que a identidade nao vinha no payload; a
   Fase 1 elimina isso ao preencher `identidade_documento` por codigo); (b)
   mas surgiu uma checagem de conformidade nova, mais cara: o modelo lê e
   reaplica em voz alta a regra "nao omita entrada obrigatorio=true / pode
   omitir obrigatorio=false sem evidencia" pelo menos 6 vezes ao longo do
   reasoning, contra cada uma das entradas opcionais. O consumo dominante nas
   duas releases (60-90 linhas) segue sendo decidir de qual tabela tirar o
   cabeçalho de período quando a tabela do valor nao tem cabeçalho de
   período proprio — territorio de F2/3.2, que a Fase 1 nao toca. Efeito
   liquido: o ganho (a) e menor que o custo novo (b), resultando em +5k
   tokens de saida. **Aponta para acelerar o incremento 4** (chamada de
   ancoragem plana): quando o codigo monta as chaves e a LLM so responde
   ancoragens, essa checagem de conformidade deixa de existir porque a LLM
   nao escreve mais chave nenhuma. Correcao tentada em 18/09
   (`exp-declaracao-explicita-opcional`, regra fechada em vez de condicional)
   **piorou o problema e foi revertida no mesmo dia** — ver secao dedicada
   abaixo. Pendencia continua aberta; caminho agora e o incremento 4 ou
   ajuste de orcamento, nao mais reformular a declaracao de ausencia em
   texto.
7. Item 3.2 (ancoragem de linha por sinonimo): proximo lote — e o unico jeito
   de a escolha Plano&Plano deixar de ser variancia e passar a ser garantida.

### Ultimo commit de cada release

| release | ultimo commit | estado |
| --- | --- | --- |
| `baseline0` | `1c67bf2` — "feat: agora modelos retornam resoning para facilitar debug de execucoes" | rodada e comparada |
| `exp-prereq-fase0` | `f41cbff` — "feat: pre-requisitos + fase 0 (pre-filtro de evidencia) da assinatura de layout" | rodada e comparada (Lote 4) |
| `exp-prereq-fase0.1` | `3b9c5f5` — "feat: pre-filtro de evidencia le o artefato inteiro quando o resumo nao decide" (item 5.3; fecha os tres itens do lote 5) | rodada e comparada em 17/09, `__r2` do Santander em 18/09: aprovada com ressalva; base do lote 6 |
| `exp-colecao-fragmento` | `2879aba` — colecao por evidencia aceita sem reparo (M1-M5) | rodada e comparada em 18/09: **reprovada** (Santander publicou valores errados nos monetarios); base segue `exp-prereq-fase0.1` |
| `exp-colecao-chave-coluna` | `15668c1` — colecao so com a chave numa coluna; gate por obrigatorios (C1-C3) | rodada e comparada em 18/09: **reprovada** (alvo atingido em bancos; Direcional, Plano&Plano e Itau trocaram de linha/artefato); base segue `exp-prereq-fase0.1` |
| (reversao) | `8338a97` — reverte `15668c1` e `2879aba`; prompts v4 = v1; ponteiros na publicacao da fase0.1 | codigo, prompts e layouts vigentes = `exp-prereq-fase0.1`; `ATLAS_RELEASE=base-fase0.1-revertido` |
| `exp-fase1-entradas-esperadas` | `325f923` — Fase 1 do plano (entradas-alvo enumeradas pelo codigo, validador chave a chave) | rodada e comparada em 18/09; confirmada por `__r2` (Plano&Plano e Santander) tambem em 18/09: invariantes da Fase 1 100 % em 10/10, 0 regressoes reais. **Aprovada; passa a ser a base de referencia** |
| `exp-declaracao-explicita-opcional` | nao commitado (revertido) | rodada em 18/09, comparada contra `exp-fase1-entradas-esperadas`: **reprovada e revertida no mesmo dia** — piorou o problema que tentava resolver. Ver secao abaixo |
| `exp-gate-e-ancoragem-linha` | `ff68638` — gate por obrigatorios (reimplementa C3 do lote 7) + ancoragem de linha por sinonimo (item 3.2) + gabarito EZTEC/Plano&Plano + comparador prefere `__r2` | rodada e comparada em 18/09: **aprovada** — `assinatura_f3_rotulo_linha_correto` 0,667 -> 0,889, nenhuma guarda regrediu. Passa a ser a base de referencia. *Correcao (19/09): a atribuicao "Plano&Plano fecha a variancia por codigo" estava errada — o mecanismo nunca rodou nesta release (mesmo bug de desembrulho do lote 10); o acerto foi da LLM lendo o sinonimo do contrato. Ver nota no resultado do lote 9* |
| `exp-fase2-estrutura-tabela` | `ea028e6` (codigo da Fase 2: `c0bcae8`) | rodada em 18/09 (lote 10; base `exp-gate-e-ancoragem-linha`): **bloqueada por bug de integracao** — `loaded_artifacts` real vem embrulhado em `{object_key, formato, sample}` e `analyze_tables`/`attach_resolved_row_anchors`/`_table_scope` leem `rows` no nivel errado; mecanismo nunca ativou em nenhum dos 10 documentos, 0 metricas `assinatura_f2_*` gravadas. Mesmo bug ja existia em `ff68638` (lote 9) — reabre a atribuicao de causa do item 3.2 (ver pendencia 3 do lote 10) |
| `exp-fase2-bugfix-desembrulho` | `741806a` — corrige o desembrulho de `loaded_artifacts` nos 3 pontos afetados | rodada e comparada em 19/09 (base `exp-gate-e-ancoragem-linha`): **reprovada** — `assinatura_f2_*` bateram a meta pela primeira vez (mecanismo confirmado ativo em producao), mas o item 3.2 forcou uma ancora errada em `itau` (`resolve_row_anchor` nao escopa por tabela/secao nem valida celula numerica) e derrubou 2 guardas (`assinatura_f3_arquivo_origem_correto`, `e2e_apto_para_bronze`). Ver resultado detalhado no lote 10 |
| `exp-fase2-ancoragem-numerica` | `37a5d26` — exige celula numerica na linha candidata de `resolve_row_anchor` | rodada e comparada em 19/09 (base `exp-gate-e-ancoragem-linha`): **reprovada** — `itau` confirmado corrigido, mas achado novo em `eztc3`/`direcional`: ambiguidade de grupo de metricas/entidade dentro da mesma tabela, gap ja mapeado como item 2.4 (nao construido). `cyre3` teve variancia de LLM nao relacionada. Ver resultado detalhado no lote 10 |
| `exp-fase2-item24-escopo` | `a5eb677` — item 2.4: escopo de `resolve_row_anchor` por grupo de metrica (`classify_table_metric_group`) e por entidade do documento (`_entity_child_row`) | codigo aprovado e commitado em 19/09; rerun do lote 10 revelou que o voto de vocabulario nao classificava a tabela real do `eztc3` (ver lote 11) |
| `exp-fase2-item24-titulo` | `079b7ad` — corrige `classify_table_metric_group` para decidir pelo `name`/titulo da tabela antes do voto de rotulos | rodada e comparada em 19/09 (base `exp-gate-e-ancoragem-linha`, lote de 10): **eztc3 e direcional confirmados corretos (1,0/1,0/1,0) via leitura direta do MinIO**; comparador cru **REPROVADO** por regressoes nao relacionadas (santander, pre-existente desde `exp-fase2-ancoragem-numerica`; itau, variancia de LLM confirmada por rerun limpo). Ver lote 11 |
| `exp-item32b-sinonimo-por-valor` | `9d9b7b1` — item 3.2b: sinonimos de entidade com varios valores de dominio (`escopo_periodo`, `recorte`, `escala`) passam a ser um dict valor->rotulos, escopado por valor; contrato bancos v2.3.0; score de producao `resolucao_linha_por_sinonimo` | rodada e comparada em 20/09 (santander + itau, lote parcial): comparador cru REPROVADO, mas a causa (Itau escolheu `chart002` em vez de `chart004` para inadimplencia) e alheia ao fix — item 3.1 (L), ja documentado desde o lote 7. Mecanismo nao ativou em nenhuma das duas execucoes (`resolucao_linha_por_sinonimo=0`); correcao provada pelos testes unitarios. **Aprovado com ressalva: cenario original nao re-exercitado em producao**. Ver lote 12 |
| `exp-abecip-docling-antigo` / `exp-abecip-docling-novo` | `9175e34` (metrica e gabarito em `cd7b4ab`); sem mudanca de codigo de fallback: a variavel e a extracao (Docling do PR #18) | rodadas e comparadas em 21/10 sobre ABECIP maio/2026: comparador **REPROVADO** pela guarda nova `assinatura_resolvido_observacoes_corretas` (0,918 -> 0,639); producao inalterada (`e2e_apto_para_bronze` 1 nas duas). Causa real e mecanica: o fallback nao gera `linhas_de_tabelas`. Ver lote 13 |
| `exp-fallback-linhas-de-tabelas` | `9277545` — `linhas_de_tabelas` no modelo, validador e prompts do fallback (3 blocos: `comum-contrato` v9, `unit-mapping-estrutura` v3, `unit-mapping-artefatos` v3) + metricas `selecao_tabelas_*` | rodada e comparada em 21/10: **aprovada pelo usuario**, com uma ressalva aberta (Itau). Alvo atingido na ABECIP (`assinatura_resolvido_observacoes_corretas` 0,639 -> **0,951**). Guarda em 7 documentos: as 5 construtoras principais (Cury, Direcional, Plano&Plano, Pacaembu, Tenda) e o Santander identicos a base em guardas e valores resolvidos; so o Itau nao publicou (resposta cortada no teto de tokens, 8 de 8 tentativas, pendencia ja registrada), sem controle que descarte o prompt. Cyrela, EZTEC e MRV nao medidas. Ver lote 14 |
| `exp-docling-titulo-nota` | `d4459ce` (fallback do lote 16, `d8625ed`); a variavel e a extracao (PR #19, `0592726`) | rodada em 03/11 sobre ABECIP 2025-10 contra controle com a extracao antiga (`exp-faixas-rotulos-2__...__2025-10__r2`): **aprovada** — a `table004` entra na selecao e a serie mensal sai dela (alertas de coluna 2 -> 0), guardas iguais. Ver lote 17 |

## Experimento revertido: declaracao explicita de ausencia opcional (`exp-declaracao-explicita-opcional`, 2026-09-18)

Motivacao: a pendencia 6 (EZTEC, +26 % de tokens) apontou uma causa concreta
no `reasoning_content` — a LLM reaplica em voz alta a regra condicional
"nao omita obrigatorio=true / pode omitir obrigatorio=false sem evidencia"
contra cada entrada opcional, repetidas vezes ao longo do reasoning. Pedido do
usuario: nao deixar a LLM "decidindo etapas" — trocar a regra condicional por
uma tarefa fechada de passo unico, sem ramificacao para decidir.

O que mudou: prompt `comum-contrato` v5→v6 (toda `entrada_esperada` tem
resposta, mapeada ou declarada em `campos_nao_mapeados`, obrigatoria ou nao,
nunca omitida em silencio) + `candidate_validation.py` (validador passa a
aceitar declaracao de ausencia para entrada opcional, antes rejeitada como
erro) + 2 testes novos. Suite 171→173, lint limpo. Codigo nao commitado
(experimento).

Resultado medido (lote identico ao 8, mesmos 10 documentos, Docker recriado
do zero antes do disparo):

- **EZTEC** (caso que motivou a mudanca): `reasoning_content` do candidato
  cresceu em vez de encolher — 24.804 chars/9.074 tokens de saida na base
  original, 28.318/10.309 no lote 8, **42.347/14.252 nesta release**. A
  hipotese (tarefa fechada = menos reasoning) foi falseada: declarar uma
  ausencia formalmente (path + seletores + motivo + artefatos verificados)
  custa mais texto do que simplesmente omitir a chave, e ha muitas entradas
  opcionais sem evidencia justamente nos documentos que ja pressionavam o
  teto de tokens.
- **Itau, `indicadores_monetarios`**: no lote 8 essa unidade teve 2 erros de
  `finish_reason: "length"` (`completion_tokens=15000`, batendo em
  `FALLBACK_LLM_FRAGMENT_MAX_TOKENS`) seguidos de 1 sucesso. Nesta release,
  **4 erros seguidos, 0 sucessos** — todas com o mesmo `finish_reason:
  "length"` em `completion_tokens=15000`. A task `gerar_layout_candidato_llm`
  do Airflow terminou `failed` (659,8 s), com `persistir_layout_candidato`,
  `montar_conf_revalidacao_dag2`, `revalidar_candidato_dag2`,
  `avaliar_revalidacao_candidato`, `publicar_nova_versao_layout` e
  `registrar_planejamento` todos `upstream_failed` — nenhum candidato foi
  produzido. O `dag_run` aparecia como `success` porque a task-folha
  `observar_execucao_fallback` roda sempre; o estado real so aparece em
  `taskInstances`, nao em `dagRuns/<id>` (achado separado, documentado aqui
  porque quase mascarou a regressao). O `raw_response` cresceu a cada
  tentativa de correcao (15.904 → 20.616 → 26.229 → 28.474 chars): o loop de
  correcao estava compondo, nao convergindo. `current.json` do Itau nao foi
  tocado (permanece v1.6.0, do lote 8) — o run apenas falhou, sem efeito
  colateral no ponteiro publicado.

Veredito: **revertido no mesmo dia (18/09)**, antes de completar a leitura
dos outros 8 documentos — a regressao no caso motivador (Itau) e a piora
mensuravel no proprio EZTEC ja eram suficientes. O diagnostico da pendencia 6
continua valido (a checagem condicional realmente infla o reasoning); o
mecanismo de correcao proposto e que estava errado — tornar a declaracao de
ausencia mais pesada (com motivo e artefatos verificados) trocou uma
ramificacao de decisao por uma redacao mais longa, piorando exatamente os
documentos que ja estavam no limite do orcamento de tokens por fragmento.
Fica registrado como aprendizado: a correcao real desse problema pertence ao
incremento 4 (chamada de ancoragem plana, onde o codigo monta as chaves e a
LLM so responde ancoragens curtas) ou a um ajuste de orcamento
(`FALLBACK_LLM_FRAGMENT_MAX_TOKENS`), nao a uma reformulacao de como a
ausencia e declarada em texto livre.

O que foi revertido, e como:

| item | estado antes (durante o experimento) | estado depois (revertido) | como |
| --- | --- | --- | --- |
| `candidate_prompts.py`, `candidate_validation.py`, `test_expected_entries_flow.py` | editados, uncommitted | identicos ao commit `325f923` | `git checkout -- <3 arquivos>` (nao havia commit do experimento a reverter) |
| prompt `atlas/fallback/blocos/comum-contrato` no Langfuse | v6 em `production` | **v5 em `production`** (label movido de volta; v6 permanece no historico, so com `latest`) | `updatePromptLabels` (MCP Langfuse) |
| `ATLAS_RELEASE` | `exp-declaracao-explicita-opcional` | `exp-fase1-entradas-esperadas` | edicao de `.env` (recriar containers antes do proximo disparo) |
| `layouts/<dominio>/<entidade>/current.json` | — | inalterado em todas as entidades (nenhum run desta release publicou candidato aprovado) | nada a fazer |
| scores no Langfuse | — | mantidos (`exp-declaracao-explicita-opcional` segue consultavel como evidencia do experimento fracassado) | nada apagado |

Base de referencia continua **`exp-fase1-entradas-esperadas`** (lote 8,
aprovada e confirmada por `__r2`). Nenhuma nova execucao foi disparada nesta
reversao.

## Lote 9: gate por obrigatorios + ancoragem de linha por sinonimo (`exp-gate-e-ancoragem-linha`)

Quatro pendencias do lote 8 fechadas juntas em 18/09, commit `ff68638`. Duas
sao dados/tooling, sem efeito no pipeline (nao mudam o que a DAG 3 gera, so
como ele e medido); duas sao mudanca real de comportamento — juntas porque
cada uma e pequena e independente, nao porque testam a mesma hipotese. Base
de comparacao: `exp-fase1-entradas-esperadas` (lote 8).

| item | o que muda | pipeline? |
| --- | --- | --- |
| 7 — gabarito EZTEC/Plano&Plano | `eval/gabaritos/9661cd07….json` e `fd5cc611….json`: `empresa` passa do nome de exibicao (`EZTEC`, `Plano&Plano`) para o slug (`eztc3`, `plano-plano`); Plano&Plano tambem troca seletor literal `periodo` por `papel_periodo` | nao — so corrige o gabarito contra o qual o harness pontua |
| 8 — gate por obrigatorios | reimplementa o C3 do lote 7 (`candidate_lifecycle.evaluate_revalidation_result`): alem de `compativel`, a auditoria da revalidacao nao pode ter campo `obrigatorio` sem `resolvido` (`OBRIGATORIOS_NAO_RESOLVIDOS_NA_REVALIDACAO`); auditoria ausente vira alerta, nao bloqueio. So a logica isolada do C3 — as mudancas de colecao (C1/C2) que causaram a reprovacao do lote 7 nao voltam | sim — muda quando a DAG 3 publica |
| 9 — ancoragem de linha por sinonimo (item 3.2) | novo `domain/fallback/row_anchoring.py`: quando o sinonimo do indicador (ja existente no contrato) casa uma unica linha entre as tabelas carregadas para a unidade, o codigo anexa `ancoragem_resolvida` (arquivo + rotulo + indice) a entrada em `entradas_esperadas` — a LLM copia em vez de escolher. Sem match unico, nada muda (residuo continua com a LLM). Validador reforca de forma independente (recalcula, nao confia no payload): candidato que usa uma linha diferente da resolvida e recusado nomeando a linha certa. Contrato `construtoras v1.9.0 -> v1.9.1`: sinonimo `"vendas contratadas brutas"` no indicador `vendas.numero_de_unidades`, que desambigua de `"Vendas Liquidas 100%"` na mesma tabela — o caso concreto do Plano&Plano (lotes 5-8, sempre variancia entre as duas linhas) | sim — muda o payload e pode recusar candidato |
| 10 — comparador prefere `__r2` e ignora resolucao normal | `scripts/comparar_releases_langfuse.py`: `traces_por_release` descarta traces `atlas.resolucao` sem `metadata.modo_execucao == "revalidacao_layout_candidato"` (nao entram mais runs manuais de DAG 2 sob o rotulo errado); `_preferir_r2` deduplica, por release, documentos com run original + `__r2` (mesma chave de pareamento), mantendo so o `__r2` | nao — so consertar a leitura, "N traces" do resumo passa a ser confiavel |

Hipotese declarada antes de rodar: o gate (8) fecha o buraco que deixou a
v1.4.0 errada do Santander virar `current.json` no lote 6, sem reabrir nenhum
caso que hoje publica corretamente (nenhum dos 10 documentos do lote 8 tinha
obrigatorio nao resolvido). A ancoragem por sinonimo (9) fecha a variancia do
Plano&Plano (a mesma pergunta, `__r2` diferente, respostas diferentes desde
o lote 5) sem tocar o resto do payload — as outras 7 construtoras e os 2
bancos nao tem indicador com sinonimo especifico o bastante para disparar o
mecanismo, entao devem sair identicos a base.

| metrica | papel | meta |
| --- | --- | --- |
| Plano&Plano, `balancos_das_empresas.vendas.dados[...].valores[...].valor` | alvo | os 3 periodos (3.601/3.536/3.570) identicos entre duas rodadas quaisquer (fecha a variancia, nao so reproduz o gabarito) |
| `revalidacao_gate_efetivo` | alvo/guarda (ja fixa no comparador) | passa a existir com valor real (antes nao era emitida) |
| `assinatura_f1_*` (Fase 1) | guarda | continuam 100 % — nada em F1 foi tocado |
| `resolucao_cobertura_obrigatorios`, `e2e_apto_para_bronze` | guarda | sem regressao; o gate so bloqueia candidato que ja estava incompleto |
| valores resolvidos das outras 9 entidades | guarda | identicos a base (lote 8) — nenhuma mudou de indicador com sinonimo novo |
| `e2e_tokens_llm` | custo | sem alta relevante — o payload ganha no maximo um campo pequeno (`ancoragem_resolvida`) por entrada resolvida |

Testes: `tests/unit/domain/test_row_anchoring.py` (9 casos, o resolvedor
isolado), `tests/unit/application/test_row_anchoring_flow.py` (4, o fluxo
completo incluindo o caso Plano&Plano brutas/liquidas),
`tests/unit/application/test_revalidation_gate.py` (3, restaurados do lote 7).
Suite 183 -> 187 (contando tambem os 4 do lote anterior ja revertido), ruff
limpo.

**Pendencia aberta desde ja**: a metrica `rotulo_resolvido_por_sinonimo`
prevista no incremento 5 do roteiro (fracao de linhas resolvidas por codigo,
diagnostico) nao foi instrumentada nesta release — o mecanismo funciona e e
validado (testes cobrem o caso real), mas nao ha score dedicado no Langfuse
para medir a cobertura em producao; por ora a leitura e pelo relatorio local
(valores resolvidos por documento) e pela ausencia de erro do gate/validador.
Fica para uma release futura se a cobertura precisar ser medida com mais
precisao do que "regrediu ou nao regrediu".

### Resultado do lote 9 (comparacao em 18/09)

Rodada 21:49-21:54 UTC, codigo `e60bd1d`, prompt `comum-contrato` v7 (unica
divergencia; `--verificar` deu 0 depois de publicar). Release limpa: os
mesmos 10 documentos, `caffeinate` ativo. Harness rodado uma vez (362
scores). Base: `exp-fase1-entradas-esperadas` (lote 8). Comparador limpo
pela primeira vez com o filtro do item 10: **10 traces `atlas.fallback` de
cada lado, pareamento por 10 execucoes em comum** — nenhuma poluicao de
`atlas.resolucao` normal nem duplicata de `__r2`, "leitura limpa" deixa de
ser um passo manual para este par de releases.

**Veredito: aprovada.** Nenhuma guarda regrediu; 15 metricas melhoraram,
1 mudou fora de guarda (ruido).

| metrica | papel | base | novo | leitura |
| --- | --- | --- | --- | --- |
| `assinatura_f3_rotulo_linha_correto` (alvo, item 9) | alvo | 0,667 | **0,889** | atingido — unico documento errado agora e MRV (marca x consolidado, item 2.4, pendencia pre-existente e sem relacao com este lote) |
| `assinatura_f3_arquivo_origem_correto` | — | 0,778 | **1,000** | efeito colateral do item 9: quando a linha resolve por sinonimo, o arquivo tambem resolve junto |
| `assinatura_f3_indice_coluna_correto` | — | 0,778 | **1,000** | mesmo efeito colateral |
| `assinatura_f3_ausencia_falso_negativo` | — | 1,222 | **0,000** | efeito do item 7 (gabarito EZTEC/Plano&Plano corrigido para o slug); as pontuacoes antigas contra o gabarito desatualizado geravam falso negativo |
| `assinatura_f1_cobertura_obrigatorios` / `entradas_obrigatorias_cobertas` | guarda | 0,912 / 0,911 | **0,950 / 0,950** | mesmo efeito do item 7: o gabarito velho penalizava EZTEC/Plano&Plano por comparar contra `empresa=EZTEC`/`Plano&Plano` em vez do slug |
| `assinatura_f0_selecao_artefatos_por_requisito` | — | 2,083 | 2,125 | **unica regressao, fora de guarda** (+0,042; um documento com 1 candidato a mais na selecao) — ruido, nao rastreado a nenhuma das quatro mudancas |
| `e2e_tokens_llm` / `fallback_tokens_total` | custo | 33.419 | **31.638** (-5 %) | melhorou; `ancoragem_resolvida` custa pouco e reduz retrabalho |
| `e2e_duracao_segundos` | custo | 147 | **79** (-46 %) | melhorou (ambiente + menos tentativas) |
| `llm_tentativas` / `llm_acerto_1a_tentativa` | — | 1,167 / 0,875 | **1,083 / 0,917** | melhorou |
| `resolucao_cobertura_obrigatorios`, `e2e_apto_para_bronze` | guarda | 1,000 / 0,900 | 1,000 / 0,900 | estaveis |
| `assinatura_f1_chaves_fora_das_esperadas`, `estrutura_valida`, `filtro_valor_identidade_correto` | guarda (Fase 1) | 0 / 1,0 / 1,0 | 0 / 1,0 / 1,0 | estaveis — Fase 1 intocada |

Confirmacoes diretas no MinIO (protocolo "leitura limpa"):

- **Plano&Plano — o caso concreto do item 9.** `schema_saida_resolvido.json`
  traz vendas 2T25=3.570, 1T26=3.536, 2T26=3.601 — exatamente o gabarito, e
  agora **garantido por codigo**, nao por sorte de LLM (o sinonimo `"vendas
  contratadas brutas"` do contrato v1.9.1 casou uma unica linha entre as
  candidatas). Fecha a variancia que persistia desde o lote 5.

  > **Correcao (registrada no lote 10, confirmada no reprocessamento pos-fix
  > de 19/09 — ver secao abaixo):** essa afirmacao estava errada. O bug de
  > desembrulho de `loaded_artifacts` (`.get("rows")` no nivel errado) ja
  > existia neste commit; `attach_resolved_row_anchors` nunca recebeu uma
  > tabela com `rows` de verdade e nunca anexou `ancoragem_resolvida` a
  > nenhuma entrada, em nenhum documento desta release. O valor do
  > Plano&Plano bateu o gabarito porque a LLM leu o sinonimo diretamente do
  > texto do contrato e escolheu certo sozinha — nao por enforcement de
  > codigo. O veredito "aprovada" nao muda (nenhum valor errado foi
  > publicado), mas a causa era outra. Depois do fix (commit `741806a`), o
  > mecanismo passou a rodar de fato — e revelou uma falha de escopo
  > propria (ver `itau` no reprocessamento abaixo), entao "garantido por
  > codigo" segue nao sendo uma descricao segura ate essa falha ser
  > corrigida e reconfirmada.
- **Gate (item 8) — rodou, nao bloqueou nada.** `resultado_revalidacao_candidato.json`
  dos 9 documentos publicados: `aprovado_para_publicacao=true`,
  `obrigatorios_nao_resolvidos=[]` em todos. Confirma a hipotese declarada
  antes de rodar: o gate existe agora, mas nenhum dos 10 documentos do lote
  8 tinha obrigatorio sem valor — nao havia nada para ele bloquear nesta
  rodada.
- **Cyrela — falha esperada, nao regressao.** `gerar_layout_candidato_llm`
  falhou de proposito (`UnmappedRequiredFieldsError`: "Não há evidência de
  número de unidades vendidas na tabela; a tabela apresenta apenas valores
  monetarios de vendas (VGV)"), mesmo verdadeiro negativo de todos os lotes
  anteriores. O `dag_run` aparece `success` (a task-folha sempre roda);
  confirmado por `taskInstances` que so essa task e as dependentes dela
  falharam, nada relacionado ao gate ou a ancoragem de linha.
- **Ponteiros**: todos os 9 documentos publicados receberam uma versao nova
  de `current.json` (a DAG publica sempre que a revalidacao aprova); nenhum
  rollback necessario — todos os valores conferem com a base ou com o
  gabarito corrigido.

Pendencias abertas ou mantidas:

1. `rotulo_resolvido_por_sinonimo` (diagnostico do incremento 5) segue sem
   score dedicado — ver nota acima.
2. MRV: `rotulo_linha` errado (marca "MRV" vs. consolidado "TOTAL
   INCORPORACAO") segue `revisao_pendente`; fora do alcance do item 9 (e
   ambiguidade de entidade, nao de indicador).
3. Item 6.3 (regras minimas de deteccao de mudanca no contrato) segue
   pendente; o gate do item 8 cobre so a parte de "obrigatorio sem valor",
   nao substitui `regras_deteccao_mudanca`.
4. Proximo lote candidato: incremento 4 (chamada de ancoragem plana, tira a
   montagem de chaves da resposta da LLM) ou instrumentar
   `rotulo_resolvido_por_sinonimo` se a cobertura do item 9 precisar ser
   medida com precisao antes de estender o mecanismo a bancos.

`exp-gate-e-ancoragem-linha` passa a ser a **base de referencia**.

## Lote 10: Fase 2 — estrutura da tabela e papel por coluna pelo contrato (`exp-fase2-estrutura-tabela`)

Fase 2 do plano da assinatura (itens 2.1-2.4 + o 3.3 que decorre dela),
construida sobre o formato de resposta atual — o mesmo caminho do item 3.2 no
lote 9: o codigo resolve, a LLM copia, o validador recalcula e recusa o que
divergir. Base de comparacao: `exp-gate-e-ancoragem-linha` (lote 9),
contratos construtoras v1.9.1 e bancos v2.2.0, **sem mudanca de contrato**.

Origem: o consumo dominante de reasoning nas duas ultimas releases (pendencia
6 do lote 8, 60-90 linhas por documento) e decidir de qual coluna tirar o
periodo de cada papel — uma decisao que o contrato de construtoras ja declara
por inteiro (`papeis.papel_periodo.*.derivacao`: referencia = identidade do
documento, anterior(1), mesmo periodo do ano anterior) e que a LLM refaz a
cada rodada lendo cabecalhos como "2T26", "1T26 (b)" e "2T26 UDM*".

| item | o que muda | pipeline? |
| --- | --- | --- |
| 2.1 / 2.2 — estrutura da tabela | novo `domain/fallback/table_structure.py`: `read_table_structure` le `schema`+`rows` do artefato do Docling e devolve `TableStructure` (coluna de rotulo = primeira coluna textual; cabecalho = `schema` quando legivel, senao a primeira linha textual e promovida; rotulos de linha e cabecalhos normalizados; `cabecalho_lido=False` quando nada decide, nunca adivinhado) | sim — entra no payload como `estrutura_tabelas` (uma entrada por tabela carregada) |
| 2.3 — papel por coluna, camada (a) | novo `domain/contracts/period_grammar.py` (interpretador generico: `1T26`, `1T2026`, `2026-Q1`, `Q1 2026`, `mar/26`, `03/2026`, `1S26`, `2025`; notas de rodape `(a)`/`*`/sobrescrito removidas; `anterior(passo)` e `mesmo_periodo_ano_anterior` com virada de ano) e `domain/fallback/column_roles.py`: para cada seletor com `derivacao`, calcula o periodo esperado por papel a partir da identidade e casa com a **unica** coluna cujo cabecalho inteiro e esse periodo — "1T26 UDM*" nao e "1T26"; duas colunas "2T26" deixam o papel em `papeis_nao_resolvidos`. Payload ganha `papel_por_coluna` + `origem_papeis=contrato`; `ancoragem_resolvida` (item 3.2) ganha `indice_coluna`/`cabecalho_coluna` quando a linha e a coluna resolvem juntas | sim — muda o payload |
| 2.4 — segmentos | linhas so com rotulo (sem valor) viram titulos de segmento (`segmentos[{titulo, inicio, fim}]`), enviados no payload; ainda nao usados para ancorar (MRV marca x consolidado continua item 2.4 do plano, decisao de contrato) | sim — so informacao no payload |
| 3.3 — validador | `_validate_candidate_column_roles`: recalcula estrutura + papeis (nao confia no payload) e recusa `celula_de_tabela`/`cabecalho_de_tabela` cujo `seletor_coluna.indice_coluna_esperado` difere da coluna resolvida para o papel da chave na tabela usada, nomeando a coluna e o cabecalho certos. Sem periodo legivel na identidade (Cyrela `sem_periodo`), sem `papeis` no contrato (bancos) ou sem coluna unica, nada e verificado | sim — pode recusar candidato |
| 3.2 fecha a simplificacao | `resolve_row_anchor` passa a receber a coluna de rotulo lida pela Fase 2 (antes fixa em 0) | sim (sem efeito nas tabelas atuais: todas tem rotulo na coluna 0) |
| recorte por unidade | `scoped_contract_context` preservava `campos_obrigatorios` e **perdia `papeis`** — a LLM do caminho por unidade nunca viu descricao nem derivacao dos papeis. Corrigido: `papeis` dos seletores usados pela unidade segue no recorte | sim — o fragmento de construtoras passa a levar `papeis` |
| prompt | `comum-contrato` v7 -> v8: explica `estrutura_tabelas`/`papel_por_coluna` e o `indice_coluna` da ancoragem (publicar com `--empurrar` antes do disparo) | sim |
| metricas | producao (`estrutura_tabelas.json` por chamada, lido pela projecao do Langfuse): `estrutura_tabela_lida`, `papel_coluna_origem_contrato` (o "papel_coluna_origem = contrato/llm" do plano, como fracao). Harness (`assinatura_f2_*`, do bloco `estrutura_tabelas` que foi a LLM x gabarito): `_estrutura_tabela_lida`, `_papel_coluna_origem_contrato`, `_papel_coluna_correto`. Registradas no comparador | nao |

Hipotese declarada antes de rodar: em construtoras, as 3 colunas de periodo
de cada tabela de lancamentos/vendas passam a ser resolvidas pelo codigo
(referencia, anterior, ano anterior) em toda tabela cujo cabecalho traz os
periodos — o que vale para 7 das 8 construtoras (EZTEC `table002` tem os
periodos nas linhas e fica com a LLM, como hoje). Como
`assinatura_f3_indice_coluna_correto` ja e 1,0 na base, o ganho esperado nao e
em acerto e sim em **garantia e custo**: a LLM deixa de decidir coluna onde o
contrato decide, e o reasoning que hoje gasta com isso deve cair. Bancos
(sem `papeis`) recebem `estrutura_tabelas` so com estrutura, sem papel — devem
sair identicos a base. Prova de que a gramatica nao contradiz nenhum gabarito:
teste de propriedade sobre os 8 gabaritos de construtoras (todo
`cabecalho_coluna` que parseia como periodo e o periodo que o contrato deriva
para o papel; >= 20 ancoragens conferidas).

| metrica | papel | meta |
| --- | --- | --- |
| `assinatura_f2_papel_coluna_correto` | alvo | 1,0 — toda coluna que o codigo resolveu e a do gabarito |
| `assinatura_f2_papel_coluna_origem_contrato` / `papel_coluna_origem_contrato` | alvo | >= 0,85 em construtoras (7/8 documentos com cabecalho de periodo); reportada, sem meta, em bancos |
| `assinatura_f2_estrutura_tabela_lida` / `estrutura_tabela_lida` | alvo | 1,0 nas tabelas esperadas pelo gabarito |
| `assinatura_f3_indice_coluna_correto` | guarda | 1,0 (ja e; agora garantido por codigo onde o contrato deriva) |
| `assinatura_f3_rotulo_linha_correto`, `assinatura_f3_arquivo_origem_correto` | guarda | 0,889 / 1,0 — Fase 3.2 intocada (so a coluna de rotulo passou a vir da estrutura; igual a 0 em todas as tabelas atuais) |
| `assinatura_f1_*` (Fase 1) | guarda | 100 % — nada em F1 foi tocado |
| `resolucao_cobertura_obrigatorios`, `e2e_apto_para_bronze` | guarda | sem regressao |
| valores resolvidos das 10 entidades | guarda | identicos a base — as colunas ja eram as certas; o mecanismo so as torna obrigatorias |
| `llm_tentativas` / `llm_acerto_1a_tentativa` | guarda | nao pode piorar (1,083 / 0,917) — o validador novo so recusa coluna errada, que hoje nao acontece |
| `e2e_tokens_llm` | custo | <= base +10 % de entrada (`estrutura_tabelas` e pequeno: cabecalhos + indices por tabela); saida (reasoning) deve cair em construtoras |

Testes: `tests/unit/domain/test_period_grammar.py` (31: parse tolerante,
recusa de sufixo de escopo, virada de ano, derivacoes conhecidas e
desconhecidas, identidade ilegivel), `tests/unit/domain/test_table_structure.py`
(13: cabecalho no schema x promovido, coluna de rotulo nao-zero, segmentos,
ambiguidade, nota de rodape, caso EZTEC, contrato real no Cury, propriedade
sobre os gabaritos), `tests/unit/application/test_column_roles_flow.py` (6:
payload de unidade com `estrutura_tabelas` e `ancoragem_resolvida.indice_coluna`,
validador aceita/recusa coluna de outro papel e coluna UDM, sem periodo na
identidade nada e imposto), 2 casos de metricas em cada suite de metricas.
Suite 187 -> 241, ruff limpo.

**Pendencias abertas desde ja**: camada (b) do 2.3 (micro-chamada
`classificar_colunas` para contrato sem `derivacao`) nao construida — nenhum
contrato publicado precisa; bancos usam `periodo` por evidencia. Segmentos
(2.4) sao lidos e enviados, mas a escolha marca x consolidado (MRV) segue
decisao de contrato, nao de codigo. Cabecalho multi-linha (duas linhas de
cabecalho) nao e tratado: a segunda linha vira dado.

### Como rodar e comparar

1. `python scripts/sincronizar_prompts_langfuse.py --verificar` deve acusar so
   `comum-contrato` divergente; `--empurrar` publica a v8 com o rotulo
   `production`.
2. `ATLAS_RELEASE=exp-fase2-estrutura-tabela docker compose up -d
   airflow-scheduler airflow-worker` e confirmar o rotulo no container.
3. Mesmos 10 documentos, criacao inicial forcada, com `caffeinate -i`; nenhuma
   outra DAG sob o rotulo.
4. `python scripts/avaliar_assinatura_layout.py --release exp-fase2-estrutura-tabela`
   (primeira release com `assinatura_f2_*`: aparecem no comparador como
   "ausente em uma das releases", ler pelo valor absoluto) e
   `comparar_releases_langfuse.py --base exp-gate-e-ancoragem-linha --novo
   exp-fase2-estrutura-tabela`.
5. Conferir `estrutura_tabelas.json` de um documento de construtoras no MinIO
   (`papel_por_coluna` com as 3 colunas) e `current.json` de cada entidade
   depois do veredito.

### Resultado do lote 10 (comparacao em 18/09) — bug de integracao, mecanismo nunca ativou

Rodada 23:26-23:33 UTC (10 documentos) + redisparo `__r2` de Santander e Itau
23:56-23:59 UTC (suspeita de problema de conexao no run original: os dois
traces originais de bancos nao apareceram no Langfuse, nem como poluicao —
simplesmente nao foram ingeridos). Codigo `ea028e6`, prompt `comum-contrato`
v8 (`--verificar` deu 0 divergentes antes do disparo). Comparador saiu limpo
por construcao: `base 10 traces · novo 10 traces` (os 2 originais de bancos
nunca existiram como trace `atlas.fallback`, entao o `__r2` e o unico
registro — nao ha duplicata para o comparador preferir).

**Achado critico: nenhuma das metricas da Fase 2 foi produzida, em nenhum dos
10 documentos.** Investigacao (nao estava nos alvos declarados; motivou
verificar arquivo por arquivo):

1. Harness (`avaliar_assinatura_layout.py`) gravou 362 scores — o mesmo total
   do lote 9 — e **nenhuma linha `assinatura_f2_*`** no relatorio agregado.
   Nao "baixo": ausente.
2. MinIO: `fallback/construtoras/cury/document_id=.../execution_id=.../`
   (13 objetos persistidos) **nao tem `estrutura_tabelas.json`** — o artefato
   que a Fase 2 persiste sempre que `analyses` nao e vazio.
3. Langfuse: a mensagem `user` de `fallback.layout_signature_candidato` (Cury)
   tem `contrato_semantico_relevante`, `alvos_mapeaveis`, `identidade_documento`,
   `entradas_esperadas` — **sem a chave `estrutura_tabelas`**. O texto do
   prompt `comum-contrato` v8 explica o conceito (mensagem `system` anterior),
   mas o dado nunca chega.

**Causa raiz, confirmada lendo o payload real enviado a LLM:** `loaded_artifacts`
(o dict que `select_relevant_artifacts`/`inventory_loading.load_artifact_for_llm`
devolve para qualquer tabela pequena o bastante para carregar inteira — o caso
normal) tem a forma `{"object_key": ..., "formato": "json", "sample": {"schema":
[...], "rows": [...], ...}}`. `analyze_tables`/`read_table_structure`
(`domain/fallback/table_structure.py`) fazem `table_artifact.get("rows")` **no
nivel errado** — o `rows` esta em `artifact["sample"]["rows"]`, nao em
`artifact["rows"]`. `.get("rows")` devolve `None` para toda tabela real, `if
estrutura is None: continue` descarta todas, `analyze_tables` devolve `{}`
sempre. Confirmado ao vivo: `artefatos_contexto_llm["tables/table001.json"]` do
Cury tem exatamente essa forma (`sample.schema`/`sample.rows` presentes,
`rows` ausente no nivel raiz).

**A mesma checagem (`isinstance(artifact.get("rows"), list)`) existe em mais
tres lugares, todos com o mesmo bug:**

- `domain/fallback/column_roles.py::analyze_tables` (Fase 2, este lote);
- `application/use_cases/fallback/_common.py::attach_resolved_row_anchors`
  (monta `tables` antes de chamar o resolvedor — Fase 2 e item 3.2);
- `domain/fallback/candidate_validation.py::_table_scope` (usado por
  `_validate_candidate_row_anchors` **e** `_validate_candidate_column_roles`).

Como resultado: **nenhuma das quatro pecas engatou** — nem a leitura de
estrutura (2.1/2.2), nem o papel por coluna (2.3), nem os dois validadores
novos (`_validate_candidate_column_roles` do lote 10 e o `_validate_candidate_row_anchors`
do lote 9). Nenhum candidato foi recusado por coluna ou linha erradas em
nenhuma das duas releases, porque `_table_scope` sempre devolve `None`
(`tables` vazio) e ambos os validadores retornam sem checar nada.

**Implicacao retroativa para o lote 9 (`exp-gate-e-ancoragem-linha`, aprovado):**
`git show ff68638:.../row_anchoring.py` e `.../_common.py` mostram a mesma
linha `artifact.get("rows")` sem desembrulhar `sample` — **o bug e anterior a
este lote**, ja estava no commit que o lote 9 aprovou. Isso significa que o
"fecha a variancia do Plano&Plano, agora garantido por codigo" do lote 9 nao
e uma garantia de codigo: `attach_resolved_row_anchors` nunca anexou
`ancoragem_resolvida` a nenhuma entrada, em nenhum documento, nas duas
releases. O valor do Plano&Plano continua correto nesta rodada (vendas
2T25=3.570/1T26=3.536/2T26=3.601, igual ao gabarito — conferido no
`schema_saida_resolvido.json` desta release), mas a explicacao mais provavel e
que o sinonimo `"vendas contratadas brutas"` (contrato v1.9.1), que a LLM ve
diretamente no texto de `contrato_semantico_relevante.metricas.vendas...sinonimos`,
e suficiente para ela escolher a linha certa sozinha — nao o mecanismo de
codigo que o lote 9 descreveu. **O veredito "aprovada" do lote 9 nao muda**
(nenhum valor errado foi publicado, a metrica-alvo realmente subiu), mas a
causa atribuida a fase 3.2 precisa ser revista: e decisao da LLM apoiada por
um sinonimo bem escolhido no contrato, nao enforcement por codigo. Pendencia
nova, ver abaixo.

**Comparador (`--base exp-gate-e-ancoragem-linha --novo exp-fase2-estrutura-tabela`),
consistente com "o mecanismo nao mudou nada":**

| metrica | papel | base | novo | leitura |
| --- | --- | --- | --- | --- |
| `assinatura_f2_*` (as tres) | alvo | — | **ausente** | nunca gravada — ver achado critico acima |
| `assinatura_f3_indice_coluna_correto` | guarda | 1,000 | 1,000 | estavel — mas por decisao da LLM, nao pelo validador novo (que nunca verificou nada) |
| `assinatura_f3_rotulo_linha_correto` | guarda | 0,889 | 0,889 | estavel, mesma leitura |
| `assinatura_f3_arquivo_origem_correto` | guarda | 1,000 | 1,000 | estavel |
| `assinatura_f1_*` (Fase 1) | guarda | — | — | todas identicas (0/1,0 conforme o caso) |
| `resolucao_cobertura_obrigatorios`, `e2e_apto_para_bronze` | guarda | 1,000 / 0,900 | 1,000 / 0,900 | estaveis |
| `assinatura_f0_selecao_artefatos_por_requisito` | diag | 2,125 | 2,208 | regrediu (+0,042 na escala do comparador, mas absoluta 2,083→2,125 no relatorio local); nao rastreada a nenhuma mudanca deste lote — ruido de selecao, mesma leitura do lote 9 |
| `assinatura_f0_selecao_precisao` | alvo (Fase 0) | 0,792 | 0,769 | regrediu, fora do escopo deste lote; mesma causa provavel (variancia de selecao) |
| `e2e_duracao_segundos` | custo | 78,97 | 79,99 | regrediu marginalmente — ambiente |
| `e2e_tokens_llm` / `fallback_tokens_total` | custo | 31.638 | 31.213 (−1,3 %) | leve melhora, mas nao pela `estrutura_tabelas` prometida (que nunca foi enviada) — variancia normal de rodada |
| `llm_tentativas` / `llm_acerto_1a_tentativa` | — | 1,083 / 0,917 | 1,000 / 0,958 | melhorou — nao atribuivel ao mecanismo (que nao ativou); provavel variancia |

Nenhuma guarda fixa regrediu. As duas regressoes fora de guarda (`selecao_artefatos_por_requisito`,
`selecao_precisao`) sao da Fase 0, que este lote nao tocou — mesmo padrao de
ruido ja visto no lote 9.

**Veredito: nem aprovada nem reprovada — bloqueada por bug de integracao.** A
hipotese declarada (colunas passam a ser resolvidas pelo codigo; reasoning
cai; `assinatura_f2_*` bate a meta) **nao foi testada**: o mecanismo nunca
recebeu os dados que precisava para rodar. Os numeros identicos a base nao
confirmam "sem regressao por design" — confirmam que o codigo novo foi, na
pratica, morto (nunca executado com dados reais) nesta rodada. Nao ha decisao
de manter ou reverter a fazer sobre o *comportamento*: o comportamento nao
mudou. A decisao pendente e sobre o *codigo*: corrigir o desembrulho de
`loaded_artifacts` e rodar de novo antes de dar a Fase 2 como testada.

Pendencias que este lote abriu:

1. **Corrigir o desembrulho de `loaded_artifacts`** nos quatro pontos listados
   acima (`analyze_tables`/`read_table_structure`, `attach_resolved_row_anchors`,
   `_table_scope` — usado pelos dois validadores). A forma real e
   `{"object_key", "formato", "sample": {...}}` para JSON pequeno o bastante
   para carregar inteiro; artefatos truncados/chunked (`modo: "chunked"` ou
   `"truncated"`) nao tem `rows` nenhum e devem continuar sendo ignorados,
   nao tratados como erro.
2. **Re-rodar `exp-fase2-estrutura-tabela` depois do fix** — os alvos
   declarados (`assinatura_f2_papel_coluna_correto`, `_origem_contrato`,
   `_estrutura_tabela_lida`) continuam sem nenhuma medicao real.
3. **Reavaliar a atribuicao de causa do lote 9** (item 3.2): registrar que
   `attach_resolved_row_anchors`/`_validate_candidate_row_anchors` nunca
   executaram de fato; o resultado observado (Plano&Plano correto) e
   compativel com a LLM decidindo bem a partir do sinonimo do contrato, nao
   com o enforcement por codigo descrito na epoca. Nao invalida o veredito
   "aprovada" (nenhum valor errado foi publicado), mas o mecanismo de garantia
   precisa ser corrigido e reconfirmado antes de se apoiar nele para estender
   a bancos.
4. Testes unitarios de ambas as fases (`test_column_roles_flow.py`,
   `test_row_anchoring_flow.py`) passam porque usam fixtures com a forma
   simplificada `{"schema": [...], "rows": [...]}` diretamente — nao cobrem a
   forma real `{"object_key", "formato", "sample": {...}}` que
   `select_relevant_artifacts` produz. Precisa de um teste (unitario ou de
   integracao) que exercite o formato real, para este tipo de divergencia nao
   se repetir.
5. `rotulo_resolvido_por_sinonimo` (pendencia do lote 9) segue sem score — e
   agora ainda mais necessaria, ja que e a unica forma de medir se o item 3.2
   funciona de fato depois do fix.

### Resultado do reprocessamento pos-fix (`exp-fase2-bugfix-desembrulho`, 19/09) — mecanismo confirmado ativo, nova falha de escopo encontrada

Correcao do desembrulho aplicada (`table_artifact_content` em
`table_structure.py`, usada por `read_table_structure`,
`attach_resolved_row_anchors` e `_table_scope` — os 3 pontos que liam
`loaded_artifacts` errado; o quarto ponto, `resolve_row_anchor`, nao precisou
mudar porque seus chamadores agora entregam o conteudo ja desembrulhado).
Testes: fixtures de `test_column_roles_flow.py` e `test_row_anchoring_flow.py`
trocadas para a forma real embrulhada; confirmado via `git stash` que 7 de 10
casos falhavam sem a correcao. 6 casos novos dedicados em
`test_table_structure.py`. Suite 241→247, `ruff` limpo. Commit `741806a`.

Rodada 00:36-00:43 UTC (10 documentos, mesmo lote de `/tmp/lote-fase2.json`),
prompt `comum-contrato` v8 inalterado (`--verificar` deu 0 divergentes).
Harness gravou 383 scores (vs. 362 do lote 10 buggy — a diferenca sao as
`assinatura_f2_*`, que agora existem). Comparador contra
`exp-gate-e-ancoragem-linha` (mesma base do lote 10):

| metrica | papel | base | novo | leitura |
| --- | --- | --- | --- | --- |
| `assinatura_f2_estrutura_tabela_lida` | alvo | ausente | **1,000** (n=9) | primeira medicao real — meta atingida |
| `assinatura_f2_papel_coluna_correto` | alvo | ausente | **1,000** (n=6) | primeira medicao real — meta atingida |
| `assinatura_f2_papel_coluna_origem_contrato` | alvo | ausente | **1,000** (n=6) | primeira medicao real — meta atingida |
| `assinatura_f1_cobertura_opcionais` | — | 0,875 | 0,900 | melhorou |
| `assinatura_f3_arquivo_origem_correto` | **guarda** | 1,000 | 0,926 | **REGREDIU** — causa raiz identificada, ver abaixo |
| `assinatura_f3_rotulo_linha_correto` | — | 0,889 | 0,759 | regrediu, mesma causa |
| `assinatura_f3_indice_coluna_correto` | — | 1,000 | 0,956 | regrediu, mesma causa |
| `e2e_apto_para_bronze` | **guarda** | 0,900 | 0,800 | **REGREDIU** — 1 documento a mais falhou (ver `itau` abaixo) |
| `e2e_sucesso` / `revalidacao_aprovada` / `publicacao_realizada` | — | 0,900 | 0,800 | mesmo efeito |
| `e2e_tokens_llm` / `fallback_tokens_total` | custo | 31.638 | 32.812 (+3,7%) | regrediu — mais uma unidade sem publicar custa retrabalho |
| demais (`assinatura_f0_*`, `assinatura_f1_*` restantes, `resolucao_*`, `selecao_*`, `llm_*`) | guarda/diag | — | — | estaveis, identicas ao lote 10 |

**Confirmacoes estruturais diretas no MinIO (protocolo "leitura limpa"):**

- `estrutura_tabelas.json` agora existe para os 10 documentos (Cury:
  `papel_por_coluna` com `origem_papeis: "contrato"` nas duas tabelas,
  colunas `periodo_referencia`/`periodo_comparativo_anterior`/`mesmo_periodo_ano_anterior`
  resolvidas certas) — a Fase 2 esta lendo e resolvendo de verdade, nao mais
  um no-op.
- `ancoragem_resolvida` foi anexada pela primeira vez em producao: 3 entradas
  em `direcional` (com `indice_coluna`) e 6 em `eztc3` (sem `indice_coluna` —
  Fase 2 nao fechou o papel da coluna para essas, o residuo de linha ainda
  funcionou). Nos demais documentos nao houve match unico de sinonimo — o
  mecanismo ficou como residuo, do jeito que o design preve.

**Causa raiz da regressao (`itau`, unico documento que passou a falhar; `cyre3`
falhava do mesmo jeito na base — LLM ja recusava por evidencia insuficiente de
unidades vendidas, nao e regressao nova):** o campo obrigatorio
`carteira_de_credito.valores[jun/26].valor` resolvia certo na base
(`tables/table002.json`, secao "Carteira de credito", linha rotulada
`"Total¹"`, valor `1.522,4`). Na release nova, `resolve_row_anchor`
(`row_anchoring.py`) procurou o sinonimo `"carteira de credito"` entre
**todas** as tabelas carregadas para a unidade `indicadores_monetarios` — nao
so a tabela certa — e achou "match unico" em `tables/table006.json`, secao
"Guidance 2026", linha 0, cujo rotulo (`"Carteiradecréditototal¹ Carteira de
crédito - Brasil"`) contem a frase literalmente, ainda que seja um texto de
rodapé, nao um dado tabular real; a linha certa em `table002` chama-se
`"Total¹"` e nunca entra na disputa porque nao contem o sinonimo no proprio
rotulo. Por design (`attach_resolved_row_anchors`: "a LLM copia em vez de
escolher"), a entrada levou essa ancora forcada, a LLM copiou o texto de
guidance ("Crescimento entre 5,5% e 9,5%...") no lugar de um numero, a
normalizacao falhou (`valor_normalizado: null`), o campo obrigatorio ficou
`nao_resolvido` e o documento nao foi publicado
(`OBRIGATORIOS_NAO_RESOLVIDOS_NA_REVALIDACAO`).

**O bug do desembrulho nao causou isso — ele so permitiu que este mecanismo
rodasse pela primeira vez, e ao rodar, expos uma falha de design propria que
sempre existiu em `resolve_row_anchor` e nunca tinha sido exercitada com dado
real:** a busca por sinonimo nao escopa por tabela/secao compativel com o
indicador, nem valida se a celula candidata parece um valor de fato (numerico)
antes de aceitar o match como "unico".

**Veredito: reprovada — regressao real, causa raiz confirmada, nao e ruido.**
As duas guardas que regrediram (`assinatura_f3_arquivo_origem_correto`,
`e2e_apto_para_bronze`) tem uma explicacao mecanica unica e reproduzivel, nao
uma variancia difusa. Ao mesmo tempo, os tres alvos declarados da Fase 2
(`assinatura_f2_*`) bateram a meta pela primeira vez, e o item 3.2 provou
engatar de verdade quando tem dado real — o objetivo do lote foi alcancado
tecnicamente, mas o efeito colateral bloqueia aprovacao nesta forma.

Pendencias que este reprocessamento abriu:

1. **Corrigir o escopo de `resolve_row_anchor`**: antes de aceitar uma linha
   candidata, exigir que ela tenha pelo menos uma celula fora da coluna de
   rotulo que passe pela mesma checagem de "parece numero" que a Fase 2 ja
   usa (`_CELULA_NUMERICA` em `table_structure.py` — exportar em vez de
   duplicar). Teria descartado a linha de "Guidance 2026" (celula e uma frase
   inteira, nao um numero isolado) sem afetar o match certo em `table002`
   (celula `1.522,4` bate a regex). Reavaliar tambem se a busca deveria
   preferir tabelas cujo `title_canonical`/secao bate o nome do indicador,
   quando existir mais de uma candidata.
2. **Re-rodar depois do fix** antes de declarar o item 3.2 pronto para
   estender a outras entidades de bancos.
3. `rotulo_resolvido_por_sinonimo` segue sem score dedicado (pendencia
   repetida do lote 9 e do lote 10).

`exp-gate-e-ancoragem-linha` segue como base de referencia — este
reprocessamento nao a substitui.

### Resultado do reteste com escopo numerico (`exp-fase2-ancoragem-numerica`, 19/09) — fix do itau confirmado; achado novo aponta para o item 2.4

Fix aplicado: `resolve_row_anchor` passa a exigir, na linha candidata, pelo
menos uma celula fora da coluna de rotulo que passe em `celula_parece_numerica`
(exportada de `table_structure.py`, antes `_e_numerica` privada). Commit
`37a5d26`. Testes novos reproduzem o caso do itau isolado (`test_row_anchoring.py`);
confirmado via `git stash` que os dois casos falham sem o fix. Suite 247→250,
`ruff` limpo.

Rodada 01:10-01:17 UTC (10/10 sucesso), mesmo lote, mesmo prompt (0
divergentes). Harness (383 scores) + comparador contra `exp-gate-e-ancoragem-linha`:

**Itau — corrigido, confirmado por leitura direta no MinIO.**
`carteira_de_credito.valores[jun/26].valor` volta a resolver
`tables/table002.json`, linha `"Total¹"`, valor `1.522,4` — identico a base.
`aprovado_para_publicacao=true`, `obrigatorios_nao_resolvidos=[]`. O fix
funcionou exatamente para o caso que o motivou.

**Comparador ainda reprova — por um motivo diferente e mais especifico:**

```
REPROVADO: metrica de guarda regrediu: assinatura_f3_arquivo_origem_correto (1,000 -> 0,944)
```

Por documento (`assinatura_f3_arquivo_origem_correto` / `_rotulo_linha_correto` / `_indice_coluna_correto`, base -> novo):

| documento | base | novo | leitura |
| --- | --- | --- | --- |
| itau | 1,0/1,0/1,0 | 1,0/1,0/1,0 | corrigido (era o alvo do fix) |
| eztc3 | 1,0/1,0/1,0 | 0,6/0,6/0,6 | **regressao nova** — ver achado 1 abaixo |
| direcional | 1,0/1,0/1,0 | 1,0/0,5/1,0 | **regressao nova** — ver achado 2 abaixo |
| santander | 1,0/1,0/1,0 | 0,9/0,9/1,0 | leve regressao, mesma classe (nao investigada a fundo) |
| mrv | 1,0/0,0/1,0 | 1,0/0,0/1,0 | inalterado — pendencia pre-existente (marca x consolidado) |
| demais (cury, tenda, pacaembu, plano-plano) | 1,0/1,0/1,0 | 1,0/1,0/1,0 | inalterados |
| cyre3 | sem score (recusa valida) | `ausencia_falso_positivo` 1,0->2,0, `ausencia_declarada` 1,0->0,0 | **nao relacionado a nenhum dos dois fixes** — ver nota abaixo |

**Achado 1 (`eztc3`): a mesma linha ancorada para dois indicadores diferentes.**
`lancamentos.valor` e `vendas.valor` foram ambos ancorados em
`tables/table003.json`, linha 10, `"Número de unidades (#)"`. Inspecionando as
14 linhas cruas dessa tabela: ela e inteiramente uma tabela de **Vendas**
(`Vendas Brutas`, `VSO Bruta`, `Distratos`, `Vendas Líquidas`, `Número de
unidades (#)`) — nao ha nenhuma linha de lançamentos nela. O indicador
`numero_de_unidades` existe em dois grupos do contrato (`lancamentos` e
`vendas`) e ambos declaram o sinonimo generico `"Número de Unidades"`,
propositalmente (e ambiguo sem contexto). Como a tabela certa de lançamentos
nao esta entre as candidatas com esse rotulo exato, `resolve_row_anchor`
degrada para o sinonimo generico compartilhado e encontra essa unica linha —
que pertence so a vendas — para os dois indicadores. Nao ha checagem de que a
tabela/linha realmente pertence ao grupo de metricas do requisito.

**Achado 2 (`direcional`): ancorou o total consolidado em vez da linha da marca.**
`table001.json` e uma sequencia de blocos repetidos: uma linha-categoria com
dado (`"Unidades Lançadas"`, linha 6, valor 5.511) seguida de duas linhas por
marca (`"Direcional"`, linha 7, valor 3.896; `"Riva"`, linha 8, valor 1.615 —
3.896+1.615=5.511, confirmando que a linha 6 e o consolidado das duas
marcas). O gabarito espera a linha `"Direcional"` (a mesma ambiguidade
marca-x-consolidado ja conhecida do MRV). `resolve_row_anchor` achou match
unico do sinonimo `"unidades lançadas"` na linha-categoria (que tem essa
frase literal e celulas numericas — passa no fix de celula numerica) e nunca
considerou as linhas 7/8, cujos rotulos sao nomes de marca, nao termos de
metrica.

**Os dois achados sao o mesmo tipo de lacuna, ja mapeado no plano e ainda nao
construido: item 2.4 ("Segmentar tabela com varias entidades/medidas usando
sinonimos de entidade e de grupo de metricas", status "em andamento"),
proximo de 3.2b. `resolve_row_anchor` hoje busca em todas as linhas de todas
as tabelas carregadas, sem saber a qual grupo de metricas ou entidade uma
tabela/linha pertence — os dois achados sao evidencia concreta de producao
para essa lacuna, nao um bug novo introduzido por este fix.** Solucao proposta
em detalhe, pendente de aprovacao, antes de qualquer implementacao.

**`cyre3` (nao relacionado): variancia de LLM conhecida.** O mesmo payload que
antes recusava por evidencia insuficiente (correto — o documento so publica
VGV em R$ e contagem de empreendimentos, nao unidades) desta vez mapeou
`"Número de Lançamentos"` (contagem de empreendimentos) e `"Vendas ex-permuta
- R$ milhões (%CBR)"` (VGV) como se fossem os valores de unidades pedidos.
Confirmado que `ancoragem_resolvida` e `None` em todas as entradas desse
documento nesta rodada — nenhum dos dois fixes tocou nele. E a variancia ja
documentada no proprio `row_anchoring.py` ("a LLM erra sem padrao, `__r2`
reproduz o mesmo payload e devolve respostas diferentes"), nao uma
regressao desta rodada.

**Veredito: ainda reprovada**, mas a causa mudou de "bug de desembrulho" para
"ambiguidade de escopo estrutural (grupo de metricas / entidade) dentro da
mesma tabela" — exatamente o gap que o item 2.4 do plano existe para fechar.
O fix do escopo numerico (`37a5d26`) fica: e necessario (resolve o caso itau)
mas nao suficiente.

Pendencias que este reteste abriu:

1. **Implementar o item 2.4** (segmentacao por entidade/grupo de metricas) e
   conecta-lo a `resolve_row_anchor`, para os dois achados acima. Solucao
   detalhada apresentada ao usuario, aguardando aprovacao antes de
   implementar.
2. `cyre3`: nao e pendencia de codigo, mas reforca a necessidade de
   `rotulo_resolvido_por_sinonimo` como score dedicado para medir a fracao de
   casos que dependem so da LLM.
3. `santander` (leve regressao, mesma classe do achado 1/2) e `mrv`
   (pre-existente) devem ser reavaliados depois que o item 2.4 estiver
   implementado, no mesmo rerun.

### Implementacao do item 2.4 (`a5eb677`) — escopo por grupo de metrica e por entidade

Usuario aprovou a solucao detalhada (registrada acima) sem alteracoes. Duas
extensoes em `row_anchoring.py`, mantendo o residuo com a LLM sempre que a
classificacao nao for clara:

- **`classify_table_metric_group`** classifica cada tabela pelo vocabulario
  majoritario dos seus proprios rotulos contra os sinonimos de indicador de
  cada grupo do contrato (o mesmo vocabulario que ja resolve a linha, sem
  nada hardcoded por dominio). So classifica quando ha um grupo vencedor
  claro (sem empate); `table_metric_groups` aplica isso a todas as tabelas
  carregadas. `resolve_row_anchor` ganhou `table_groups`/`entry_group`:
  descarta uma tabela candidata so quando ambos existem e o grupo da tabela
  diverge do grupo da entrada — tabela sem grupo classificado nunca e
  excluida. Resolve o achado 1 (`eztc3`): a tabela de vendas agora e
  reconhecida como "vendas" e sai da disputa quando o requisito e de
  lancamentos, mesmo compartilhando o sinonimo generico "Numero de Unidades".
- **`_entity_child_row`** cobre o padrao de bloco categoria+marca: quando uma
  linha-categoria (que ja bateu o sinonimo do indicador e tem valor
  numerico) e seguida de linhas irmas tambem numericas, e uma delas leva o
  nome da propria entidade do documento (`identidade_documento.entidade`,
  mesmo atributo que ja alimenta `chaves_de_item.origem_valor` no resto do
  pipeline), essa linha da marca substitui a categoria como ancora.
  Ambiguidade dentro do bloco (mais de uma linha batendo a entidade) descarta
  o candidato inteiro em vez de cair de volta no consolidado — o codigo ja
  sabe que o consolidado esta errado, so nao sabe escolher entre as marcas.
  Resolve o achado 2 (`direcional`): a linha "Direcional" (3.896) prevalece
  sobre a linha-categoria "Unidades Lancadas" (5.511, consolidado com a
  Riva).
- Os dois pontos de chamada (`_common.attach_resolved_row_anchors`, usado na
  geracao, e `candidate_validation._validate_candidate_row_anchors`, usado na
  validacao do candidato) foram atualizados juntos — a mesma classificacao de
  grupo/entidade em ambos, senao a validacao rejeitaria um candidato que
  copiou corretamente a ancora nova.

7 testes novos em `test_row_anchoring.py` (classificacao de grupo, vazamento
de sinonimo generico entre grupos, grupo certo continua resolvendo, linha da
marca prevalece, sem entidade mantem o consolidado, ambiguidade dentro do
bloco). Suite completa 257/257, ruff limpo. Pendente: redisparar o lote de 10
documentos contra este commit e confirmar via leitura direta do MinIO que
`eztc3` e `direcional` ancoram certo e nenhuma guarda regride.

## Lote 11: rerun do item 2.4 e correcao do classificador de grupo (`exp-fase2-item24-titulo`, 19/09)

O rerun do lote 10 contra `exp-fase2-item24-escopo` (`a5eb677`) revelou que o
`classify_table_metric_group` por voto de vocabulario nao decidia a tabela
real do `eztc3`: das linhas reais ("VSO Bruta", "Distratos", "Preco Medio",
"Numero de unidades (#)"...), so uma batia QUALQUER sinonimo declarado no
contrato — o generico compartilhado entre `vendas` e `lancamentos` — e o
voto empatava 1-1, devolvendo `None` (sem grupo classificado). A tabela nunca
era excluida e as duas entradas (`vendas`/`lancamentos`) ancoravam na mesma
linha, reproduzindo o bug original que o item 2.4 deveria fechar. Confirmado
reproduzindo os dados reais da linha em teste local antes de corrigir.

**Fix (`079b7ad`):** `classify_table_metric_group` passa a checar primeiro o
`name`/titulo da propria tabela (campo que o Docling sempre preenche —
titulo real do documento, ou generico tipo "Table 3" quando o documento nao
da titulo) contra o nome do grupo + `tipo_operacao` (`_group_title_terms`,
ambos ja no contrato); so cai para o voto de vocabulario de linha quando o
titulo nao decide. Titulos reais de tabela dizem o assunto ("Vendas",
"Lancamentos"), nao o nome do indicador — sinal muito mais forte que contar
linhas cujo vocabulario o contrato quase nunca declara por completo. 4 testes
novos com as linhas reais do eztc3, provados via git-stash (falham sem o
fix). Suite 261/261, ruff limpo.

### Resultado (19/09, comparacao contra `exp-gate-e-ancoragem-linha`, lote de 10)

**Confirmado corrigido, leitura direta do MinIO:**

- **eztc3**: `arquivo_origem`, `indice_coluna` e `rotulo_linha` corretos
  (1,0/1,0/1,0) nas duas entradas (`vendas` e `lancamentos`), cada uma na
  tabela certa.
- **direcional**: a linha da marca (`Direcional` = 3.896) prevalece sobre a
  categoria consolidada (`Unidades Lancadas` = 5.511) — `_entity_child_row`
  funcionando como desenhado, estavel nas duas rodadas do lote.

**Comparador cru: REPROVADO** — mas as duas guardas que regrediram sao
regressao pre-existente, nao efeito deste lote:

- `assinatura_f3_arquivo_origem_correto` (1,000 -> 0,989) e
  `assinatura_f1_cobertura_obrigatorios` (0,950 -> 0,938): rastreadas ao
  **santander**, que ja regride desde `exp-fase2-ancoragem-numerica` (dois
  lotes atras) por um motivo sem relacao com o item 2.4 (nao investigado a
  fundo neste lote; ver pendencia abaixo).
- `assinatura_f3_rotulo_linha_correto` (0,889 -> 0,878): **itau**. Investigado
  a pedido do usuario, lendo o `reasoning_content` real da chamada
  (22.221 chars, `FALLBACK_LLM_FRAGMENT_THINKING_MODE=enabled`): deliberacao
  legitima (casamento de rotulo, decisao de `escopo_periodo`/`recorte`/`escala`
  por indicador/tabela), nao o padrao patologico de repetir regra em voz alta
  do experimento revertido `exp-declaracao-explicita-opcional`. A unidade
  `indicadores_monetarios` (~100+ chaves de saida) e grande o bastante para
  reasoning + content ultrapassarem `FALLBACK_LLM_FRAGMENT_MAX_TOKENS=15000`
  juntos, cortando a resposta (`finish_reason: "length"`) em uma tentativa.
  Confirmado como variancia pura: um redisparo limpo sob o mesmo codigo e
  rotulo teve a unidade resolvida sem erro, sem retry, resposta unica.
- `cyre3` (`cobertura_obrigatorios` baixa): identico entre base e novo,
  limitacao pre-existente e conhecida do documento (publica contagem de
  empreendimentos e VGV, sem unidades) — nao e regressao.

**Nao fechado — terceiro subcaso de ambiguidade do item 2.4, ainda aberto:**
`mrv` continua com `rotulo_linha_correto=0,0`. Causa: a tabela usa **segmentos
com titulo** (o padrao `Segment` ja existente em `table_structure.py`) — cada
segmento titulado por marca ("MRV", "SENSIA", "TOTAL INCORPORACAO") repete o
mesmo indicador. `resolve_row_anchor` corretamente acha mais de uma linha com
o mesmo rotulo entre segmentos e devolve `None` (residuo seguro para a LLM,
nao uma ancora forcada errada), mas nao resolve para o segmento certo. Nao
construido nesta release — ficou registrado como decisao explicita do
usuario de nao perseguir este terceiro subcaso agora (retorno decrescente:
caca de ambiguidade especifica de documento, nao classe sistemica de erro).

Pendencias abertas:

1. Causa da regressao do `santander` (desde `exp-fase2-ancoragem-numerica`)
   nao investigada a fundo — recorrente ha dois lotes, nao bloqueia, mas seguia
   aberta ate o lote 12 (ver abaixo — descoberta relacionada, mesma raiz mais
   provavel: sinonimo de entidade sem escopo por valor).
2. MRV (segmento por marca) — terceiro subcaso do item 2.4, nao construido.
3. `segmento_correto`, a metrica-chave declarada pelo proprio item 2.4 no
   plano, segue sem instrumentacao dedicada — medido so por proxy via as
   metricas `assinatura_f3_*` da Fase 3.

## Lote 12: item 3.2b — sinonimo de entidade escopado por valor de dominio (`exp-item32b-sinonimo-por-valor`, 19-20/09)

Investigando a pendencia 1 do lote 11 (regressao recorrente do `santander`) a
pedido do usuario, achado mais profundo do que o esperado: o bug documentado
na baseline0 (`inadimplencia_90_dias @ Jun/26` some porque
`escopo_periodo.sinonimos` continha `"jun/26"` e `"mar/26"` juntos, e a
expansao por entidade aceitava a primeira linha que casasse) nunca foi
corrigido no **codigo** — so no **dado**: o contrato bancos v2.2.0 removeu os
tokens literais de periodo de `escopo_periodo.sinonimos`, mas o mecanismo que
causou o bug (`_expand_accepted_labels_from_contract`, ramo `entidades` em
`contract_semantic_helpers.py`) continuou floodando **toda** a lista de
sinonimos de uma entidade sempre que qualquer um deles batesse — sem
distinguir "sinonimos do mesmo valor" (seguro) de "rotulos de valores
diferentes do mesmo dominio" (perigoso). Lendo o contrato v2.2.0 completo,
duas outras entidades tem exatamente essa forma perigosa, nunca incidentada:
`recorte` (`dominio` consolidado/brasil/pessoa_fisica/...; `sinonimos` numa
lista so, ex.: `"Total"`, `"Brasil"`, `"Pessoa fisica"`) e `escala`
(`milhoes`/`bilhoes` na mesma lista). O ramo `metricas` da mesma funcao ja
tinha uma guarda de contexto (`_metric_matches_context`) para o problema
equivalente entre indicadores; o ramo `entidades` nunca teve o equivalente.

**Fix (`9d9b7b1`):** `sinonimos` de uma entidade agora pode ser um `dict`
valor -> lista de rotulos (alem da lista plana legada, mantida e segura para
entidades mono-conceito como `instituicao`). No formato novo, so o(s)
grupo(s) cujo **valor** (a chave do dict) ou um rotulo dele ja bateu um dos
valores pedidos entram em `accepted` — nunca o rotulo de outro valor do
mesmo dominio, mesmo que a entidade como um todo seja relevante ao contexto.
Contrato bancos `v2.2.0 -> v2.3.0`: `escopo_periodo`, `recorte` e `escala`
migram para o formato por valor (`instituicao`/`indicador`/`periodo` ficam
como estavam — mono-conceito ou sem sinonimos). `evidence_prefilter.py`
ganhou suporte ao mesmo formato dict (a funcao `add()` que amplia termos de
busca da Fase 0 ja assumia lista; sem o ajuste, o dict seria silenciosamente
ignorado ali — sem efeito pratico hoje porque nenhuma observacao de bancos
seleciona por `recorte`/`escala`, mas corrigido por seguranca).

**Instrumentacao de producao, pedido explicito do usuario apos a licao do
lote 10** (mecanismo construido e dado como aprovado por releases inteiras
sem nunca ter executado, por um bug de integracao nao detectado): nova
evidencia `linha_resolvida_por_sinonimo` por celula de tabela resolvida
(`source_mapping_resolvers.py`: compara o rotulo real da linha achada, ja em
maos, contra o `valor_aceito` literal declarado no layout — diferente
significa que algum mecanismo de sinonimo foi necessario) e novo score de
producao **`resolucao_linha_por_sinonimo`** (`domain/observability/metrics.py
::resolution_metrics`, emitido a cada execucao real da DAG 2 via
`_emit_resolution_trace`, o mesmo caminho que ja emite `resolucao_*` hoje —
nao e metrica so de harness, e visivel em toda execucao de producao).

Testes: 4 novos em `test_contract_driven_resolution.py` (reproduzem o cenario
jun/26-vs-mar/26 **direto contra o codigo**, com um contrato de teste
minimo — nao dependem do contrato de producao continuar limpo — mais o caso
`recorte` real), 2 novos em `test_observability_metrics.py` (score ausente
sem celula de tabela, contagem correta com o fix). Todos provados via
git-stash (falham sem o fix). Suite 267/267, ruff limpo.

### Resultado (20/09, comparacao contra `exp-fase2-item24-titulo`, lote parcial santander+itau)

**Instrumentacao confirmada viva em producao** — o proprio objetivo da
pendencia pedida pelo usuario: `resolucao_linha_por_sinonimo` foi emitido em
toda execucao real (2 traces `dag_resolve_schema_saida` + 2 traces de
revalidacao dentro do fallback, 4 no total), com `celulas_com_linha_resolvida`
> 0 nos quatro (8 e 15 celulas). Nao e mais possivel este mecanismo silenciar
por releases inteiras sem ninguem perceber, como aconteceu no lote 10.

**Resultado do proprio mecanismo neste lote: nulo, nao negativo.**
`resolucao_linha_por_sinonimo = 0,000` nos quatro — nenhuma celula precisou
do fallback por sinonimo em nenhum dos dois documentos; todo `valor_aceito`
literal do layout ja bate o rotulo real da tabela (o layout ativo de
santander/itau ja foi calibrado por rodadas anteriores). Ou seja: **este
lote nao re-exercita o cenario original do bug** (`escopo_periodo`
jun/26-vs-mar/26) porque o layout ativo nao precisa de sinonimo para
resolver nenhuma linha agora — a prova de correcao do mecanismo em si
continua sendo os testes unitarios (git-stash), nao esta rodada. O que esta
rodada prova e (a) a instrumentacao esta ativa e visivel, e (b) nada
quebrou.

**Leitura direta do MinIO, documento a documento:**

- **Santander**: `schema_saida_resolvido.json` **integralmente correto** —
  5 monetarios identicos ao gabarito (714.769/15.341/16.058/718/3.014) e os
  **5 periodos de `inadimplencia_90_dias` presentes e distintos**
  (Dez/25=3,1, Jun/25=2,6, **Jun/26=3,3**, **Mar/26=3,3**, Set/25=2,8) — a
  distincao Jun/26 vs Mar/26 que motivou o item 3.2b nao colapsou. A melhora
  de `assinatura_f1_cobertura_obrigatorios`/`entradas_obrigatorias_cobertas`
  (0,938/0,947 -> 1,000/1,000) e real no resultado, mas **nao pode ser
  atribuida ao fix** (o mecanismo nao ativou nesta execucao); mais provavel
  ser variancia de rodada, mesmo padrao ja visto varias vezes nesta cadeia de
  lotes.
- **Itau**: a regressao de `assinatura_f3_arquivo_origem_correto`/
  `rotulo_linha_correto` e real, mas **rastreada a uma causa sem relacao com
  este fix**: `inadimplencia_90_dias @ jun/26` resolveu para **4,1**
  (gabarito: **1,9**, `charts/chart004.json`). A selecao de artefatos incluiu
  corretamente `chart002`, `chart003` e `chart004` como candidatos (todos com
  a ancora "Qualidade do credito"), mas a LLM escolheu `chart002` na geracao
  do fragmento — escolha semantica entre artefatos plausiveis, item 3.1 do
  plano (`arquivo_origem`, categoria `L`, nunca foi escopo deste fix). E o
  mesmo padrao de ambiguidade chart002-vs-chart004 do Itau ja registrado
  desde o lote 7. `capital_principal` (12,0) e ROE (24,5) resolveram desta
  vez (opcionais que o lote 8 tinha perdido).

**Veredito:** comparador cru diz REPROVADO (guarda
`assinatura_f3_arquivo_origem_correto` regrediu), mas a leitura documento a
documento mostra que a causa e alheia ao item 3.2b (escolha de grafico do
Itau, categoria L, ja documentada antes) — nao um efeito do fix. O fix em si
segue provado pelos testes unitarios (git-stash, cenario jun/26-vs-mar/26
reproduzido direto contra o codigo) e pela ausencia de qualquer regressao
correlacionada ao mecanismo que ele muda. **Aprovado com a ressalva de que
este lote nao re-exercitou o cenario original** — a pendencia genuina que
resta e observar, em producao, uma execucao futura onde
`resolucao_linha_por_sinonimo > 0` e conferir que o valor escolhido bate o
esperado; ate la, a garantia e so a dos testes.

Pendencia que este lote NAO resolveu (falsamente atribuida a ele antes de
investigar): a regressao recorrente do santander desde
`exp-fase2-ancoragem-numerica` (pendencia 1 do lote 11) parece ter sumido
neste lote, mas por variancia de rodada, nao por este fix — **segue aberta**,
so nao reproduzida desta vez.


## Lote 13: ABECIP sobre a extracao nova do Docling (`exp-abecip-docling-antigo` x `exp-abecip-docling-novo`, 21/10)

Primeiro lote da ABECIP neste registro (as execucoes anteriores dela eram
manuais e sem release limpa) e primeiro cuja variavel independente e a **DAG 1**:
o branch `fix/docling-titulo-tabela-e-fusao` (PR #18) passou a extrair a p. 8
do boletim como **3 tabelas** (Construcao, Aquisicao, Aquisicao e Construcao) onde
antes saia **1 fundida** de 36 linhas. Validacao do Docling:
[eval/docling/resultados/2026-10-titulo-tabela-fusao/RESULTADO.md](../../eval/docling/resultados/2026-10-titulo-tabela-fusao/RESULTADO.md).
Este lote mede o que isso faz **depois** da extracao, na criacao do layout.

### Declarado antes de rodar

- **Documento:** ABECIP maio/2026 (`data-abecip-2026-05.pdf`, `document_id=654f34190fc89bf63e34012b0122c3c8`),
  um PDF so (os meses sao parecidos). Contrato `abecip v2.3.0`.
- **Variavel independente:** a extracao. Mesmo codigo, mesmo contrato, mesmos
  prompts (`--verificar` = 18 iguais, 0 divergentes) nas duas releases.
  - `exp-abecip-docling-antigo`: DAG 3 em `criacao_inicial_layout` sobre a extracao de 31/08
    (`dag_detecta_pdf_e_extrai__abecip__2026-05__20260831T154401Z`, tabela fundida).
  - `exp-abecip-docling-novo`: DAG 3 nos mesmos moldes sobre extracao refeita agora, com o
    runner do Mac Studio no codigo do branch (3 tabelas).
- **Pareamento:** o comparador pareia por `(document_id, etapa, execution_id da extracao)`. A
  extracao nova tem outro `execution_id` por construcao, entao nao ha par: comparar com
  `--sem-pareamento` (1 documento de cada lado, mesma composicao).
- **Hipotese (a verificar, nao ha codigo novo neste lote):** o resolvedor sabe juntar varias
  tabelas fisicas numa colecao (`linhas_de_tabelas`, com `fontes`), e os layouts historicos da
  ABECIP dos meses de 3 tabelas ja o usam, mas o fallback nao: `SupportedMappingOrigin`
  (`domain/fallback/models.py`) nao o lista e os prompts nao o citam. Logo, com a extracao nova a
  DAG 3 so consegue mapear `por_modalidade_e_instituicao` para **uma** das tres tabelas, e
  `assinatura_resolvido_observacoes_corretas` cai em relacao a antiga.
- **Medicao previa sem LLM** (layout publicado v2.5.0 resolvido offline sobre as duas extracoes):
  `por_modalidade_e_instituicao` 30 linhas (antiga) x 9 (nova), as outras quatro colecoes iguais;
  `assinatura_resolvido_observacoes_corretas` 0,918 x 0,590.
- **Metrica-alvo (nova, desta release):** `assinatura_resolvido_observacoes_corretas` (e
  `_erradas`, `_ausentes`): confere o `schema_saida_resolvido` da revalidacao com o gabarito
  curado contra o PDF (`eval/gabaritos/654f34190fc89bf63e34012b0122c3c8.json`, 61 observacoes:
  30 de `por_modalidade_e_instituicao`, 16 da serie anual, 5 de cada uma das tres series
  mensais; transcritas da imagem, com a soma das linhas fechando com o TOTAL de cada tabela da
  p. 8). As metricas `assinatura_f*` nao servem aqui: medem uma linha e uma coluna por
  observacao, e a ABECIP e de colecoes. Como nasce nesta release, **nao ha delta**: le-se o
  valor absoluto contra o gabarito.
- **Guardas:** `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`,
  `assinatura_resolvido_observacoes_corretas` (guarda nova: valor publicado errado ou perdido
  nao tem conserto depois).
- **Datasets Langfuse:** nenhum item da ABECIP existia nos 4 datasets (populados em 05/09, antes
  do fallback dela em 17/09). Criado `e2e-gabarito::abecip::654f...` em `atlas-e2e-regressao`
  com a saida esperada curada; `popular_datasets_langfuse_atlas.py --so-gabaritos`.
- **Ponteiro:** a DAG 3 publica uma versao minor do layout se a revalidacao aprovar, para as
  duas releases. Rodar a antiga primeiro: o ponteiro termina na versao gerada sobre a extracao
  nova, e as demais versoes ficam no MinIO.

### Resultado (21/10, `exp-abecip-docling-novo` contra `exp-abecip-docling-antigo`, 1 documento, `--sem-pareamento`)

Ambas limpas (1 `atlas.fallback` + 1 revalidacao, commit `9175e34`, arvore limpa, prompts 18 iguais). A
extracao nova so valeu na segunda tentativa: a primeira reextracao pela DAG 1 saiu com a tabela fundida
(36 linhas) porque o runner do Mac Studio nao estava no codigo do PR #18; refeita depois de o usuario
atualizar o runner, a p. 8 saiu em `table005` (10 linhas), `table006` (11) e `table007` (12).

| metrica | antigo (fundida) | novo (3 tabelas) |
| --- | --- | --- |
| `assinatura_resolvido_observacoes_corretas` (guarda) | 0,918 (56 de 61) | **0,639 (39 de 61)** |
| `assinatura_resolvido_observacoes_ausentes` | 4 | **22** |
| `assinatura_resolvido_observacoes_erradas` | 1 | 0 (artefato: a modalidade com o erro nao foi mapeada) |
| `por_modalidade_e_instituicao`: corretas / erradas / ausentes | 27 / 1 / 2 | **10 / 0 / 20** |
| serie anual, serie mensal, saldos, captacoes (corretas de 16, 5, 5, 5) | 16, 5, 4, 4 | 16, 5, 4, 4 |
| `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`, `revalidacao_aprovada` | 1, 1, 1 | 1, 1, 1 |
| tokens / duracao / tentativas | 46.005 / 368 s / 5 | 48.466 / 378 s / 5 |

- **Hipotese confirmada.** Na release nova a LLM mapeou `por_modalidade_e_instituicao` so para
  `table007` (Aquisicao e Construcao, rotulada `total`, linhas 0-11): 11 instituicoes de 30. As tabelas
  Construcao (9) e Aquisicao (10) ficaram de fora, **sem erro**. O candidato foi valido e publicado
  (`v2.7.0`).
- **Teto sem LLM.** Resolvendo a extracao nova com o mesmo layout, trocando so `por_modalidade_e_instituicao`
  por `linhas_de_tabelas` com 3 fontes (`table005` linhas 0-8, `table006` 0-9, `table007` 0-10), o valor
  volta a **0,918**, igual ao do antigo. O dado esta todo na extracao; falta o fallback saber pedir o
  mapeamento. Referencia: layouts historicos `periodo=2025-10/v2.4.0` (meses que ja saiam com 3 tabelas).
- **As guardas de producao nao enxergam isso.** `e2e_apto_para_bronze`, a cobertura de obrigatorios e a
  aprovacao da revalidacao ficaram em 1: o campo obrigatorio existe e esta preenchido (com 11 de 30 linhas).
  So o gabarito acusa. Vale para qualquer colecao parcial.
- **Rotulo de cada regressao:** `observacoes_corretas`/`ausentes` = **real** (valor publicado perdido), com causa
  mecanica no que a extracao muda (`SupportedMappingOrigin` nao lista `linhas_de_tabelas`; os prompts nao o
  citam). `erradas` "melhorou" = **artefato de medicao** (a linha errada, BANCO DO BRASIL com `686`, esta numa
  tabela que deixou de ser mapeada). Tokens (+5 %) e duracao (+3 %) = **ambiente/variancia**, mesma contagem
  de tentativas.
- **Defeitos que nao dependem da extracao nova** (iguais nas duas releases, ficam fora do delta): erros de OCR
  na p. 8 (`BANCO DOBRASIL` em 2 tabelas, `686` no lugar de `989`; `eval/docling/PENDENCIAS.md` P10 e P11) e
  layout da LLM lendo a poupanca a partir da linha 1, o que pula Jan/2026 em `saldos_mensais` e
  `captacoes_liquidas_mensais` (2 observacoes).
- **Medicao previa confere:** o layout vigente antes do lote (`v2.5.0`) resolvido offline dava 0,918 / 0,590;
  a LLM na release antiga repetiu o mesmo mapeamento (0,918).

**Veredito.** A mudanca do Docling esta certa para a extracao (validada contra o PDF em 20/10) e **nao se
reverte aqui**, mas a ABECIP piora de ponta a ponta enquanto o fallback nao gerar `linhas_de_tabelas`:
guarda `assinatura_resolvido_observacoes_corretas` reprovada. Proximo passo proposto, uma release propria (nao
feita neste lote): incluir `linhas_de_tabelas` em `SupportedMappingOrigin`, no validador de candidato e nos
prompts de unidade, e medir contra este gabarito (alvo: `assinatura_resolvido_observacoes_corretas` >= 0,918 na
extracao nova; guardas: as de producao mais `assinatura_f3_arquivo_origem_correto` nos documentos de bancos e
construtoras). O comparador cru nao reprova nada em bancos e construtoras por causa deste lote: nao os tocou.

**Ponteiros apos o lote.** `layouts/abecip/abecip/current.json` = `v2.7.0` (gerado sobre a extracao nova,
0,639). Versoes `v2.5.0` (manual de 17/09), `v2.6.0` (release antiga, 0,918 na extracao antiga) e `v2.7.0` ficam no
MinIO. Voltar para `v2.6.0` nao conserta: ele resolve a extracao nova em 9 de 30 linhas (medido offline para
`v2.5.0`, mesmo mapeamento). Nenhum ponteiro foi mexido; decisao do usuario.

**Pendencias.** (1) release do fallback acima; (2) o layout da LLM pula a primeira linha de dados da poupanca
(item de ancoragem de linha/indice, fora do escopo); (3) P10/P11 (OCR) em `eval/docling/PENDENCIAS.md`; (4) antes de
processar o proximo mes da ABECIP, o layout vigente (`v2.7.0`) cobre so 11 de 30 linhas da p. 8; (5) o gabarito
cobre um documento (maio/2026) e checa as series pelo valor, sem contexto de periodo.


## Lote 14: o fallback passa a gerar `linhas_de_tabelas` + metrica de tabelas sem mapeamento (`exp-fallback-linhas-de-tabelas`, 21/10)

Resposta ao resultado do lote 13: com a pagina das modalidades da ABECIP em tres tabelas, a LLM so
mapeou uma (11 de 30 linhas) porque o candidato nao tinha como descrever uma colecao vinda de varias
tabelas, e nenhuma metrica de producao acusou.

### Declarado antes de rodar

- **Itens (dois, fechados juntos):**
  1. **Vocabulario.** `linhas_de_tabelas` (uma instrucao com `fontes`, uma por tabela) passa a ser aceito pelo
     modelo do candidato (`SupportedMappingOrigin`), pelo validador (cada fonte exige `arquivo_origem` e segue as
     regras de campos da `linhas_de_tabela`; a colecao inteira dispensa filtro no path) e pelos tipos de
     evidencia do contrato; o resolvedor ja o lia. Tres blocos de prompt dizem quando usa-lo (varias tabelas
     para a mesma colecao) e o exemplo de formato da unidade traz o tipo: `unit-mapping-estrutura`,
     `unit-mapping-artefatos` e `comum-contrato`. Os blocos `candidato-*` (fluxo sem unidades) nao mudam.
  2. **Visibilidade.** Duas metricas de producao, sem gabarito, emitidas no trace do fallback:
     `selecao_tabelas_sem_mapeamento` (tabelas que a selecao escolheu e nenhuma instrucao do layout cita;
     menor e melhor) e `selecao_tabelas_mapeadas` (fracao; maior e melhor). Reproduzidas sobre os artefatos do
     lote 13: 0 / 1,000 no `antigo` e **2 / 0,667 no `novo`** (`table005` e `table006`). Sao diagnosticas, nao
     guardas e nao viram gate nesta release. Linhas de dados cobertas por tabela nao foram usadas: faixas
     parciais sao legitimas (tabelas com meses sem valor, linhas de total), o que a tornaria ruidosa.
- **Hipotese:** com o tipo disponivel, a LLM usa uma fonte por tabela e a ABECIP volta ao nivel da extracao antiga.
- **Metrica-alvo:** `assinatura_resolvido_observacoes_corretas` da ABECIP maio/2026 (extracao nova,
  `...20261021T112000Z`) de **0,639 para >= 0,918** (teto medido sem LLM com o mesmo layout trocando so a colecao
  das modalidades: 0,918). Secundaria: `selecao_tabelas_sem_mapeamento` 2 -> 0.
- **Guardas:** `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`, `revalidacao_gate_efetivo`,
  `validacao_cobertura_de_regras`, `assinatura_resolvido_observacoes_corretas` e, no lote de 10 documentos,
  `assinatura_f0_selecao_revocacao`, `assinatura_f1_cobertura_obrigatorios`,
  `assinatura_f3_arquivo_origem_correto`, `avaliacao_revocacao`. Os prompts sao comuns a todos os dominios, entao o
  lote de bancos e construtoras e obrigatorio para provar que nao regrediu.
- **Etapas:** (1) ABECIP sozinha, base `exp-abecip-docling-novo` (mesmo `execution_id` da extracao: pareamento
  valido, sem `--sem-pareamento`); (2) so se o alvo subir, o lote de 10 documentos, base
  `exp-gate-e-ancoragem-linha` (ultima base aprovada de 10 documentos).
- **Prompts publicados** (`--empurrar`; antes: 15 iguais, 3 divergentes, os 3 acima): `comum-contrato` v8 -> v9,
  `unit-mapping-estrutura` v2 -> v3, `unit-mapping-artefatos` v2 -> v3.
- **Ressalva de atribuicao.** O exemplo novo do prompt usa `linha_inicial: 0`, enquanto os dois exemplos antigos de
  `linhas_de_tabela` usam 1. Isto pode mexer no deslocamento de linha que a LLM faz na poupanca (Jan/2026 pulado,
  item 3 deste plano): se a metrica de poupanca mudar nesta release, nao e atribuivel so ao item 1.
- **Fora desta release:** OCR (P10 e P11), indice de linha (item 3), regras de deteccao de mudanca geradas
  automaticamente. Tests: 15 novos em `test_linhas_de_tabelas_no_fallback.py` (um deles roda o validador completo
  com o contrato real da ABECIP) e 4 em `test_observability_metrics.py`; todos provados por mutacao.

### Resultado (21/10, ABECIP contra `exp-abecip-docling-novo`; guarda de 4 documentos contra `exp-fase2-item24-titulo`)

Release limpa: 5 `atlas.fallback` (ABECIP, Cury, Direcional, Santander, Itau) + o `__r2` do Itau, commit `9277545`, arvore
limpa, prompts 18 iguais. O harness foi rodado uma vez para a ABECIP e uma vez para os outros 4 (`--entidade`, opcao
nova que evita duplicar scores) e uma vez para o trace do `__r2` (`--trace`, tambem nova).

**ABECIP (alvo).** Pareada por `execution_id` (mesma extracao do lote 13): `assinatura_resolvido_observacoes_corretas`
**0,639 -> 0,951** (58 de 61); `por_modalidade_e_instituicao` 10/0/20 -> 27/1/2 (corretas/erradas/ausentes); a LLM usou
`linhas_de_tabelas` com as tres fontes e as faixas certas (0-8, 0-9, 0-10). `selecao_tabelas_sem_mapeamento` 2 -> **0**
(a metrica nova funciona em producao). Tentativas 5 -> 4, duracao 378 -> 306 s. Os 3 que faltam sao o OCR (P10 e P11).
Regressoes do comparador, todas sem consequencia: `erradas` 0 -> 1 e **artefato de medicao** (a linha com `686` em vez de
`989` voltou a ser mapeada, antes a tabela inteira ficava de fora); tokens +12 % e **ambiente/prompt maior**, com menos
tentativas. A poupanca deixou de pular Jan/2026 (saldos e captacoes 4/5 -> 5/5): efeito provavel do exemplo novo
`linha_inicial: 0`, a ressalva de atribuicao declarada; **nao e atribuivel so ao item 1**. Ponteiro `abecip` = `v2.8.0`.
Foi uma execucao so: a variancia da LLM nao foi medida.

**Guarda (os prompts sao comuns a todos os dominios).** O comparador cru **reprova** (`e2e_apto_para_bronze`
1,00 -> 0,75, `assinatura_f1_cobertura_obrigatorios`, `assinatura_f3_arquivo_origem_correto`), mas a diferenca e um
documento so:

| documento | guardas contra a base | valores resolvidos | leitura |
| --- | --- | --- | --- |
| Cury | identicas | identicos (33 folhas) | sem efeito |
| Direcional | identicas | identicos (33 folhas) | sem efeito |
| Santander | identicas | 1 de 67 difere: `margem_financeira_com_mercado` 2T26, base `718`, novo `-718` | **novo certo**: o PDF mostra `(718)`; vem do normalizador de sinal contabil de 30/09, nao desta release |
| Itau | `e2e_apto_para_bronze` 0 | nao publicou | **ambiente**, ver abaixo |

- **Itau (`indicadores_monetarios`)**: 4 tentativas no original e 4 no `__r2`, todas com `finish_reason: "length"` e
  "conteudo nao e JSON valido": a resposta e cortada no teto de `FALLBACK_LLM_FRAGMENT_MAX_TOKENS=15000` (reasoning +
  conteudo de uma unidade com mais de 100 chaves de saida). Nenhuma tentativa traz `linhas_de_tabelas`; o conteudo e a
  lista de indicadores em `celula_de_tabela`. E o padrao ja registrado (lote 8: 2 erros e 1 sucesso; outra release: 4 erros
  seguidos; lote 11: redisparo limpo). `indicadores_percentuais` falhou no original (resposta vazia e recusa da
  ancoragem por sinonimo, item 3.2) e passou de primeira no `__r2`: variancia. **Rotulo: ambiente (limite de tokens
  pre-existente).** Ressalva: 8 de 8 e mais seguido que o historico e **nao ha controle** com os prompts antigos, entao
  nao esta descartado que o texto novo empurre o reasoning para cima. Um controle custa um redisparo com os blocos antigos
  republicados; nao foi feito.
- **Ponteiros apos o lote:** `abecip` v2.8.0, `cury` v1.14.0, `direcional` v1.14.0, `santander` v1.16.0 (todos publicados
  por esta release; equivalentes a base nas metricas), `itau` v1.11.0 (inalterado). Nenhum voltou.

**Veredito: aprovada pelo usuario em 21/10, com uma ressalva aberta (Itau).** O alvo subiu e a unica guarda que caiu tem causa
mecanica conhecida e anterior a esta release. O lote de 10 documentos nao foi rodado por inteiro (decisao do usuario): foram 4 na
primeira etapa e, depois, as 3 construtoras principais que faltavam (complemento abaixo). Cyrela, EZTEC e MRV nao foram medidas.

**Pendencias.** (1) Itau: o limite de tokens por fragmento e a causa de fundo, e a correcao do plano e a chamada de
ancoragem plana (o codigo monta, a LLM responde curto) ou o orcamento; a proposta de faixas e tabelas irmas pelo codigo
vai na mesma direcao. (2) Medir a variancia da LLM na ABECIP (varias execucoes). (3) Item 3 (indice de linha): a poupanca
ja nao pula Jan/2026, mas por efeito de um exemplo; a correcao que dura e o codigo propor a faixa. (4) OCR (P10 e P11).

### Complemento (21/10): Plano&Plano, Pacaembu e Tenda

Pedido do usuario depois do resultado acima: as construtoras principais sao Plano&Plano, Pacaembu, Direcional, Tenda e Cury; Cury e
Direcional ja estavam medidas. Rodadas as tres que faltavam, mesmas condicoes (rotulo `exp-fallback-linhas-de-tabelas`, commit
`9277545`, `document_id` e `execution_id` da base), pontuadas so elas com `--entidade` (117 scores, sem duplicar os dos outros).

| documento | guardas contra `exp-fase2-item24-titulo` | valores resolvidos | ponteiro |
| --- | --- | --- | --- |
| Plano&Plano | identicas | identicos (33 de 33 folhas) | v1.15.0 |
| Pacaembu | identicas | identicos (33 de 33 folhas) | v1.14.0 |
| Tenda | identicas | identicos (33 de 33 folhas) | v1.14.0 |

Com Cury e Direcional, as **5 construtoras principais** ficam com guardas e valores resolvidos identicos a base, sem diferenca alguma
em folha. O comparador cru sobre as 7 execucoes pareadas continua reprovando, e a conta fecha com um documento so:
`e2e_apto_para_bronze` 0,857 = 6 de 7 aprovados, e o que falha e o Itau (teto de tokens, acima). Duracao e tentativas maiores no
agregado vem das 8 tentativas do Itau; os tokens por execucao caem (-8 %). Nao ha regressao em nenhum documento que publicou.

**Ainda nao medidas:** Cyrela (CYRE3), EZTEC (EZTC3) e MRV, que nao estavam entre as principais indicadas.


## Lote 15: ABECIP em varios meses, extracao nova + fallback novo (`exp-abecip-varios-meses`, 21/10)

Pergunta do usuario depois da aprovacao do lote 14: o resultado de maio/2026 vale para os outros meses, cada um com
tabelas de tamanhos e posicoes diferentes, e o deslocamento de linha da poupanca (Jan/2026 pulado em 3 de 3 geracoes
antigas, lido na ultima) aparece de novo?

### Declarado antes de rodar

- **Documentos:** os 9 outros meses da ABECIP no MinIO (2025-10, 2025-11, 2025-12, 2026-01, 2026-02, 2026-03, 2026-04,
  2026-06, 2026-07), cada um **reextraido agora** pela DAG 1 no runner com o codigo do PR #18 (todos com
  `should_trigger_dag2=false`: a DAG 2 nao e acionada). Sem a reextracao o teste mediria a extracao antiga, que fundia a
  p. 8 em 7 de 11 meses. Maio/2026 ja tem a rodada do lote 14.
- **Variavel independente:** o mes (estrutura do documento). Mesmo codigo (`beb4025`), mesmos prompts (18 iguais),
  mesmo contrato `abecip v2.3.0`, DAG 3 em `criacao_inicial_layout` (um run por mes, rotulo `exp-abecip-varios-meses`).
- **Hipotese:** o fallback gera, em todos os meses, um layout que cobre as tres tabelas das modalidades e le as series sem
  pular a primeira linha de dados.
- **Como se mede sem gabarito lido no PDF de cada mes.** O gabarito curado existe so para maio (61 observacoes lidas da
  imagem) e ler os outros nove nao cabe. Em cada mes sao verificadas propriedades que o proprio documento garante,
  calculadas direto das tabelas extraidas e do layout (`eval/abecip/verificar_colecoes.py`):
  1. **cobertura de linhas:** a faixa mapeada de cada tabela comeca na primeira linha de dados, nao inclui a linha de
     total e nao deixa linha de dados de fora; nenhuma tabela escolhida fica sem mapeamento;
  2. **soma = TOTAL:** a soma das instituicoes de cada tabela de modalidade bate com a linha TOTAL da mesma tabela
     (acusa digito errado de OCR ou linha perdida);
  3. **identidade entre tabelas:** Aquisicao e Construcao = Construcao + Aquisicao, por instituicao;
  4. **semantica da coluna:** campo de unidades vem de coluna cujo cabecalho fala de unidades, campo de volume de
     coluna com R$, e mensal x acumulado no ano coincide com o cabecalho.
  Isto mede **consistencia**, nao verdade absoluta: um erro que o PDF e o layout repetem de forma coerente nao aparece.
  Maio serve de calibracao (os defeitos conhecidos, `686` x `989` e `BANCO DOBRASIL`, precisam ser acusados).
- **Metricas de producao e guardas:** `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`,
  `selecao_tabelas_sem_mapeamento` (alvo 0), tentativas e tokens. Nao ha base pareavel (primeira rodada de cada mes sob
  esta versao): leitura por valor absoluto, sem delta.
- **Medida adicional sem LLM:** o layout vigente de maio (`v2.8.0`) resolvido offline sobre a extracao nova de cada mes,
  que e o que a DAG 2 faria em producao no mes seguinte (o layout carrega o rotulo de periodo e faixas de maio).
- **Fora desta release:** OCR (P10 e P11), detector de faixas pelo codigo, valores de bancos e construtoras.

### Resultado (21/10, 9 meses, extracao nova + fallback do lote 14)

Release: 9 `atlas.fallback` + 9 revalidacoes, commit `6682a5c` (marcado `arvore_suja`: so `eval/abecip/verificar_colecoes.py` foi
ajustado depois do commit, `src/` identico), prompts 18 iguais. As DAGs 3 rodaram **em serie** (a numeracao de versao do layout
colide com runs simultaneos da mesma entidade: o segundo e recusado na publicacao). Harness uma vez (54 scores `assinatura_f1_*`;
so maio tem gabarito, os outros 8 meses ficam sem as metricas de ancoragem e de valor resolvido).

**Producao.** `e2e_apto_para_bronze` 8 de 9; `selecao_tabelas_sem_mapeamento` = 0 nos 9; 4 a 5 tentativas, 47 a 59 mil tokens e 3 a 8
min por mes. O 2026-07 foi reprovado (`apto_para_bronze` 0, cobertura de obrigatorios 0,8) e nao publicou.

**Verificador** (`eval/abecip/verificar_colecoes.py`; consistencia interna, nao verdade absoluta):

| mes | itens por_modalidade | alertas | `TOTAL` como instituicao | comeca em 1 / pula Jan | soma != TOTAL | layout |
| --- | --- | --- | --- | --- | --- | --- |
| 2025-10 | 30 | 5 | nao | `serie_mensal` lida da tabela **anual** (comeca na linha 15) | sim, 3 tabelas, 10x | v2.9.0 |
| 2025-11 | 30 | 5 | nao | poupanca pula Jan | sim | v2.10.0 |
| 2025-12 | 33 | 7 | **sim** | nao | sim, 10x | v2.11.0 |
| 2026-01 | 29 | 6 | **sim** | nao | sim (pequeno) | v2.12.0 |
| 2026-02 | 26 | 3 | nao | poupanca pula Jan | nao | v2.13.0 |
| 2026-03 | 29 | 5 | **sim** | nao | nao | v2.14.0 |
| 2026-04 | 29 | 1 | nao | nao | nao (so celulas de OCR) | v2.15.0 |
| 2026-06 | 30 | **0** | nao | nao | nao | v2.16.0 |
| 2026-07 | **0** | 12 | sim | **sim, em tudo** | (consequencia da faixa) | nao publicado |

- **Hipotese, em partes.** (a) *Cobertura das tres tabelas*: **confirmada nos 9 meses** (e em maio): `linhas_de_tabelas` em todos, nenhuma
  tabela escolhida sem uso, nenhum mes perdeu modalidade, apesar de os indices mudarem (`005-007` x `006-008`) e das tabelas terem de 7
  a 14 linhas. (b) *Ler sem pular a primeira linha*: **nao confirmada**: 3 de 9 meses comecam na linha 1 (2025-11, 2026-02, 2026-07);
  o "lido" do lote 14 era amostra de 1.
- **2026-07 (pior caso).** A LLM contou a partir de 1 em todas as colecoes: faixas `(1,12)`, `(1,13)` e `(1,14)` para tabelas de 12, 13 e 14
  linhas (indices 0-11, 0-12, 0-13). O resolvedor descarta, sem erro, a faixa cujo fim passa da ultima linha
  (`end >= row_count`), a colecao sai vazia, o obrigatorio nao resolve e a revalidacao nao aprova. O pipeline **falhou seguro**
  (nao publicou), mas o defeito e o indice, e hoje ele e silencioso.
- **`TOTAL` publicado como se fosse instituicao** em 4 de 9 meses (2025-12, 2026-01, 2026-03 e 2026-07): 3 itens falsos por mes, um por
  modalidade (em 2025-12, "TOTAL" com 49.586 unidades). Em maio nao ocorreu.
- **Dados com erro de OCR em 5 dos 9 meses**, alguns de **10x** (`3.159.7` publicado como 31.597 em 2025-10; `9.447.9` como 94.479 e
  `1.563.6` como 15.636 em 2025-12): o ponto no lugar da virgula, com milhar, e lido como separador de milhar. A regra soma = TOTAL
  acusou todos.
- **Retratacao.** O alerta de coluna do 2026-03 (captacao lendo "Variacao do Saldo") **nao e do layout**: o dado da coluna 11 e a captacao
  (-18.807, igual a maio); o que esta errado e o **cabecalho** que o Docling atribuiu a essa coluna.
- **Titulo do Docling (2025-10).** O cabecalho "2 - SBPE: FINANCIAMENTOS..." nao foi detectado como secao; acima da `table004` so ha
  a nota `**(Depositos-Retiradas)`, que a regra de titulo escolheu. A extracao antiga dava o titulo generico da pagina. Os dois
  estao errados; o novo e mais enganoso. Efeito observado: `serie_mensal_sbpe` mapeada para a tabela anual.

**Teste sem LLM: reuso do layout de maio (`v2.8.0`) em cada mes** (o que a DAG 2 faria em producao no mes seguinte). Resolve sem erro em
todos, mas so o **2026-06 (mesma numeracao de tabelas de maio) tem 0 alertas**; nos outros 8 meses ha de 13 a 16 alertas, a serie anual
sai vazia em 8 de 9 e as modalidades saem de tabelas erradas (2025-10 a 2025-12) ou incompletas (2026-01 a 2026-04: 20 itens em vez de 29
ou 30). Como os layouts gerados saem com `regras_deteccao_mudanca` vazia, a DAG 2 declararia `compativel` e publicaria dado errado.
**Um layout por indice de tabela nao serve de um mes para o outro.**

**Ponteiros apos o lote.** `layouts/abecip/abecip/current.json` = `v2.16.0` (o do 2026-06, o unico limpo); versoes `v2.9.0` a `v2.15.0` guardadas,
uma por mes; 2026-07 nao publicou; `v2.8.0` (maio) e `v2.7.0` anteriores. Nenhum ponteiro foi mexido; decisao do usuario.

**Veredito.** O lote 14 se sustenta (cobertura das tres tabelas em 9 de 9), mas este lote mostra que o resultado de maio escondia defeitos
de **posicao** que a LLM escolhe e varia de mes para mes (faixa que inclui total, que comeca em 1, tabela errada), e que erros de OCR
chegam a dado 10x errado sem alerta. **Nao esta "tudo certo" para publicar mes a mes sem revisao.**

**Pendencias.** (1) Detector no codigo de faixas de dados, linha de total e tabelas irmas; o verificador vira o teste de aceitacao (meta: 0
alertas de cobertura nos 9 meses). (2) `soma = TOTAL` e celulas suspeitas como alerta/validacao de producao. (3) Resolvedor: faixa fora
da tabela deve ser erro explicito, nao descarte silencioso. (4) Reuso entre meses: identificar a tabela pelo titulo/cabecalho em vez do
indice, ou regras de deteccao de mudanca no layout. (5) Docling: `PENDENCIAS.md` P12 (titulo perdido, escolhe nota de rodape), P13
(cabecalho trocado no 2026-03) e extensao de P11 (separador decimal). (6) Decidir o ponteiro (hoje `v2.16.0`). (7) OCR, adiado.



## Lote 16: as linhas da tabela inteira passam a ser decididas por codigo (`exp-faixas-por-codigo`, 21/10)

Resposta ao lote 15: a LLM erra a contagem de linhas de um jeito diferente a cada mes (linha `TOTAL` publicada como
instituicao em 4 de 9, faixa comecando em 1 e pulando a primeira linha em 3 de 9, colecao vazia em julho porque as faixas
passavam do fim). Decisao do usuario: quando a instrucao le a tabela como um todo, quem diz de que linha a que linha vai e
o codigo; a LLM segue escolhendo tabela, coluna de cada campo e valores fixos. Nada especifico da ABECIP no codigo ou no
prompt, e nada de regra no contrato: linha de total e dado calculado e a plataforma so coleta dado bruto.

### Declarado antes de rodar

- **Itens (commit `4675ccf`, um so mecanismo):**
  1. `table_row_ranges.data_row_ranges`: faixas das linhas de dados de uma tabela, sem cabecalho, sem titulo de bloco,
     sem linha de total/subtotal (reconhecida pelo rotulo, sem somar nada) e so com linhas que tem valor numerico nas
     colunas que a instrucao le (evita meses futuros vazios). Sem faixa na instrucao `linhas_de_tabela` /
     `linhas_de_tabelas` (por fonte), o codigo preenche `linha_inicial`/`linha_final` (varias faixas viram `segmentos`
     que levam os `valores_por_segmento`) depois que o fragmento passa na validacao; `faixas_por_codigo.json` registra
     quem decidiu cada instrucao. Faixa explicita da LLM (parte da tabela, ex.: anos completos da serie anual) nao e tocada.
  2. Validador: faixa explicita que passa da ultima linha, ou invertida, e recusada com o tamanho da tabela (antes o
     resolvedor a descartava em silencio e a colecao saia vazia). Roda no ciclo de reparo da LLM.
  3. Prompt: tabela inteira nao declara faixa; parte da tabela conta de 0, `linha_final` inclusiva. Os exemplos antigos
     usavam `linha_inicial: 1`. Blocos publicados (`--empurrar`; antes: 16 iguais e 2 divergentes, exatamente estes):
     `unit-mapping-estrutura` v3 -> v4 e `candidato-estrutura` v1 -> v2.
- **Hipotese:** com o codigo contando as linhas, o layout inicial da ABECIP deixa de depender do mes: nenhum `TOTAL`
  como instituicao, nenhuma primeira linha pulada, nenhuma faixa alem do fim, nenhum mes futuro vazio na serie mensal.
- **Previsao offline (sem LLM)**, trocando so as faixas dos layouts do lote 15 (`eval/abecip/simular_faixas_por_codigo.py`):
  0 alertas de cobertura nos 9 meses (antes 1 a 8 por mes); julho de 0 para 36 itens; maio mantem 0,951 no gabarito. Os
  alertas que restam sao de OCR (soma = TOTAL, identidade) e o cabecalho trocado de 2026-03 (P13).
- **Metrica-alvo (ABECIP, 10 documentos: maio + 9 meses, em serie):** `eval/abecip/verificar_colecoes.py` com **0 alertas de
  cobertura e 0 de itens vazios** em todos os meses (a checagem de itens vazios entra agora no verificador: nos lotes 14 e
  15 acusa maio 7 de 12, 2026-03 9 de 12, 2025-11 e 2026-02 em saldos/captacoes, 2026-07 1 de 7); `e2e_apto_para_bronze`
  = 1 nos 10 (julho publica); maio com `assinatura_resolvido_observacoes_corretas` >= 0,951.
- **Guardas:** `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`, `revalidacao_gate_efetivo`,
  `validacao_cobertura_de_regras`, `assinatura_resolvido_observacoes_corretas`, `selecao_tabelas_sem_mapeamento`.
- **Etapas:** (1) ABECIP sozinha, DAG 3 em serie (a mesma entidade em paralelo colide na numeracao de versao). Bases:
  maio contra `exp-fallback-linhas-de-tabelas`, os 9 meses contra `exp-abecip-varios-meses`; o `execution_id` da extracao e o
  mesmo, entao o pareamento vale. (2) So se a etapa 1 passar, todas as outras entidades com layout (17), cada uma contra a
  ultima release que a mediu: Cury, Direcional, Plano&Plano, Pacaembu, Tenda e Santander contra
  `exp-fallback-linhas-de-tabelas`; Cyrela, EZTEC, MRV e Itau contra `exp-fase2-item24-titulo`; Petrobras, Prio, Vale,
  Gerdau, CSN, Renner e Magalu contra `exp-correcoes-contexto-opcional-e-escala`. Criterio: guardas e valores resolvidos
  identicos a base; qualquer diferenca recebe um rotulo (real, medicao ou ambiente) depois de comparar o mapeamento e
  redisparar com `__r2`.
- **Ressalva de atribuicao.** O codigo novo so age em instrucoes de tabela inteira, que so a ABECIP usa hoje; nas demais
  entidades (celula e cabecalho) ele e inerte. O que pode mudar nelas e o texto do bloco `unit-mapping-estrutura`, comum a
  todas, e a variancia da LLM: por isso a etapa 2 existe e compara o mapeamento, nao so o resultado.
- **Ponteiros antes do lote** (`current.json`): abecip v2.16.0, itau v1.11.0, santander v1.16.0, cury v1.14.0, cyre3 v1.1.0,
  direcional v1.14.0, eztc3 v1.13.0, mrv v1.12.0, pacaembu v1.14.0, plano-plano v1.15.0, tenda v1.14.0, petrobras v1.2.0,
  prio v1.1.0, csn v1.2.0, gerdau v1.2.0, vale v1.2.0, mglu v1.2.0, renner v1.2.0. Cada run que aprova publica uma versao
  nova e move o ponteiro; voltar e decisao do usuario.
- **Fora desta release:** OCR (P10, P11, rotulos de mes lidos como `imr`/`1no`/`m`), serie anual como sub-bloco (a faixa
  continua da LLM; ideia: rotulo inicial e final em vez de indice), identificar a tabela por titulo, resolver em tempo
  de resolucao em vez de na criacao do layout.

### Tentativa 1 (`exp-faixas-por-codigo`): o mecanismo nao ativou; interrompida apos 2 documentos

Rodados maio e 2025-10 (o resto da serie foi cancelado ao ver o resultado de maio). **Em maio, as 7 instrucoes de tabela vieram com
faixa da LLM (`faixa_da_llm` em `faixas_por_codigo.json`) e o codigo nao preencheu nenhuma.** A instrucao nova esta na entrada da
LLM (`entrada_llm_fragmento_layout_signature.json`) e ela declarou `faixas_linhas` mesmo assim: pedir no prompt nao basta. Maio
saiu certo (verificador: 2 alertas, os dois de OCR; a serie mensal veio com `0 a 4`, certa, e no lote 14 tinha vindo `0 a 11`), mas
por acerto da LLM, nao pelo mecanismo; 2025-10 nao foi avaliado. Ponteiro da ABECIP: v2.16.0 -> **v2.18.0** (maio v2.17.0,
2025-10 v2.18.0). Rotulo `exp-faixas-por-codigo` fica sem comparacao.

### Tentativa 2 (`exp-faixas-rotulos`): o codigo impoe a regra

Declarado antes de rodar. Mesma hipotese, metrica-alvo, guardas, etapas, bases e ponteiros de antes da secao acima; muda o mecanismo
(commit `fa1b8d2`):

- Nos escopos de criacao, a **faixa numerica da LLM so vale se coincidir com as linhas de dados** que o codigo calcula. Se divergir
  (linha de total, primeira linha pulada, linha sem valor nas colunas lidas, alem do fim), o validador recusa no ciclo de reparo da
  LLM (3 tentativas por unidade) com a diferenca linha a linha e o caminho certo. Na correcao parcial o layout base e preservado;
  so o que o resolvedor descartaria em silencio e erro em qualquer escopo.
- **Parte da tabela por rotulo, nao por contagem:** `rotulo_inicial` e `rotulo_final` (primeira celula da primeira e da ultima
  linha da parte); o codigo acha os indices, e rotulo ausente ou repetido volta como erro. E o caso da serie anual, que a tabela
  traz junto com o ano corrente mes a mes e a linha "Em 20XX".
- Prompts publicados: `unit-mapping-estrutura` v4 -> v5, `candidato-estrutura` v2 -> v3, `unit-mapping-artefatos` v3 -> v4
  (o bloco de artefatos pedia "faixas").
- **Previsao offline do validador sobre os 10 layouts ja gerados da ABECIP:** recusa 7 de 7 casos com `TOTAL` como instituicao ou
  faixa alem do fim, os 3 de primeira linha pulada, os 4 de mes futuro vazio na serie mensal, e a serie anual em todos os meses
  (por desenho: passa a ser por rotulo); nao recusa nenhuma faixa que a LLM tinha acertado.
- **Risco declarado:** cada unidade com tabela tende a gastar uma tentativa de reparo a mais na primeira rodada (a LLM declara faixa
  por habito), e uma unidade que nao acatar o erro em 3 tentativas falha e nao publica (falha segura, mas cai a disponibilidade).
  Medir `correction_attempts_used` e `e2e_apto_para_bronze`.

#### Resultado da tentativa 2 (22/10, `exp-faixas-rotulos`, ABECIP maio + 9 meses; commit `fa1b8d2`, prompts v5/v3/v4)

- **O mecanismo ativou em todos os meses.** `faixas_por_codigo.json`: nenhuma instrucao ficou com `faixa_da_llm`; entre 7 instrucoes por mes, de 1 a 7
  foram `faixa_por_rotulos` e as demais `faixa_do_codigo` (a LLM omitiu a faixa depois do erro do validador). Maio: as 7 por rotulos.
- **Verificador (`verificar_colecoes.py`), 10 documentos publicados (julho inclusive):** 0 alertas de cobertura e 0 de itens vazios em todos os meses
  (lote 15: 1 a 8 de cobertura por mes). Itens por modalidade sem `TOTAL`: 30, 30, 30, 26, 26, 26, 29, 30, 30 e **36 em julho** (antes 0).
  Alertas que sobram: soma = TOTAL, identidade e celulas, todos de OCR, mais 3 de coluna (2025-10 duas, 2026-03 uma = P13, cabecalho trocado do Docling).
- **Comparador, 9 meses pareados contra `exp-abecip-varios-meses`:** `e2e_apto_para_bronze` 0,889 -> **1,000**, `resolucao_cobertura_obrigatorios`
  0,978 -> 1,000, tokens -9 %, duracao -35 %. Nenhuma guarda regrediu (codigo de saida 1, nao 2). Regressoes fora de guarda, **custo previsto do
  validador estrito e rotulo "ambiente/custo"**: `fallback_tentativas_llm_total` 4,22 -> 4,44, `llm_acerto_1a_tentativa` 0,946 -> 0,889.
  Maio contra `exp-fallback-linhas-de-tabelas`: tudo estavel; `assinatura_resolvido_observacoes_corretas` 0,951 (erradas 1, ausentes 2: os mesmos OCR).
- **Regressao real, 2025-10: a serie mensal veio da `table003` (saldo da poupanca), colunas de saldo e variacao, nas duas rodadas (`__r2` confirma que nao e
  variancia).** Causa: a selecao de artefatos nao incluiu a `table004` (a mensal de financiamentos, sem titulo no Docling); sobraram a `table003` e a `table005`,
  em que o ano corrente vem aberto mes a mes sob `2025*`, e o rotulo so casava pela primeira celula (`2025*`), nao por `Janeiro`. A LLM largou a `table005`.
  No `__r2` a serie anual ainda saiu com a tabela inteira (26 itens, com `2025*`, 9 meses sem rotulo e `Em 2025`), porque a LLM omitiu a faixa e a omissao e,
  por desenho, tabela inteira: o codigo nao tem como saber que o contrato quer so anos completos.
- **Achado novo do verificador:** a serie anual de 2026-01 publica `2026*` (ano parcial) como ano; ja era assim no lote 15 e nos meses limpos a LLM o deixa de fora.
- **Correcao** (`d8625ed`): o rotulo passa a casar por qualquer celula da linha quando a primeira nao casa; `unit-mapping-estrutura` v5 -> v6. O verificador
  ganhou a checagem de serie anual (so anos completos). Ponteiro da ABECIP apos a tentativa 2: ver tentativa 3.

### Tentativa 3 (`exp-faixas-rotulos-2`): mesma hipotese, ABECIP inteira de novo com a correcao de rotulos

Declarado antes de rodar: codigo `d8625ed`, `unit-mapping-estrutura` v6 (os outros blocos como na tentativa 2). Os 10 documentos em serie, mesmas bases e metas;
acrescenta-se a meta **0 alertas de serie anual** no verificador. Bases: maio contra `exp-fallback-linhas-de-tabelas`, os 9 meses contra `exp-abecip-varios-meses`.
Esta e a rodada que vale como medicao final da ABECIP; so depois dela vao as outras 17 entidades, sob o mesmo rotulo.

#### Tentativa 3 interrompida por saldo do provedor (22/10, 00:10)

A chamada da LLM passou a devolver `HTTP 402 Payment Required: Insufficient Balance` (`api.deepseek.com`) no meio da serie. Dos tres runs disparados sob
`exp-faixas-rotulos-2`, **nenhum gerou candidato**: 2025-10 gastou os 15 000 tokens de saida no raciocinio (`finish_reason: length`) e a tentativa de socorro
levou o 402; 2026-05 e 2025-11 falharam em ~15 s. O Airflow marca esses runs como `success` (a falha e interna ao fallback), entao "success" no estado do run
**nao** significa que publicou: confira sempre `layout_signature_candidato.json` ou o verificador. Nenhuma versao foi publicada nem ponteiro movido. A rotulo
`exp-faixas-rotulos-2` tem esses tres traces de falha e fica sem medicao; a ABECIP inteira precisa ser refeita (com sufixo `__r2` nos tres) quando houver saldo.
Ponteiro da ABECIP ao fim da tentativa 2: ver `current.json` (a serie publicou uma versao por mes; o estado exato e listado ao fim do lote).

## Lote 17: titulo de tabela sem nota de rodape no Docling, efeito no fallback (`exp-docling-titulo-nota`, 02/11)

Sem mudanca no codigo do fallback: a variavel e a **extracao**. O PR #19 (`fix/docling-titulo-nota-e-fonte`, commit `0592726`) muda
a regra de titulo de tabela do Docling: uma tabela sem titulo detectado nao herda mais a nota de rodape (`**(Depositos-Retiradas)`)
nem o titulo da tabela de cima quando ha uma linha `Fonte:` entre os dois. Medicao da extracao pelo protocolo de `eval/docling/README.md`
(`eval/docling/resultados/2026-11-titulo-nota-e-fonte/RESULTADO.md`): 25 PDFs, **1 de 289 tabelas muda**, a `table004` da ABECIP
2025-10 (`**(Depositos-Retiradas)` -> `Table 4`), linhas e cabecalho identicos; todo o resto identico. Como so essa extracao muda,
so ela precisa passar pelo fallback: nos outros 24 PDFs a entrada da DAG 3 e a mesma.

### Declarado antes de rodar

- **Hipotese:** a regressao real de 2025-10 na tentativa 2 do lote 16 (serie mensal lida da `table003`, saldo da poupanca) vem de a
  selecao de artefatos nao ter incluido a `table004` (a mensal de financiamentos), que o Docling batizou com a nota de rodape da tabela
  de cima. Com o titulo neutro, a selecao passa a considerar a `table004` e a serie mensal sai dela.
- **Controle, para separar as duas causas:** a tentativa 2 tinha dois defeitos em 2025-10 (titulo do Docling e rotulo casando so pela
  primeira celula); o segundo foi corrigido em `d8625ed` e nunca rodou em 2025-10 (a tentativa 3 caiu no 402). Por isso roda-se o
  mesmo codigo duas vezes, mudando so a extracao:
  1. **controle:** extracao antiga (`dag_detecta_pdf_e_extrai__abecip__2025-10__20261021T151108Z`), rotulo `exp-faixas-rotulos-2`,
     run `exp-faixas-rotulos-2__abecip__abecip__2025-10__r2` (e o redisparo pendente da tentativa 3; conta para ela);
  2. **teste:** extracao nova (DAG 1 `dag_extrai_documentos_origem` com o runner na branch do PR #19), rotulo `exp-docling-titulo-nota`,
     run `exp-docling-titulo-nota__abecip__abecip__2025-10`.
- **Codigo:** `8d8eb03` (fallback do lote 16, `d8625ed`), prompts sem mudanca (`unit-mapping-estrutura` v6, `unit-mapping-artefatos` v4,
  `candidato-estrutura` v3; conferir 0 divergentes antes). Contrato: o mais novo do dominio `abecip`, igual ao lote 16.
- **Metrica-alvo (2025-10, verificador `eval/abecip/verificar_colecoes.py`):** a `table004` entra na selecao e a `serie_mensal_sbpe`
  sai dela, com 0 alertas de cobertura, de itens vazios e de serie anual. No controle, o esperado e a serie mensal ainda errada (se o
  controle ja acertar, o merito e do `d8625ed` e o PR #19 nao tem efeito mensuravel no fallback, so na extracao).
- **Guardas:** `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`, `revalidacao_gate_efetivo`, `validacao_cobertura_de_regras`,
  `selecao_tabelas_sem_mapeamento`. O harness nao pontua 2025-10 (so maio tem gabarito); o comparador nao pareia (o `execution_id` da
  extracao muda), entao a leitura e trace a trace, como no lote 13 (`--sem-pareamento`).
- **Limite:** uma execucao de cada lado; se o teste e o controle divergirem fora do previsto, redisparar com `__r2` antes de concluir.
- **Ponteiro antes do lote:** abecip `v2.29.0` (2025-10 `__r2` da tentativa 2, o defeituoso). Cada run que aprova publica uma versao
  nova e move o ponteiro; voltar e decisao do usuario.
- **Runner:** na branch `fix/docling-titulo-nota-e-fonte` durante o lote; volta para `main` depois do merge do PR #19.

### Resultado (03/11, teste contra controle, ABECIP 2025-10, mesmo codigo `d4459ce`)

| | controle (`exp-faixas-rotulos-2`, extracao antiga) | teste (`exp-docling-titulo-nota`, extracao nova) |
| --- | --- | --- |
| extracao | `...__2025-10__20261021T151108Z`, `table004` = `**(Depositos-Retiradas)` | `...__2025-10__20261103T022929Z`, `table004` = `Table 4` |
| selecao, unidade `financiamentos_imobiliarios` | `table003`, `table005`-`table008` (sem a `table004`, embora oferecida a LLM) | **`table004`**, `table005`-`table008` |
| `serie_mensal_sbpe` | da `table003`: saldo e variacao da poupanca (jan: 757 496 e -15 985) | **da `table004`**: unidades e R$ milhoes financiados no mes de 2025 (jan: 38 529 e 13 479, conferido na tabela) |
| verificador: alertas de coluna | 2 (unidades e volume lidos de colunas de saldo) | **0** |
| verificador: cobertura, itens vazios, serie anual | 0 / 0 / 0 | 0 / 0 / 0 |
| alertas que sobram | 4 de OCR (soma = TOTAL, identidade, celulas), iguais nos dois | os mesmos 4 |
| guardas | apto 1, cobertura obrigatorios 1, tabelas sem mapeamento 0 | iguais |
| custo | 5 chamadas, 12 276 tokens, 336 s | 5 chamadas, 13 423 tokens, 336 s |
| ponteiro publicado | v2.30.0 | v2.31.0 |

- **Hipotese confirmada, e a causa e a extracao, nao o `d8625ed`:** com o mesmo codigo, o controle repete o erro da tentativa 2 (mesma
  selecao, mesma serie mensal da poupanca); so com o titulo neutro a LLM passa a escolher a `table004`. A correcao de rotulos sozinha
  nao resolve 2025-10.
- **Nenhuma guarda regrediu**; os alertas que sobram sao de OCR (P10/P11, fora deste lote) e aparecem identicos nos dois lados.
- **Limites:** uma execucao de cada lado (o controle repete exatamente a selecao das duas rodadas da tentativa 2, entao a diferenca
  nao parece variancia). Nos dois lados o `periodo.rotulo_publicado` da serie mensal vem do OCR da primeira coluna: julho vazio
  e outubro `1no` (rotulos de mes lidos errado, ja listados em "Fora desta release" do lote 16; nao muda com a extracao). O titulo verdadeiro da `table004` ("2 - SBPE: FINANCIAMENTOS...") continua nao detectado:
  recupera-lo exigiria OCR do vao (P12 nivel 2), desnecessario para este caso.
- **Decisao:** o PR #19 pode ser incorporado. Depois do merge, o runner volta para `main` (`atualizar-runner.sh main`).
- **Ponteiro da ABECIP apos o lote:** `v2.31.0` (o layout do teste, 2025-10 correto). Voltar para outra versao e decisao do usuario.
- **Estado:** Airflow devolvido ao rotulo do `.env` (`exp-correcoes-contexto-opcional-e-escala`), `caffeinate` parado. A tentativa 3
  do lote 16 segue pendente (2025-10 `__r2` agora feito; faltam os outros 9 meses, com `__r2` em 2026-05 e 2025-11).

## Lote 18: o leitor de numeros reconhece a virgula decimal lida como ponto (offline, sem LLM, 03/11)

Escopo do usuario: so ABECIP e construtoras, e so a parte deterministica do OCR. Dos tres erros de OCR da ABECIP (P11), so um e do nosso
codigo: o OCR le `3.159,7` como `3.159.7` e `parse_flexible_number` tratava todos os pontos como milhar, publicando 31.597 (10x). Grupo de
milhar tem sempre 3 digitos, entao em `3.159.7` o ultimo ponto so pode ser o decimal. Ficam fora, por decisao do usuario: digito trocado
(`989` -> `686`, pontual), rotulo com espaco perdido (`BANCO DOBRASIL`, P10) e rotulos de mes (`1no`, julho vazio).

- **Mudanca:** `domain/resolution/numbers.py`, regra `THOUSANDS_THEN_DECIMAL_DOT_RE` (`d{1,3}(.ddd)+.d{1,2}` -> ultimo ponto e decimal),
  antes da regra que apaga todos os pontos. Testes em `tests/unit/domain/test_resolution_numbers.py` (inclui `1.234.567`, `38.529`,
  `3.159,7` e `3.3` inalterados); a regra foi desligada e o teste novo falhou (checagem de mutacao). Suite: 393 passam.
- **Previsao (contagem nas extracoes):** 5 celulas no formato nas 11 extracoes da ABECIP (`5.395.6` em maio, `3.159.7` e `2.677.9` em
  2025-10, `9.447.9` e `1.563.6` em 2025-12); 0 nas 5 construtoras da amostra do Docling.
- **Medicao:** cada layout publicado resolvido duas vezes pelo resolvedor real, sobre a mesma extracao e o mesmo contrato, com o leitor
  antigo (`git HEAD`) e o novo; comparacao folha a folha do `schema_saida`. Alvos: os 12 candidatos da ABECIP (`exp-faixas-rotulos`, os 10
  meses e o `__r2` de 2025-10, e `exp-docling-titulo-nota` 2025-10) e os layouts vigentes das 8 construtoras (`current.json`). Sanidade:
  a resolucao offline das construtoras bate 6 de 6 com o `schema_saida_resolvido` publicado (Cury, Tenda, MRV conferidos).

| alvo | valores numericos | mudaram |
| --- | --- | --- |
| ABECIP 2025-10 (3 layouts) | 186 a 208 | 2 em cada: Itau, Aquisicao, volume no mes 31 597 -> **3 159,7**; BRB, Aquisicao, acumulado 26 779 -> **2 677,9** |
| ABECIP 2025-12 | 196 | 2: acumulado no ano 94 479 -> **9 447,9** e 15 636 -> **1 563,6** |
| ABECIP outros 8 meses | 141 a 210 | 0 (a celula `5.395.6` de maio nao esta em coluna lida pelo layout) |
| 8 construtoras (Cury, Cyrela, Direcional, EZTEC, MRV, Pacaembu, Plano&Plano, Tenda) | 5 a 6 | 0 |

- **Resultado:** so os valores 10x mudam, todos para o valor do PDF; nada mais muda. **Aprovado.** Os alertas de soma = TOTAL de 2025-10
  e 2025-12 que vinham desses valores devem cair; os de digito trocado continuam.
- **O que ainda nao muda:** os `schema_saida_resolvido` ja publicados no MinIO foram gravados com o leitor antigo; o valor certo so aparece
  quando a DAG 2 resolver de novo (proxima execucao ou reprocessamento). Nenhum layout nem ponteiro muda: a regra e do resolvedor, nao do
  layout. O lote dispensou rotulo de release e LLM, entao nao ha traces no Langfuse.

#### Resultado da tentativa 3 (03/11, `exp-faixas-rotulos-2`, codigo `5e20e02`: faixas por codigo + rotulos em qualquer celula + leitor de numeros do lote 18)

Rodados em serie os 9 meses que faltavam (2025-11 e 2026-05 com `__r2`; o 2025-10 ja tinha sido feito como controle do lote 17). Os 9
publicaram. Ambiente: o triggerer do Airflow travou com a revalidacao de 2026-02 em espera por 40 min depois de a DAG 2 terminar; reiniciado
o conteiner (`docker compose restart airflow-triggerer`, sem recriar, rotulo preservado) a tarefa retomou. A `e2e_duracao_segundos` de 2026-02
fica inflada por isso.

- **Comparador** contra `exp-abecip-varios-meses` (9 x 9 traces): nenhuma guarda regrediu; `e2e_apto_para_bronze` 0,889 -> 1,000,
  `resolucao_cobertura_obrigatorios` 0,978 -> 1,000; regressoes fora de guarda iguais as da tentativa 2 (custo do validador estrito):
  `fallback_tentativas_llm_total` 4,22 -> 4,67, `llm_acerto_1a_tentativa` 0,944 -> 0,833.
- **Harness** (uma vez, so o trace de maio `__r2`, `--trace`): `assinatura_resolvido_observacoes_corretas` 0,951 (1 errada, 2 ausentes), igual.
- **Ponteiro da ABECIP apos a serie:** `v2.40.0` (o layout de 2026-07, que tem o erro de ano descrito abaixo). Voltar e decisao do usuario.

### Auditoria de ponta a ponta contra o PDF (03/11, `eval/abecip/auditar_valores.py`)

Pergunta do usuario: o que o PDF tem esta sendo extraido, mapeado pela LLM e publicado com o valor certo? Ferramenta nova, sem LLM: monta a
referencia de cada mes pelas tabelas da extracao lidas por posicao (leitor de numeros proprio, independente de `parse_flexible_number`), confere
cada celula pelas identidades do proprio boletim (acumulado = anterior + mes; saldo - saldo anterior = variacao; soma das instituicoes = TOTAL;
Construcao + Aquisicao = Aquisicao e Construcao; meses da tabela 3 = tabela 2; serie anual igual entre os 10 PDFs) e compara cada valor
publicado. Celula que nao fecha em nenhuma identidade foi lida na imagem do PDF. Alvos: os layouts da tentativa 3 e, para 2025-10, o do
lote 17 (extracao nova), resolvidos com o codigo atual.

- **Extracao:** as 6 tabelas que o contrato usa estao em todos os 10 meses, com todas as linhas (cobertura e soma = TOTAL fecham, salvo as
  celulas de OCR abaixo). O que o contrato nao pede fica de fora por desenho: ano anterior, percentuais, acumulados, 12 meses, grafico.
- **Por mes (valores publicados x PDF):**

| mes | resultado |
| --- | --- |
| 2025-12, 2026-03 | tudo certo |
| 2025-10 | valores certos, menos POUPEX/Construcao R$ no mes: PDF 0,9, OCR `6'0`, publicado 60,0; rotulos de mes `Jul` -> vazio/`m` e `Out` -> `1no` (OCR) nas tres series |
| 2025-11 | valores certos, menos POUPEX/Aquisicao e Construcao R$ no ano: PDF 66,6, OCR `9'99`, publicado 999; rotulos `Jul` e `Out` errados (OCR) |
| 2026-01 | valores certos, menos POUPEX/Aquisicao unidades no mes: PDF 3, extracao vazia, publicado nulo; serie anual publica `2026*` (ano parcial) |
| 2026-02 | **valores certos, mas 138 publicados como texto** (`"35.701"`): a LLM nao marcou `"tipo": "numero"` e o resolvedor publica a celula crua; o periodo de `por_modalidade` sai na chave plana `"periodo.rotulo_publicado"`; serie anual com `2026*` |
| 2026-04, 2026-06 | valores certos; serie anual com `2026*` |
| 2026-05 | valores certos, menos Banco do Brasil/Aquisicao unidades no ano: PDF 989, OCR 686 (P11) |
| 2026-07 | **saldos e captacoes do ano errado** (coluna de 2025 em vez de 2026, 12 itens em vez de 7; repetiu nas duas rodadas); modalidade gravada `Construcao`/`Aquisicao`/`Aquisicao e Construcao`, fora do dominio do contrato (`construcao`/`aquisicao`/`total`); o resto certo |

- **Nao e erro:** a serie anual de 2024 difere entre os PDFs de 2025 (568.163 / 186.671,29) e os de 2026 (532.113 / 180.409,31); conferido na
  imagem, e revisao da ABECIP e o publicado bate com o PDF de cada mes.
- **Causas, em ordem de peso:**
  1. *Codigo do pipeline, generico* (nao depende da ABECIP): (a) o resolvedor so converte para numero se a LLM declarar `"tipo": "numero"`,
     embora o contrato diga `number` (2026-02 inteiro); (b) valor fixo fora do `dominio` do contrato passa na validacao (2026-07); (c) nada
     confere que a serie mensal e do ano da competencia (2026-07, duas rodadas); (d) ano parcial `2026*` entra na serie anual (4 de 7 meses de
     2026); (e) chave com ponto em `valores_por_segmento` sai plana. **Nenhum desses casos baixou `e2e_apto_para_bronze`**: o gate aprova.
  2. *OCR:* 4 numeros em 10 meses (tres deles na ultima linha da tabela, POUPEX, lidos de cabeca para baixo: `0,9` -> `6'0`, `66,6` -> `9'99`)
     e os rotulos de mes de 2025-10 e 2025-11.
- **Construtoras** (layouts vigentes, resolvidos com o codigo atual, contra `eval/gabaritos/`): Cury, Direcional, Pacaembu, Plano&Plano e Tenda
  6/6, EZTEC 5/5. **Cyrela:** publica "Numero de Lancamentos" (20, 17, 12 empreendimentos) e "Vendas ex-permuta R$ milhoes" (2.561, 2.240,
  2.164) como unidades; o contrato pede `numero_de_unidades` e o documento nao publica unidades (o gabarito pede ausencia). **MRV:** publica a
  marca MRV (9.841 / 8.841) e o gabarito o TOTAL INCORPORACAO (10.386 / 9.141 = MRV + SENSIA): decisao de contrato ja pendente no gabarito.
  Os PDFs fonte de MRV e Cyrela nao estao mais no MinIO; conferido pela extracao. Os layouts das construtoras sao de lotes anteriores: a
  etapa 2 do lote 16 (regerar as 17 entidades com o prompt atual) segue nao rodada.

## Lote 19: o resolvedor e o validador obedecem ao contrato (offline, sem LLM, 03/11)

Tres das cinco causas da auditoria acima sao lacunas genericas do pipeline e foram corrigidas sem nada especifico da ABECIP (decisao do usuario:
so o que faz o codigo obedecer ao contrato; regra que dependa do formato da ABECIP nao entra no codigo). Commit `bf30df7`.

- **Itens:** (1) linhas de tabela: folha que o contrato declara `number` sai numero mesmo sem `"tipo": "numero"` na instrucao (antes a
  celula crua era publicada como texto); (2) `valores_por_segmento`/`valores_fixos` com chave `periodo.rotulo_publicado` viram caminho
  aninhado (antes saiam na chave plana e o `periodo` ficava nulo); (3) o validador recusa valor fixo fora do `dominio` da entidade no contrato
  (o campo casa com a entidade pelo nome da folha). Testes em `tests/unit/domain/test_valores_pelo_contrato.py`; checagem de mutacao nos tres.
- **Medicao:** os layouts publicados (10 da ABECIP: tentativa 3 e 2025-10 do lote 17; 8 construtoras) resolvidos com `git HEAD` e com o codigo
  novo, comparados folha a folha; a regra de dominio aplicada aos mesmos layouts.

| alvo | mudou |
| --- | --- |
| ABECIP 2026-02 | 140 valores texto -> numero; periodo de `por_modalidade` nulo -> `FEV/2026` |
| ABECIP 2026-01, 2026-03, 2026-04, 2026-07 | periodo de `por_modalidade` nulo -> `JAN/2026`, `MAR/2026`, ... (52 a 72 folhas; o defeito da chave plana era mais amplo que 2026-02) |
| ABECIP 2025-10, 2025-11, 2025-12, 2026-05, 2026-06 | nada |
| 8 construtoras | nada |
| regra de dominio | recusa so 2026-07 (`Construcao`, `Aquisicao`, `Aquisicao e Construcao`); os outros 17 layouts passam |

- **Resultado:** aprovado. Os `schema_saida` ja publicados so mudam quando a DAG 2 resolver de novo.

## Lote 20: escopo de periodo no contrato, so texto x texto + validacao (`exp-contrato-texto-periodo` x `exp-contrato-escopo-periodo`, 03/11)

As outras duas causas da auditoria (serie mensal do ano errado em 2026-07; ano em andamento `2026*` na serie anual em 4 meses) dependem do que
o contrato quer, entao a decisao fica no contrato. Pedido do usuario: comparar duas formas de dizer isso, em uns 5 PDFs da ABECIP cada.

### Declarado antes de rodar

- **Achado ao preparar:** `contrato_semantico.principios` nao e lido por nenhum codigo e nao chega a LLM; o texto tem de ir onde ela le. O recorte
  do contrato que a LLM recebe leva `entidades`, `metricas` e `requisitos_mapeamento`, e o teste confirma que a `descricao` de cada
  `campos_obrigatorios` chega ao recorte da unidade.
- **Braco 1, `abecip v2.4.0` (`exp-contrato-texto-periodo`):** so texto. `descricao` nas quatro colecoes de serie: mensal = "do ano de referencia
  do boletim, de janeiro ate o mes de referencia; meses de anos anteriores ficam de fora"; anual = "somente anos completos, anteriores ao ano de
  referencia; o ano em andamento fica de fora". O codigo nao confere nada.
- **Braco 2, `abecip v2.5.0` (`exp-contrato-escopo-periodo`):** o mesmo texto + `escopo_periodo` (`ano_de_referencia` nas tres series mensais,
  `anos_completos` na anual), conferido no validador (commit `1db30c9`, `period_scope_problems`): com periodo mensal do documento, a serie do ano
  de referencia nao pode ter mais linhas com valor do que o mes de referencia (o cabecalho do Docling de 2026-07 perdeu o ano, entao a contagem e
  a prova), e a serie anual so le anos anteriores ao de referencia (a mensagem sugere `rotulo_inicial`/`rotulo_final`). So age se o contrato
  declarar; sem isso e inerte. Offline, sobre os layouts da tentativa 3, recusa exatamente os erros da auditoria (2026-07; `2026*` em 2026-01,
  02, 04 e 06) e passa os outros 5.
- **Codigo nos dois bracos:** `1db30c9` (lotes 18 e 19 inclusos). Prompts sem mudanca (conferir 0 divergentes). A DAG 3 usa sempre o contrato mais
  novo do dominio: publica-se a v2.4.0, roda o braco 1, publica-se a v2.5.0, roda o braco 2.
- **PDFs (5):** 2025-11 (ano de 2025, rotulos de OCR), 2026-01 (`2026*`), 2026-03 (controle: limpo na tentativa 3), 2026-06 (`2026*`), 2026-07
  (ano errado nas duas rodadas). Mesmas extracoes da tentativa 3. Em serie.
- **Metrica-alvo:** auditoria (`eval/abecip/auditar_valores.py`) sem erro de mapeamento, sem `2026*` e sem valor fora do dominio nos 5 PDFs;
  o braco que chegar la com menos tentativas de LLM e o melhor. Guardas: `e2e_apto_para_bronze`, `resolucao_cobertura_obrigatorios`, o controle
  2026-03 sem piora. **Base:** `exp-faixas-rotulos-2` (tentativa 3) nos mesmos 5 documentos.
- **Limite:** uma execucao por PDF por braco; diferenca de um documento so e variancia ate prova em contrario.
- **Ponteiro antes:** abecip `v2.40.0`. Cada run aprovado publica uma versao nova; voltar e decisao do usuario.

### Resultado (03/11, auditoria por PDF contra o PDF; base `exp-faixas-rotulos-2`, contrato v2.3.0)

| PDF | base v2.3.0 (sem texto) | braco 1, v2.4.0 (so texto) | braco 2, v2.5.0 (texto + validacao) |
| --- | --- | --- | --- |
| 2025-11 | certo (so OCR) | certo (so OCR) | certo (so OCR) |
| 2026-01 | `2026*` na anual | **certo** | **certo** |
| 2026-03 (controle) | certo | certo | certo |
| 2026-06 | `2026*` na anual | sem layout (rede: `IncompleteRead` da API) -> `__r2` **certo** | **certo** |
| 2026-07 | saldos/captacoes de 2025 (2 de 2 rodadas) | **certo** -> `__r2` **certo** | saldos/captacoes de **2025 Jan-Jul** (LLM declarou rotulo_final `Jul` na coluna de 2025) -> regra corrigida, `__r2` **certo** |

- **O texto e o que move o resultado.** Sem texto (v2.3.0): ano errado em 2026-07 nas 2 rodadas e `2026*` em 4 de 4 meses de 2026 que o tinham. Com
  texto (v2.4.0 ou v2.5.0): `2026*` em 0 de 4 rodadas; 2026-07 certo em 3 de 4 rodadas. O cabecalho do Docling de 2026-07 perdeu o ano, entao a
  escolha da coluna continua ambigua para a LLM: o texto reduz o erro, nao o elimina.
- **A validacao tinha uma brecha** e nao recusou a rodada errada do braco 2: contava so as linhas lidas (7) e a LLM tinha lido Jan-Jul da coluna de
  12 meses. Corrigida em `c1f3815` (conta a coluna inteira; teste de regressao e mutacao). Offline, a regra corrigida recusa a rodada errada do braco 2
  e os 6 erros da tentativa 3, e aprova os 15 layouts certos. Na rodada `__r2` do braco 2 a LLM acertou de primeira e a regra nao foi exercida.
- **Custo igual:** `fallback_tentativas_llm_total` 4 a 5 por run nos tres rotulos; nenhuma recusa do validador de escopo nos runs (a LLM nunca precisou
  de reparo por escopo). Tokens variam de 6 mil a 27 mil sem relacao com o braco (raciocinio do modelo). Guardas: `e2e_apto_para_bronze` e
  `resolucao_cobertura_obrigatorios` = 1 em todos os runs que geraram layout.
- **Leitura:** amostra pequena (5 PDFs, 1 a 2 rodadas). O braco 1 fechou 5 de 5 e o braco 2 4 de 5 na primeira rodada, mas a falha do braco 2 e o mesmo
  modo de erro que o texto sozinho tambem permite (cabecalho sem ano): a validacao corrigida e o que o pega. **Recomendacao:** manter a v2.5.0 (texto +
  validacao corrigida): mesmo texto, mesmo custo, e uma rede de seguranca para o caso que o texto nao garante. A decisao e do usuario.
- **Ambiente:** o triggerer do Airflow travou de novo com a revalidacao do 2026-03 do braco 2 (DAG 2 terminou e a tarefa ficou adiada); reiniciado o
  conteiner, o run terminou. Duas vezes no mesmo dia: pendencia do Airflow. Para refazer o 2026-06 e o 2026-07 do braco 1 com a v2.4.0, a v2.5.0 foi
  retirada do MinIO por ~10 min (copia fora de `contratos/`) e recolocada; conferido que `contratos/abecip/` voltou a ter v2.4.0 e v2.5.0.
- **Estado:** contrato mais novo da ABECIP no MinIO = **v2.5.0**. Ponteiro da ABECIP = `v2.52.0` (2026-07 `__r2` do braco 1, certo). Airflow no rotulo do
  `.env`, `caffeinate` parado. Harness nao rodado (nenhum dos 5 PDFs tem gabarito).

#### Complemento (03/11): 2026-02 e 2026-04 com a v2.5.0

Os dois meses que ainda tinham `2026*` na serie anual (layouts da tentativa 3, contrato v2.3.0) rodaram com a v2.5.0 sob `exp-contrato-escopo-periodo`
(codigo `c1f3815`). Auditoria: tudo certo nos dois (308 valores), sem `2026*`, de primeira (nenhum reparo nem recusa de escopo). Ponteiro da ABECIP: `v2.54.0`
(2026-04). Airflow devolvido ao rotulo do `.env`; `caffeinate` parado.

**Retrato da ABECIP depois dos lotes 18-20** (resultado mais recente de cada mes, resolvido com o codigo atual): numeros 99,8 % iguais ao PDF; sobram so
erros de OCR: 3 numeros (2025-10 POUPEX 0,9 -> 60; 2025-11 POUPEX 66,6 -> 999; 2026-05 Banco do Brasil 989 -> 686), 1 celula vazia (2026-01 POUPEX 3 ->
nulo) e os rotulos de mes de 2025-10 e 2025-11 (`Jul` -> vazio/`m`, `Out` -> `1no`). Os `schema_saida` gravados de meses antigos so refletem o codigo
atual quando a DAG 2 resolver de novo.

## Lote 21: serie mensal com os dois anos do boletim (`exp-abecip-series-dois-anos`, 09/12, local)

Decisao do usuario: o dado bruto deve ser fiel ao PDF, entao as tres series mensais (financiamentos, saldos e captacao da poupanca) passam a trazer os
12 meses do ano anterior alem dos meses do ano de referencia. Pedido: testar em pelo menos uns 3 PDFs da ABECIP (rodei 5), com a DAG 3 de criacao de layout, antes de commitar.

### Declarado antes de rodar

- **Hipotese:** declarar no contrato `escopo_periodo: ano_de_referencia_e_anterior` (abecip **v2.6.0**; cada item da serie leva `ano`) e conferir no validador
  (uma fonte por ano, cada uma com `valores_por_segmento.ano`, e a coluna lida tem de ser desse ano) mantem o layout correto: as tres series com 12 + mes de
  referencia linhas, `ano` certo em cada linha, valores iguais a tabela do PDF, e bancos e serie anual sem mudanca.
- **Codigo:** base `5a6b286` + arvore de trabalho sem commit (`table_row_ranges.py`, `tabular.py` com o ano inteiro, e, a partir da rodada 3,
  `mapping_requirements.py`). Prompts sem mudanca.
- **PDFs (5 declarados; depois ampliado para os 12 meses, ver "Rodadas 4 e 5"):** 2026-05 (o de 1193 KB), 2025-12, 2026-07 (cabecalho sem a linha do ano), 2026-03 (grupos de colunas deslocados), 2026-09 (valores em milhares).
  Extracoes do runner com o OCR sem o classificador de 180 graus (PR #26), colocadas no MinIO local com manifesto montado a mao.
- **Metrica-alvo:** 5 de 5 PDFs com as tres series completas e iguais a tabela, bancos (linha a linha) e serie anual iguais a tabela. Guardas: DAG 3 `success`
  e `abecip_rows` aceitando o schema resolvido. **Limite:** uma execucao por PDF por rodada; a LLM varia de uma rodada para outra.
- **Conferencia:** script que le o `schema_saida_resolvido` de cada run, gera as linhas com `abecip_rows` e compara com a tabela da extracao (feito no
  scratchpad da sessao, nao versionado).

### Resultado (09/12; `run_id` `exp-abecip-series-dois-anos`, `-r2` e `-r3`)

| PDF | rodada 1 | rodada 2 | rodada 3 |
| --- | --- | --- | --- |
| 2025-12 | certo | certo | certo |
| 2026-03 | certo | certo | certo |
| 2026-05 | **errado** (saldos e captacao: 12 linhas, saldo no campo `ano`) | certo | certo (1 recusa de escopo, reparo certo) |
| 2026-07 | **errado** (financiamentos: 7 linhas, unidades no campo `ano`) | certo | certo |
| 2026-09 | certo | **errado** (financiamentos: 9 linhas, unidades no campo `ano`) | certo |

- **Rodada 1, 3 de 5:** nos dois erros a LLM mapeou `ano` como coluna da tabela (`indice_coluna` de uma coluna de valores) numa fonte unica. O validador tinha
  uma saida (`if caminho_saida == "ano": return []`) que aprovava isso sem olhar a coluna. Corrigida: o `ano` lido de coluna so vale se as celulas forem anos
  (2025 ou 2026) e aparecerem os dois.
- **Rodada 2, 4 de 5:** a correcao nao mudou nada, e o 2026-09 errou do mesmo jeito. Causa de fundo: `MappingRequirement` nao carregava `escopo_periodo`, entao o
  recorte do contrato por unidade (que a DAG 3 usa para validar cada fragmento) chegava sem o escopo e `_validate_period_scope` saia calado. Valia para todos os
  escopos (`ano_de_referencia` e `anos_completos` inclusive); os testes antigos so cobriam o candidato inteiro, que usa o contrato completo. A melhora da
  rodada 1 para a 2 foi variancia da LLM. O Lote 20 registrou "nenhuma recusa do validador de escopo nos runs", o que e compativel com isso; nao verifiquei se o
  caminho por unidade ja existia naquela data.
- **Correcao:** `escopo_periodo` no modelo, no parser e no payload dos requisitos; teste de regressao do recorte por unidade (falha sem a correcao). Suite
  unitaria: 461 passam, 4 pulados (sem pandas e rapidocr); ruff limpo.
- **Rodada 3, 5 de 5:** series com 12 + mes de referencia linhas (17, 24, 19, 15 e 21), `ano` certo, valores iguais a tabela; bancos (30, 30, 36, 26 e 36 linhas) e
  serie anual iguais a tabela. A recusa de escopo foi exercida de verdade em 2026-05: a primeira tentativa da LLM para financiamentos leu `ano` da coluna 7
  (35.701, 35.139...) e foi recusada; o reparo saiu certo.
- **Rodadas 4 e 5, os 7 meses restantes (pedido do usuario: ampliar antes de commitar), 7 de 7:** 2025-10, 2025-11, 2026-01, 2026-02, 2026-04, 2026-06 (rodada 4, mesmo
  codigo da rodada 3) e 2026-08. Series com 22, 23, 13, 14, 16, 18 e 20 linhas (12 + mes de referencia), bancos 30, 30, 26, 26, 29, 30 e 36 linhas, serie anual
  igual a tabela, sem divergencia. O 2026-08 falhou na rodada 4 por `HTTP 402 Insufficient Balance` da API da LLM (sem relacao com o validador), foi refeito
  na rodada 5 (`-r5`) depois da reposicao de saldo e passou. Os de 2025 (ano anterior = 2024) tambem passaram.
- **Total: 12 de 12 meses da ABECIP (2025-10 a 2026-09) certos com o validador ativo**, cada um em uma rodada final; a rodada 1 (sem o validador efetivo) deu 3 de 5 e a 2
  deu 4 de 5. Nao foi medido se a LLM gasta mais tentativas com o escopo novo (houve reentrada em varios runs, nem todas por escopo). Maio: so o PDF de
  1193 KB foi testado; o de 1653 KB (outro PDF no data lake) nao.
- **2026-10 incluido (rodada 6, pedido do usuario):** o RustFS de producao ja tinha o mes no formato novo (leitura em 09/12: sem linha TOTAL, modalidade `total`,
  rotulos sem erro de OCR), mas com as series so de 2026 (10 linhas), como 2026-08 e 2026-09. PDF copiado da producao so com leitura (750578 bytes, hash
  conferido), extraido no runner (206 s, 8 tabelas, aritmetica 237 conferencias e 0 falhas), DAG 3 local `success`: series com 22 linhas (12 de 2025 + 10 de 2026),
  bancos 36/36 e anual 11, iguais a tabela. **Comparado com os 6 arquivos atuais do RustFS:** as 10 linhas de 2026 de cada serie sao identicas e entram so
  12 linhas novas de 2025 por serie; bancos (36), anual (11) e `recursos_livres` (vazio) identicos, mesmas colunas. **13 de 13 meses** no RustFS (2025-10 a 2026-10).
- **Limites da conferencia:** a leitura confirma que a saida reproduz a tabela da extracao; erro de OCR que ja esteja na extracao nao e visto por ela. Conferido
  depois nos 12 resultados finais: 0 linhas TOTAL na saida por instituicao (como decidido) e `recursos_livres` com 0 linhas (o contrato, de v2.3.0 a v2.6.0,
  nao declara essa secao, embora o PDF traga "Financiamentos Imobiliarios com Recursos Livres"; ja constava vazio em `docs/operations/ingestao-raw.md`: lacuna
  do contrato, nao do codigo). Conferido so com leitura no RustFS de producao (09/12): `recursos_livres.json` tem 0 linhas (`[]`, 2 bytes) nos 13 meses
  existentes (2025-10 a 2026-10), inclusive nos gravados em 25/11, antes do backfill; deixa-lo fora do contrato nao perde dado. Nomes de banco saiam com acento em todos os meses (corrigido no Lote 22). A coerencia aritmetica da extracao,
  feita a parte, deu 0 falhas em 12 das 13 extracoes; a comparacao com a imagem do PDF esta no item seguinte.
- **Comparacao com o PDF, celula a celula nos 13 meses (09/12):** 0 divergencias de valor entre o resultado entregue e o PDF. **Correcao (Lote 22):** a
  comparacao de nomes ignorava acentos e deixou passar uma grafia errada de OCR: em 2025-11, tabela de aquisicao, `ITAÙ UNIBANCO` (o PDF traz `ITAÚ`).
  - **2026-09 e 2026-10** tem texto embutido no PDF (`pdftotext -layout` devolve as tabelas limpas, sem OCR): 250 e 254 celulas, todas iguais.
  - **Os outros 11 sao imagem.** Segunda leitura independente com o OCR do macOS (Apple Vision, duas passadas: 300 dpi e preto e branco 400 dpi): 2846 de
    2970 celulas confirmadas. As restantes foram resolvidas assim: 20 linhas de bancos (quase todas com celula vazia `-` no mes) conferidas olhando o recorte da
    tabela no PDF, todas iguais (celula `-` do PDF = nulo na saida; ex.: SAFRA em construcao so tem o acumulado do ano, 43,0 e 160); 47 celulas de serie
    mensal e serie anual conferidas pelos outros boletins (o historico se repete) e, onde existia, pelo texto embutido de 2026-09/10.
  - **A ABECIP revisa numeros passados entre boletins**, e isso nao e erro de leitura: 43 celulas mudam de 2025-11 para 2025-12, 2 de 2025-12 para 2026-01
    e 12 de 2026-06 para 2026-07. O ultimo mes de cada boletim e preliminar e sai revisado no seguinte. Quem consome (dbt) deve ficar, por (ano, mes), com o
    `competencia_referencia` mais recente.
  - **Limites:** o Vision erra por conta propria em ~2% das celulas, entao so conta como confirmacao quando bate com a saida; a leitura dos recortes foi feita
    por mim, sem segunda pessoa; o PDF de maio de 1653 KB nao foi testado. Scripts de comparacao no scratchpad da sessao, nao versionados.

### Ambiente e estado

- O Mac suspendeu na rodada 2 (13:26 a 14:07) e o triggerer do Airflow ficou parado com a DAG 2 ja concluida; reiniciado o conteiner, os runs terminaram (mesmo
  sintoma do Lote 20: pendencia do Airflow).
- Tudo local: contrato v2.6.0 so no MinIO local, ponteiro local da ABECIP `v2.79.0` (cada run aprovado publicou uma versao); nada em
  producao. Airflow com `ATLAS_RELEASE=exp-abecip-series-dois-anos`. Voltar o ponteiro local e decisao do usuario. Harness nao rodado (sem gabarito).

## Lote 22: raw da ABECIP com nome de banco sem acento (`exp-abecip-raw-sem-acentos`, 09/12, local)

Decisao do usuario: o nome do banco no raw da ABECIP deve sair sem acento, como nos meses antigos.

### Declarado antes de rodar

- **Estado inicial (leitura do RustFS de producao em 09/12, backup do dia):** so o campo `instituicao_financeira` tem acento, em dois bancos. 2025-10 a 2026-07
  (formato antigo): `ITAU UNIBANCO` e `BANPARA`; 2026-08 a 2026-10 (fluxo novo): `ITAÚ UNIBANCO` e `BANPARÁ`. Nos resultados novos locais, os 13 meses saem com
  acento e, em 2025-11 (aquisicao), `ITAÙ UNIBANCO` (acento grave, erro de OCR; ver P14 em `eval/docling/PENDENCIAS.md`).
- **Hipotese:** tirar os acentos do nome da instituicao ao montar as linhas do raw (`abecip_rows`, que roda na ingestao a partir do schema aprovado) deixa o mesmo
  banco com uma grafia so nos 13 meses e igual aos meses antigos do RustFS, sem mudar valor nem outro campo. O schema resolvido segue fiel ao PDF.
- **Metrica-alvo:** 0 textos fora de ASCII no raw dos 13 meses; `ITAU UNIBANCO` e `BANPARA` como unicas grafias; 0 linhas diferentes das atuais alem do nome do banco.
  **Guarda:** testes unitarios e lint.
- **Codigo:** `sem_acentos` em `domain/raw/tabular.py`, aplicada so a `instituicao_financeira`. Sem mudanca de contrato, de prompt ou de layout.

### Resultado

- **Medido nos 13 schemas finais do MinIO local** (mesmo `abecip_rows` que a ingestao usa): 0 linhas com diferenca alem do nome do banco, 0 textos fora de ASCII,
  grafias `ITAU UNIBANCO` e `BANPARA` em todos os meses (inclui o `ITAÙ` de 2025-11, que vira `ITAU`).
- **Testes:** 8 novos em `tests/unit/domain/test_abecip_rows_sem_acentos.py`; suite unitaria com 502 passando; ruff limpo. `tests/test_raw_ingestion.py` (fora da CI)
  tem 2 falhas que ja existem na `main` pura (testes de construtoras que esperam `SourceRejected` e recebem `S3Error` do `minio` instalado); 24 passam, com e sem a mudanca.
- **Limite:** vale para o que for gravado a partir de agora. O raw ja gravado em producao nao muda sozinho: os 13 meses so ficam consistentes quando forem
  regravados pela ingestao com este codigo (a reprocessagem em producao deve esperar este lote chegar a VM antes de liberar a `dag_ingere_raw`).

## Lote 23: `tipo_periodo` da tabela por instituicao fixado no contrato (abecip v2.7.0, 10/12)

Achado da conferencia da reprocessagem em producao (10/12): nos 5 meses reprocessados, 2026-04 e 2026-07 sairam com `tipo_periodo` vazio em todas as linhas de
banco (29 e 36 linhas); os outros campos iguais aos resultados conferidos localmente. A conferencia do Lote 21 nao olhava esse campo.

### Declarado antes de rodar

- **Causa:** ate a v2.6.0 o `schema_saida` declara `por_modalidade_e_instituicao[].periodo.tipo_periodo` como `"string"`, entao o valor so existe se a LLM
  escrever `periodo.tipo_periodo` nos `valores_por_segmento` de cada fonte do layout. Contagem nos layouts candidatos da ABECIP: MinIO local 53 com e 23 sem
  (~30% sem); producao 12 de 14 com (29/11 e 30/11: 4 de 4; 08/12: 5 de 5; 10/12: 3 de 5). Os 9 de 9 iniciais da producao foram sorte (~4% de chance com 30% de falha).
  Nos resultados locais conferidos no Lote 21, 2025-11, 2025-12, 2026-02, 2026-05 e 2026-08 tambem tem `tipo_periodo` vazio nos bancos.
- **Hipotese:** declarar o literal `"mensal"` no `schema_saida` (como ja e nas series e em `funding`) faz a resolucao gravar o valor em toda linha de banco
  (`apply_contract_literals` em `resolve_schema.py`), qualquer que seja o layout. Sem mudanca de codigo, prompt ou validador. O validador nao confere as chaves de
  `valores_por_segmento`, entao layouts que ainda escrevem o campo continuam aceitos, e o valor do contrato prevalece.
- **Alternativa descartada:** `observacoes_obrigatorias` com `campos_contexto_obrigatorios`. O validador procura o contexto como chave propria do
  `mapeamento_canonico` (`<colecao>.periodo.tipo_periodo`), e a ABECIP mapeia a tabela inteira numa chave so (`linhas_de_tabelas`), com o periodo dentro de cada
  fonte; o requisito recusaria todo layout valido.
- **Fora deste lote:** `periodo.rotulo_publicado` dos bancos (o "MES/ANO" do cabecalho) e evidencia do documento, nao literal. Tambem depende da LLM: vazio em
  2026-05 nos resultados locais, preenchido nos 5 meses de producao de 10/12. Exigi-lo precisa de mudanca no validador (requisito de campo dentro das fontes de
  `linhas_de_tabelas`); ate la, a conferencia antes de publicar no RustFS checa o campo.
- **Metrica-alvo:** 13 de 13 meses com `tipo_periodo = "mensal"` em 100% das linhas de banco do raw; 0 outras diferencas contra os resultados conferidos no Lote 21
  (com nome sem acento). **Guardas:** testes unitarios (8 novos em `tests/unit/domain/test_abecip_tipo_periodo_do_contrato.py`) e lint.


### Resultado (10/12, publicado no RustFS em 11/12 01:57-02:04 UTC)

- **Metrica-alvo atingida:** 13 de 13 meses com `tipo_periodo = "mensal"` em 100% das linhas de banco; 0 diferencas contra os resultados conferidos no
  Lote 21 (nome sem acento), em todas as 6 tabelas.
- **Variancia da LLM em 2026-03:** as 3 execucoes da tarde (v2.7.0) leram a captacao de 2026 na coluna errada; o cabecalho da `table003` vinha trocado pelo
  Docling ([P13](../../eval/docling/PENDENCIAS.md)). Publicado o schema da madrugada (v2.6.0), conferido igual ao PDF e com `mensal` nos bancos.
  O Docling foi corrigido no mesmo PR (#28): [resultado](../../eval/docling/resultados/2026-12-cabecalho-tabelas-abecip/RESULTADO.md).
- **Rotulo dos bancos:** o OCR leu `MAl/2026` (maio) e `Nov/2025` (novembro). O raw passa a montar o rotulo pelo mes do boletim (PR #30,
  `tests/unit/domain/test_abecip_rotulo_do_boletim.py`); o schema no MinIO segue com o que foi lido.
- **Publicacao:** a fila antiga da `dag_ingere_raw` (25 execucoes automaticas de 08/12 e 10/12, `simular: false`, incluindo as versoes erradas de 2026-03)
  foi apagada; uma execucao `manual__publica_abecip_13_meses_20261210` com `schema_object_keys` explicitos (os 13 schemas conferidos). Antes, a mesma lista
  passou pelo caso de uso real com `simular: true`. Gravados 65 objetos; `recursos_livres.json` (vazio) ja era igual. Os 78 arquivos lidos de volta sao
  identicos a simulacao conferida. Os 6 objetos fora das pastas de mes (`*.xlsx`, `fallback_json/`, `load_id=*`) nao foram tocados. A DAG voltou a ficar
  pausada. Backup anterior: `backups-prod/rustfs-abecip-2026-12-09/` (fora do repo).
- **O que mudou em relacao ao raw anterior:** bancos sem as linhas TOTAL (-3 por mes, 2025-10 a 2026-07); `periodo_rotulo` dos bancos de `2026-05` para
  `MAI/2026` (2025-10 a 2026-07; 2026-08 a 2026-10 ja estavam assim); series mensais com o ano anterior em 2026-08 a 2026-10 (8-10 -> 20-22 linhas); serie
  anual de 2025-10 a 2025-12 sem a linha `2025` parcial (16 -> 15), que o raw antigo gravava com o valor de janeiro (38.529 em 2025-10). Valores iguais ao PDF.
- **Pendente fora do repo:** o dbt precisa ler a data por `competencia_referencia` e deduplicar pela competencia mais recente antes de consumir este raw.

# Resultado: cabeçalho das tabelas da ABECIP (títulos de várias colunas e linha dos anos)

- Data: 2026-12-10
- Código testado: branch `fix/docling-cabecalho-tabelas-abecip`, duas correções em `infra/airflow/scripts/apply_docling_vlm_patches.py`
  (aplicadas pelo `atualizar-runner.sh` e pelo Dockerfile do runner):
  - **A**, no cell matching do TableFormer (`docling-ibm-models`): um título que ocupa várias colunas e já casou com o texto do PDF não é
    realinhado, mesmo com `cell_class <= 1`.
  - **B**, no recorte enviado ao TableFormer (`docling`): se a caixa da tabela do layout começa 8 pt ou mais acima do primeiro texto, o
    recorte desce até 2 pt acima desse texto. A caixa do layout e a posição da tabela no documento não mudam.
- Onde rodou: A sozinha nos 13 meses da ABECIP e nos 10 relatórios de construtoras **no Mac Studio** (processo à parte, sem trocar o
  runner); A + B **no computador do desenvolvedor**, com as mesmas versões do runner (Docling 2.95.0, docling-ibm-models 3.13.2,
  rapidocr 3.8.1; os dois arquivos alterados têm o mesmo sha256 nas duas máquinas). Só as tabelas exportadas pelo Docling
  (`export_to_dataframe`) foram comparadas.
- Referência: o mesmo PDF convertido sem as correções, na mesma máquina.
- Escopo: 23 PDFs, 154 tabelas (ABECIP 2025-10 a 2026-10; Cury, Direcional, Pacaembu e Plano&Plano 1T26 e 2T26; Tenda 1T26 e 2T26).

## Veredito

**Melhor, sem tabela pior, nos PDFs medidos.** Nenhum número mudou. Só mudaram cabeçalhos da ABECIP; construtoras ficaram idênticas.

## As causas (etapa a etapa)

- **2026-03, p. 7 (poupança).** O TableFormer previu a estrutura certa, mas deu `cell_class = 1` aos títulos de 2026. O cell matching
  trata essas caixas como "ruins" e as alinha à mediana dos números da primeira coluna de cada uma: "Variação do Saldo" (colunas 8–10)
  vai para cima das colunas de captação e "Captação Líquida**" some. Saía `2026..No Mês` nas colunas 8–10 e
  `2026.Variação do Saldo.*` nas 11–14 ([P13](../../PENDENCIAS.md)). Foi o que fez a LLM ler a captação de 2026 na coluna errada em
  parte das execuções.
- **2026-07, p. 7 (poupança).** O layout desenhou a tabela 9,9 pt acima da linha dos anos (começa colada ao título do bloco). O
  TableFormer tratou a faixa vazia como uma linha de 14 colunas e não criou a linha `2025` / `2026`; o "2025" caiu na caixa de
  "Variação do Saldo" e o "2026" em nenhuma; a linha vazia foi descartada. Nenhuma coluna dizia o ano.

## O que mudou

| PDF | Antes | Depois | Julgamento (PDF) |
| --- | --- | --- | --- |
| ABECIP 2026-03, p. 7 | `Meses.Meses.Meses`; cols. 8–10 `2026..*`; cols. 11–14 `2026.Variação do Saldo.*` | `Meses.`; `2026.Variação do Saldo.*`; `2026.Captação Líquida**.*` | melhor |
| ABECIP 2026-07, p. 7 | 15 colunas sem ano (`Variação do Saldo.No Mês`…) | `2025.Saldo.Saldo` … `2026.Captação Líquida**.% ano` | melhor |
| ABECIP 2026-09 e 2026-10, p. 7 (financiamentos) | `2025.R$ Milhões.No Mês`, `2025.Contratados.No Ano`, `2025.R$ Milhões.12 Meses` | `2025.R$ Milhões Contratados.*` | melhor |

## Limite de 8 pt (correção B)

Com 4 pt, B também mexia em tabelas de construtoras: Tenda 2T26 p. 5 e Direcional 1T26 p. 7 melhoravam (um `24,4%` voltava à linha
"VSO Líquida"; a linha "Direcional" do glossário deixava de ser cabeçalho), mas a Pacaembu 2T26 p. 6 piorava (a nota "¹" de "Preço
Médio 100%" ia para "VGV Pacaembu"). As folgas eram de 4,8, 6,6 e 5,7 pt. Com 8 pt, só as tabelas de 2026-03 (9,3 pt) e 2026-07
(9,9 pt) são recortadas, e esses três PDFs ficam iguais à referência (conferido). Nas tabelas com folga ≥ 8 pt das construtoras
(Cury, Pacaembu 1T26, Plano&Plano) o recorte não mudou nada já com 4 pt.

## Limites

- **Não foi medido pelo runner na branch** (passos 2–4 do [protocolo](../../README.md)); a comparação foi com e sem correção na mesma
  máquina, sobre a saída do Docling, não sobre os artefatos do `docling_pipeline`.
- **O runner atende todos os domínios**: Itaú, Santander, Petrobras, PRIO, CSN, Gerdau, Vale, MGLU e Renner não foram medidos.
- As extrações já feitas continuam como estão até serem refeitas.

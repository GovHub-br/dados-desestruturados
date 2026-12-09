# Resultado: OCR sem o classificador de 180 graus

- Data: 2026-12-09
- Código testado: branch `fix/docling-ocr-sem-classificador-180` (`use_cls=False` nas opções do RapidOCR em `docling_pipeline/ocr.py`).
- Onde rodou: **no computador do desenvolvedor, não no Mac Studio**. Docling 2.95.0 com as versões do `requirements.txt` e os patches
  de GPU do projeto (`apply_docling_vlm_patches.py`), perfil `rapidocr-v5-latin`. Extração de gráficos e texto por LLM desligadas.
- Referência: a mesma extração completa com o classificador ligado (comportamento atual da `main`). A única diferença entre os dois
  lados é `use_cls`.
- Escopo: 21 PDFs (11 meses da ABECIP, 2025-10 a 2026-09, e 10 relatórios de construtoras: Cury, Direcional, Pacaembu e Plano&Plano
  em 2T26 e 3T26, Tenda 2T26 e 3T26). 42 extrações, todas sem falha, ~13.200 textos de tabelas (células, cabeçalhos e títulos).
  Não há PDF local de 2026-06.
- Como comparou: tabelas pareadas pela ordem (layout e estrutura das tabelas são idênticos nos dois lados), célula a célula, mais
  `blocks`, `sections` e `metrics`. Cada diferença foi julgada contra o PDF.

## Veredito

**Melhor, sem tabela pior, nos PDFs medidos.** ABECIP: 20 erros em tabelas corrigidos. Construtoras: 0 diferenças (tabelas ou fora delas).
Falta a validação no runner (ver Limites).

## O problema

Antes de reconhecer cada trecho, o RapidOCR roda um classificador que decide se o recorte está de cabeça para baixo e, se achar que
sim, vira 180 graus. Em textos curtos ele erra: vira o que estava em pé e lê o resultado. Reproduzido isoladamente na tabela de
poupança de maio/2026 (p. 7): `use_cls=True` erra `Jul` e `Out`; `use_cls=False` acerta os dois e os outros 147 textos ficam iguais.

## O que a mudança corrige na ABECIP

| Tipo | Qtd. | Exemplos (ligado → desligado = PDF) |
| --- | --- | --- |
| Nome de mês | 14 | `inc` → `Jul` (2025-10, 11, 12, 2026-01, 04, 05), `ino` → `Out` (2026-03, 07), `ano` → `Out` (2026-08) |
| Número | 3 | `660'9` → `6.099` (Bradesco, unidades, abril/2026, tabela 6); `%69'0-` → `-0,59%` (2026-07) e `-0,69%` (2025-12) |
| Título ou cabeçalho | 3 | `oue %` → `% ano` (2025-11 e 12); título "2 - SBPE: FINANCIAMENTOS IMOBILIÁRIOS ..." de 2025-10, antes não detectado |

Os 3 números foram conferidos no PDF. Os meses 2026-02 e 2026-09 não tiveram diferença em tabelas.

O título de 2025-10 é o caso do [resultado de 2026-11](../2026-11-titulo-nota-e-fonte/RESULTADO.md), que ficou sem título (`Table N`)
porque o Docling "não o detectou": com o classificador desligado ele passa a ser lido (seção, métrica e título da tabela).

## Onde não melhora (fora das tabelas)

Só rótulos de eixo de gráfico, que não são a fonte dos dados da ABECIP:

- 2025-12, p. 2: um `Jan.` inclinado do eixo passa a sair `'uer`.
- 2026-02 e 2026-08, p. 7: a palavra `Bilhões` do eixo vertical deixa de aparecer (antes ficava colada à nota "Fontes: ...").

## Limites

- **Não foi medido no runner.** Do [protocolo](../../README.md), faltam o runner na branch (passo 2), a amostra padrão extraída nele (3) e a
  comparação com as extrações do MinIO (1 e 4); a comparação feita aqui foi ligado × desligado, na mesma máquina.
- **O runner atende todos os domínios**, e as outras empresas da amostra padrão (Itaú, Santander, Petrobras, PRIO, CSN, Gerdau, Vale, MGLU,
  Renner) não foram medidas aqui.
- Texto realmente de cabeça para baixo (página girada) deixa de ser corrigido. Não apareceu nos PDFs medidos.
- O `Ago` em branco visto em produção (maio/2026) não se reproduziu localmente, nem com o classificador ligado. Confirmar na reextração.
- As extrações já feitas continuam com o erro até serem refeitas: os 12 meses da ABECIP precisam ser extraídos de novo e conferidos
  no PDF antes de qualquer gravação no RustFS.

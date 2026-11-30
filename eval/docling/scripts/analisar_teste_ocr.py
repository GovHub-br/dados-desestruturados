"""Audit a local runner sample against prior artifacts and PDF references.

No production writes or resolution/fallback calls. Numeric token coverage is
diagnostic, not a replacement for visual PDF review or a complete value audit.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import analisar_cobertura as cobertura  # noqa: E402
import comparar_extracoes as comparacao  # noqa: E402

MONTHS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def norm(text):
    return re.sub(
        r"\s+",
        "",
        "".join(
            c for c in unicodedata.normalize("NFKD", str(text)) if not unicodedata.combining(c)
        ),
    ).upper()


def number(text):
    value = str(text).strip().replace("−", "-")
    if value in {"", "-", "—", "None", "null"}:
        return None
    try:
        return Decimal(re.sub(r"\s+", "", value).replace(".", "").replace(",", "."))
    except InvalidOperation:
        return "invalid:" + value


def table_numbers(tables):
    counts = Counter()
    for table in tables:
        for row in table["rows"]:
            for value in row:
                value = str(value).strip()
                if re.fullmatch(r"[-−(]?\d[\d.,\s]*[)%]?", value):
                    # Keep signs and percent units; separate punctuation from
                    # lost/added digits. This does not prove cell alignment.
                    counts[re.sub(r"[\s.,]", "", value)] += 1
    return counts


def audit_abecip(tables, checks):
    roles = {}
    for table in tables:
        name = norm(table["name"])
        if "EVOLU" in name and "SALDO" in name:
            roles["poupanca"] = table
        elif "FINANCIAMENTOSIMOBILI" in name:
            roles["mensal"] = table
        elif "OPERACOESCOMRECURSOS" in name:
            roles["anual"] = table
        elif "AQUISICAO" in name and "CONSTRUCAO" in name:
            roles["total"] = table
        elif "AQUISICAO" in name:
            roles["aquisicao"] = table
        elif "CONSTRUCAO" in name:
            roles["construcao"] = table
    observed = []
    for check in checks:
        section, rowid, field = check["secao"], check["linha"], check["campo"]
        try:
            if section in {"saldos", "captacoes", "financiamentos_mensais"}:
                table = roles["mensal" if section == "financiamentos_mensais" else "poupanca"]
                row = table["rows"][MONTHS.index(rowid)]
                column = {"saldos": 7, "captacoes": 11}.get(section)
                if column is None:
                    column = 7 if field == "unidades_financiadas" else 10
            elif section == "historico_anual":
                table = roles["anual"]
                row = next(r for r in table["rows"] if str(r[0]).strip() == rowid)
                column = (
                    (2 if field == "unidades_financiadas" else 4)
                    if len(table["schema"]) == 6
                    else (1 if field == "unidades_financiadas" else 3)
                )
            else:
                modality, institution = ast.literal_eval(rowid)
                table = roles[modality]
                row = next(r for r in table["rows"] if norm(r[0]) == norm(institution))
                column = {
                    "volume_mensal_milhoes": 1,
                    "unidades_mensais": 2,
                    "volume_acumulado_ano_milhoes": 3,
                    "unidades_acumuladas_ano": 4,
                }[field]
            raw = row[column]
            observed.append(
                {
                    "section": section,
                    "row": rowid,
                    "field": field,
                    "expected": check["pdf"],
                    "observed": raw,
                    "equal": number(raw) == number(check["pdf"]),
                    "dash_in_pdf": check["ausente_no_pdf"],
                }
            )
        except (KeyError, IndexError, StopIteration) as error:
            observed.append(
                {
                    "section": section,
                    "row": rowid,
                    "field": field,
                    "expected": check["pdf"],
                    "equal": False,
                    "error": type(error).__name__,
                }
            )
    labels = []
    for role in ["poupanca", "mensal"]:
        for index, expected in enumerate(MONTHS):
            rows = roles.get(role, {}).get("rows", [])
            raw = rows[index][0] if index < len(rows) else None
            labels.append(
                {
                    "table": role,
                    "expected": expected,
                    "observed": raw,
                    "equal": raw is not None and raw.strip() == expected,
                }
            )
    return {
        "identified_tables": list(roles),
        "checks": len(observed),
        "correct": sum(c["equal"] for c in observed),
        "failures": [c for c in observed if not c["equal"]],
        "month_labels": labels,
        "headers": {
            role: roles[role]["schema"]
            for role in ["construcao", "aquisicao", "total"]
            if role in roles
        },
        "dash_cells": [c for c in observed if c.get("dash_in_pdf")],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, required=True)
    parser.add_argument("--referencias", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    reference = {r["periodo"]: r["verificacoes"] for r in json.loads(args.referencias.read_text())}
    report = []
    for item in json.loads((args.raiz / "amostra.json").read_text()):
        folder = args.raiz / "novo" / item["slug"]
        if not (folder / "meta.json").exists():
            continue
        meta = json.loads((folder / "meta.json").read_text())
        row = {
            "slug": item["slug"],
            "status": meta["status"],
            "seconds": meta.get("seconds"),
            "execution_id": meta["execution_id"],
        }
        if meta["status"] != "success":
            report.append(row)
            continue
        extraction = folder / "extraction"
        inventory = json.loads((extraction / "inventory.json").read_text())
        row["inventory_summary"] = inventory["summary"]
        row["reported_pages"] = inventory["document"]["num_pages"]
        metadata = json.loads((extraction / "metadata.json").read_text())
        row["missing_artifact_paths"] = [
            entry["path"]
            for entry in metadata["items"]
            if not (extraction / entry["path"]).is_file()
        ]
        log = (extraction / "runner.log").read_text()
        row["latin_model_in_log"] = "latin_PP-OCRv5_rec_mobile.onnx" in log
        row["traceback_in_log"] = "Traceback (most recent call last)" in log
        structures = extraction / "text_structures/text_structures.jsonl"
        row["text_structure_errors"] = []
        if structures.exists():
            row["text_structure_errors"] = [
                record["error"]
                for line in structures.read_text().splitlines()
                if line.strip()
                for record in [json.loads(line)]
                if record.get("error")
            ]
        tables = [
            json.loads(path.read_text())
            for path in sorted((extraction / "tables").glob("table*.json"))
        ]
        row["tables"] = len(tables)
        row["table_rows"] = sum(len(t["rows"]) for t in tables)
        row["charts"] = len(list((extraction / "charts").glob("chart*.json")))
        row["artifacts"] = sum(p.is_file() for p in extraction.rglob("*"))
        row["invalid_json"] = []
        for path in extraction.rglob("*"):
            if path.suffix == ".json":
                try:
                    json.loads(path.read_text())
                except (json.JSONDecodeError, UnicodeError):
                    row["invalid_json"].append(str(path.relative_to(extraction)))
            elif path.suffix == ".jsonl":
                try:
                    for line in path.read_text().splitlines():
                        if line.strip():
                            json.loads(line)
                except (json.JSONDecodeError, UnicodeError):
                    row["invalid_json"].append(str(path.relative_to(extraction)))
        coverage = cobertura.analisar(args.raiz / item["pdf"], extraction)
        row["pdf_pages"] = len(coverage)
        row["coverage"] = coverage
        baseline = args.raiz / "baseline" / item["slug"] / "extraction"
        if baseline.exists():
            diff = comparacao.comparar(baseline, extraction)
            row["table_comparison"] = {
                "before": diff["n_antigas"],
                "after": diff["n_novas"],
                "groups": dict(Counter(c for _, _, c in diff["grupos"])),
            }
            old_tables = [
                json.loads(p.read_text()) for p in (baseline / "tables").glob("table*.json")
            ]
            a, b = table_numbers(old_tables), table_numbers(tables)
            row["numeric_digits_comparison"] = {"removed": dict(a - b), "added": dict(b - a)}
            row["baseline_coverage"] = cobertura.analisar(args.raiz / item["pdf"], baseline)
            old_charts = [
                json.loads(p.read_text()) for p in (baseline / "charts").glob("chart*.json")
            ]
            new_charts = [
                json.loads(p.read_text()) for p in (extraction / "charts").glob("chart*.json")
            ]
            old_content = Counter(
                json.dumps([c["schema"], c["rows"]], ensure_ascii=False) for c in old_charts
            )
            new_content = Counter(
                json.dumps([c["schema"], c["rows"]], ensure_ascii=False) for c in new_charts
            )
            row["chart_comparison"] = {
                "before": len(old_charts),
                "after": len(new_charts),
                "identical_content": sum((old_content & new_content).values()),
                "changed_or_missing_before": list((old_content - new_content).elements()),
                "changed_or_new_after": list((new_content - old_content).elements()),
            }
        if item["entity"] == "abecip":
            row["pdf_value_audit"] = audit_abecip(tables, reference.get(item["period"], []))
            expected_header = {"2026-07": "JUL/2026", "2026-08": "AGO/2026", "2026-09": "SET/2026"}[
                item["period"]
            ]
            row["period_header_checks"] = {
                role: expected_header in norm(" ".join(schema))
                for role, schema in row["pdf_value_audit"]["headers"].items()
            }
        report.append(row)
        print(
            item["slug"],
            "tables",
            row["tables"],
            "rows",
            row["table_rows"],
            "charts",
            row["charts"],
            flush=True,
        )
    args.saida.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()

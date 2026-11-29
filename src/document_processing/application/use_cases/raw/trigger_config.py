"""Disparo opt-in da raw somente apos publicacao homologada do fallback."""

from __future__ import annotations

import re


def raw_trigger_confs(publication: dict, enabled_domains: str = "") -> list[dict]:
    enabled = {part.strip() for part in enabled_domains.split(",") if part.strip()}
    if enabled - {"abecip", "construtoras"}:
        raise ValueError("RAW_AUTO_INGEST_DOMAINS aceita abecip e construtoras.")
    if not enabled:
        return []
    if publication.get("status") != "publicado":
        raise ValueError("Disparo raw exige publicacao aprovada.")
    key = str(publication.get("validation_object_key") or "")
    match = re.fullmatch(
        r"fallback/(abecip|construtoras)/[a-z0-9-]+/document_id=[^/]+/"
        r"execution_id=[^/]+/revalidation/validacao_layout_signature.json", key,
    )
    if not match:
        raise ValueError("Publicacao sem caminho de revalidacao reconhecido.")
    domain = match.group(1)
    if domain not in enabled:
        return []
    root = key.rsplit("/", 1)[0]
    if publication.get("candidate_layout_object_key") != root.rsplit("/", 1)[0] + "/layout_signature_candidato.json":
        raise ValueError("Candidato e validacao pertencem a publicacoes diferentes.")
    return [{
        "dominio": domain,
        "schema_object_keys": [root + "/schema_saida_resolvido.json"],
        "simular": False,
    }]

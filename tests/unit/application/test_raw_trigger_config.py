import pytest

from document_processing.application.use_cases.raw.trigger_config import raw_trigger_confs


def publication(domain="construtoras"):
    root = f"fallback/{domain}/entidade/document_id=document/execution_id=fallback"
    return {
        "status": "publicado",
        "candidate_layout_object_key": root + "/layout_signature_candidato.json",
        "validation_object_key": root + "/revalidation/validacao_layout_signature.json",
    }


def test_disabled_by_default():
    assert raw_trigger_confs({}) == []


def test_auto_ingestion_can_exclude_abecip():
    assert raw_trigger_confs(publication("abecip"), "construtoras") == []


def test_exact_approved_schema_is_forwarded():
    p = publication()
    [conf] = raw_trigger_confs(p, "construtoras")
    assert conf == {
        "dominio": "construtoras", "simular": False,
        "schema_object_keys": [p["validation_object_key"].replace("validacao_layout_signature.json", "schema_saida_resolvido.json")],
    }


def test_both_domains_can_be_enabled():
    assert raw_trigger_confs(publication("abecip"), " abecip, construtoras ")[0]["dominio"] == "abecip"


@pytest.mark.parametrize("change", [
    {"status": "reprovado"},
    {"validation_object_key": "execucoes/abecip/schema_saida_resolvido.json"},
    {"candidate_layout_object_key": "fallback/outro/layout_signature_candidato.json"},
])
def test_invalid_publication_cannot_trigger_raw(change):
    with pytest.raises(ValueError):
        raw_trigger_confs({**publication(), **change}, "construtoras")


def test_unknown_domain_is_configuration_error():
    with pytest.raises(ValueError):
        raw_trigger_confs(publication(), "construtoras,typo")

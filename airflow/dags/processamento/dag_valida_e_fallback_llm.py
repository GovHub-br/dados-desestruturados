from __future__ import annotations

import logging
import os
import re

from airflow.decorators import dag, task
from airflow.exceptions import AirflowFailException
from airflow.operators.python import get_current_context
from airflow.operators.trigger_dagrun import TriggerDagRunOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.utils.trigger_rule import TriggerRule

from dags._shared.airflow_defaults import AirflowDefaults
from dags._shared.dependencies import (
    build_construtoras_payload_builder,
    build_execution_tracer,
    build_fallback_llm_service,
)


def _resolve_fallback_max_active_runs() -> int:
    """LLM local (`ollama`) e um recurso compartilhado de 1 requisicao por vez;
    provedor via API (`openai`/compativel) aceita documentos em paralelo.
    `FALLBACK_LLM_MAX_ACTIVE_RUNS` ajusta o teto sem mudar o provedor.
    """
    if os.getenv("FALLBACK_LLM_PROVIDER", "openai").strip().lower() == "ollama":
        return 1
    override = os.getenv("FALLBACK_LLM_MAX_ACTIVE_RUNS", "").strip()
    if override.isdigit() and int(override) > 0:
        return int(override)
    return 5


REQUIRED_FALLBACK_CONF_FIELDS = (
    "document_id",
    "execution_id",
    "manifest_key",
    "trigger_origin_dag",
)


@task(multiple_outputs=False)
def montar_runtime() -> dict[str, object]:
    return build_construtoras_payload_builder().build_fallback_runtime()


@task(multiple_outputs=False)
def validar_conf_fallback() -> dict[str, object]:
    context = get_current_context()
    dag_run = context.get("dag_run")
    conf = getattr(dag_run, "conf", None) or {}
    if not isinstance(conf, dict):
        raise AirflowFailException("dag_run.conf da DAG 3 deve ser um objeto JSON.")

    missing = [
        field
        for field in REQUIRED_FALLBACK_CONF_FIELDS
        if not str(conf.get(field, "")).strip()
    ]
    entity_slug = str(conf.get("entity_slug") or conf.get("company_slug") or "").strip()
    if not entity_slug:
        missing.append("entity_slug (ou company_slug legado)")
    if missing:
        raise AirflowFailException(
            "dag_run.conf da DAG 3 incompleto. "
            f"Campos obrigatorios ausentes ou vazios: {', '.join(missing)}."
        )

    fallback_context = {
        field: str(conf[field]).strip()
        for field in REQUIRED_FALLBACK_CONF_FIELDS
    }
    fallback_context["entity_slug"] = entity_slug
    domain = str(conf.get("domain", "")).strip()
    if domain:
        fallback_context["domain"] = domain
    entity_name = str(conf.get("entity_name") or conf.get("company_name") or "").strip()
    if entity_name:
        fallback_context["entity_name"] = entity_name
    legacy_company_slug = str(conf.get("company_slug", "")).strip()
    if legacy_company_slug:
        fallback_context["company_slug"] = legacy_company_slug
    run_id = str(getattr(dag_run, "run_id", "") or "").strip()
    normalized_run_id = re.sub(r"[^A-Za-z0-9_.=-]+", "_", run_id).strip("_")
    if not normalized_run_id:
        raise AirflowFailException("dag_run.run_id da DAG 3 ausente ou invalido.")
    if normalized_run_id.startswith("dag_valida_e_fallback_llm__"):
        fallback_execution_id = normalized_run_id
    else:
        fallback_execution_id = f"dag_valida_e_fallback_llm__{normalized_run_id}"
    fallback_context["source_execution_id"] = fallback_context["execution_id"]
    fallback_context["fallback_execution_id"] = fallback_execution_id
    for optional_field in ("fallback_mode", "motivo", "contrato_semantico_uri"):
        value = str(conf.get(optional_field, "")).strip()
        if value:
            fallback_context[optional_field] = value
    logging.info("Contexto de fallback validado: %s", fallback_context)
    return fallback_context


@task(multiple_outputs=False)
def carregar_artefatos_fallback(fallback_context: dict[str, object]) -> dict[str, object]:
    try:
        loaded_context = build_fallback_llm_service().load_fallback_context(fallback_context)
    except RuntimeError as exc:
        raise AirflowFailException(str(exc)) from exc
    logging.info("Artefatos de fallback carregados: %s", loaded_context)
    return loaded_context


@task(multiple_outputs=False)
def classificar_falha_fallback(loaded_context: dict[str, object]) -> dict[str, object]:
    classification = loaded_context.get("fallback_classification")
    if not isinstance(classification, dict):
        raise AirflowFailException(
            "Classificacao de fallback ausente no contexto carregado da DAG 3."
        )

    scope = str(classification.get("fallback_scope", "")).strip()
    if scope == build_fallback_llm_service().UNSUPPORTED_SCOPE:
        reasons = classification.get("motivos", [])
        raise AirflowFailException(
            "Fallback automatico recusado para esta falha. "
            f"Classificacao: {scope}. Motivos: {reasons}."
        )

    logging.info("Classificacao deterministica de fallback: %s", classification)
    return classification


@task(multiple_outputs=False)
def montar_contexto_problema_fallback(loaded_context: dict[str, object]) -> dict[str, object]:
    problem_context = loaded_context.get("fallback_problem_context")
    if not isinstance(problem_context, dict):
        raise AirflowFailException(
            "Contexto estruturado do problema ausente no carregamento da DAG 3."
        )
    logging.info("Contexto estruturado do problema de fallback: %s", problem_context)
    return problem_context


@task(multiple_outputs=False)
def gerar_layout_candidato_llm(
    fallback_problem_context: dict[str, object],
) -> dict[str, object]:
    try:
        llm_response = build_fallback_llm_service().generate_candidate_layout(
            fallback_problem_context
        )
    except RuntimeError as exc:
        raise AirflowFailException(str(exc)) from exc

    candidate_layout = llm_response.get("candidate_layout")
    logging.info("Layout signature candidato gerado pela LLM: %s", candidate_layout)
    return llm_response


@task(multiple_outputs=False)
def persistir_layout_candidato(
    candidate_layout_response: dict[str, object],
    loaded_context: dict[str, object],
) -> dict[str, object]:
    try:
        persisted = build_fallback_llm_service().persist_candidate_layout(
            candidate_layout_response,
            loaded_context,
        )
    except RuntimeError as exc:
        raise AirflowFailException(str(exc)) from exc
    logging.info("Layout signature candidato persistido: %s", persisted)
    return persisted


@task(multiple_outputs=False)
def montar_conf_revalidacao_dag2(
    persisted_candidate: dict[str, object],
    loaded_context: dict[str, object],
) -> dict[str, object]:
    try:
        revalidation_conf = build_fallback_llm_service().build_revalidation_conf(
            persisted_candidate,
            loaded_context,
        )
    except RuntimeError as exc:
        raise AirflowFailException(str(exc)) from exc
    logging.info("Conf para revalidacao do layout candidato na DAG 2: %s", revalidation_conf)
    return revalidation_conf


@task(multiple_outputs=False)
def avaliar_revalidacao_candidato(
    revalidation_conf: dict[str, object],
) -> dict[str, object]:
    try:
        result = build_fallback_llm_service().evaluate_revalidation_result(revalidation_conf)
    except RuntimeError as exc:
        raise AirflowFailException(str(exc)) from exc
    logging.info("Resultado da revalidacao do layout candidato: %s", result)
    return result


# A escolha da proxima versao e a escrita do ponteiro precisam ser sequenciais.
@task(multiple_outputs=False, max_active_tis_per_dag=1)
def publicar_nova_versao_layout(
    revalidation_result: dict[str, object],
    revalidation_conf: dict[str, object],
) -> dict[str, object]:
    try:
        publication = build_fallback_llm_service().publish_validated_layout_version(
            revalidation_result,
            revalidation_conf,
        )
    except RuntimeError as exc:
        raise AirflowFailException(str(exc)) from exc
    logging.info("Nova versao de layout signature publicada: %s", publication)
    return publication


@task(multiple_outputs=False)
def preparar_ingestao_raw(publication: dict[str, object]) -> list[dict]:
    from document_processing.application.use_cases.raw.trigger_config import raw_trigger_confs

    return raw_trigger_confs(publication, os.getenv("RAW_AUTO_INGEST_DOMAINS", ""))


@task(multiple_outputs=False)
def registrar_planejamento(
    runtime: dict[str, object],
    fallback_context: dict[str, object],
    loaded_context: dict[str, object],
    fallback_classification: dict[str, object],
    fallback_problem_context: dict[str, object],
    candidate_layout_response: dict[str, object],
    persisted_candidate: dict[str, object],
    revalidation_conf: dict[str, object],
    revalidation_result: dict[str, object],
    published_layout: dict[str, object],
) -> dict[str, object]:
    planning = {
        "runtime": runtime,
        "fallback_context": fallback_context,
        "loaded_context": loaded_context,
        "fallback_classification": fallback_classification,
        "fallback_problem_context": fallback_problem_context,
        "candidate_layout_response": candidate_layout_response,
        "persisted_candidate": persisted_candidate,
        "revalidation_conf": revalidation_conf,
        "revalidation_result": revalidation_result,
        "published_layout": published_layout,
        "status": "layout_signature_publicado_com_nova_versao",
    }
    logging.info("Planejamento DAG 3: %s", planning)
    return planning


@task(multiple_outputs=False, trigger_rule=TriggerRule.ALL_DONE)
def observar_execucao_fallback(fallback_context: dict[str, object]) -> dict[str, object]:
    """Projeta a execucao de fallback para o Langfuse.

    Roda com `ALL_DONE` de proposito: execucoes que falharam sao justamente as
    que mais precisam de metrica. A observabilidade nunca falha a DAG.
    """
    resultado = build_execution_tracer().trace_fallback_execution(
        fallback_context=fallback_context
    )
    logging.info("Observabilidade DAG 3: %s", resultado)
    return resultado


@dag(
    dag_id="dag_valida_e_fallback_llm",
    schedule=None,
    start_date=AirflowDefaults.start_date,
    catchup=False,
    max_active_runs=_resolve_fallback_max_active_runs(),
    default_args=AirflowDefaults.default_args(),
    tags=AirflowDefaults.tags("fallback", "llm"),
)
def dag_valida_e_fallback_llm() -> None:
    inicio = EmptyOperator(task_id="inicio")
    fim = EmptyOperator(task_id="fim", trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS)

    runtime = montar_runtime()
    fallback_context = validar_conf_fallback()
    loaded_context = carregar_artefatos_fallback(fallback_context)
    fallback_classification = classificar_falha_fallback(loaded_context)
    fallback_problem_context = montar_contexto_problema_fallback(loaded_context)
    candidate_layout_response = gerar_layout_candidato_llm(fallback_problem_context)
    persisted_candidate = persistir_layout_candidato(candidate_layout_response, loaded_context)
    revalidation_conf = montar_conf_revalidacao_dag2(persisted_candidate, loaded_context)
    revalidar_candidato_dag2 = TriggerDagRunOperator(
        task_id="revalidar_candidato_dag2",
        trigger_dag_id="dag_resolve_schema_saida",
        conf=revalidation_conf,
        wait_for_completion=True,
        deferrable=True,
        reset_dag_run=False,
        allowed_states=["success"],
        failed_states=["failed"],
        poke_interval=20,
    )
    revalidation_result = avaliar_revalidacao_candidato(revalidation_conf)
    published_layout = publicar_nova_versao_layout(revalidation_result, revalidation_conf)
    raw_confs = preparar_ingestao_raw(published_layout)
    disparar_raw = TriggerDagRunOperator.partial(
        task_id="disparar_ingestao_raw",
        trigger_dag_id="dag_ingere_raw",
        wait_for_completion=False,
    ).expand(conf=raw_confs)
    planejamento = registrar_planejamento(
        runtime,
        fallback_context,
        loaded_context,
        fallback_classification,
        fallback_problem_context,
        candidate_layout_response,
        persisted_candidate,
        revalidation_conf,
        revalidation_result,
        published_layout,
    )

    observabilidade = observar_execucao_fallback(fallback_context)

    (
        inicio
        >> runtime
        >> fallback_context
        >> loaded_context
        >> fallback_classification
        >> fallback_problem_context
        >> candidate_layout_response
        >> persisted_candidate
        >> revalidation_conf
        >> revalidar_candidato_dag2
        >> revalidation_result
        >> published_layout
        >> planejamento
        >> observabilidade
        >> fim
    )

    disparar_raw >> fim


dag_valida_e_fallback_llm()

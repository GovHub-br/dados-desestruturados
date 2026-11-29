"""Fábricas explícitas de dependências para as DAGs do Airflow.

Este é o único ponto da camada Airflow que conhece os adaptadores concretos.
Os casos de uso continuam importáveis e testáveis sem Airflow.
"""

from functools import lru_cache

from document_processing.application.use_cases.documents import (
    MonitoredSourceIngestionUseCase,
    SourceDocumentProcessingUseCase,
)
from document_processing.application.use_cases.fallback import FallbackLlmService
from document_processing.application.use_cases.observability import AtlasExecutionTracer
from document_processing.application.use_cases.resolution import ResolveSchemaUseCase
from document_processing.application.use_cases.runtime_payloads import ConstrutorasPayloadBuilder
from document_processing.infrastructure.abecip import AbecipInformativosClient
from document_processing.infrastructure.docling import DoclingPipelineClient
from document_processing.infrastructure.governance import OperationalMetadataClient
from document_processing.infrastructure.llm import FallbackLlmClient, HttpClient
from document_processing.infrastructure.ri.ri_results_gateway import RiResultsClient
from document_processing.infrastructure.storage import MinioStorageClient
from document_processing.shared.config import (
    PROJECT_PATHS,
    LocalPlatformConfig,
    RuntimeConfigLoader,
)


@lru_cache(maxsize=1)
def _settings() -> tuple[RuntimeConfigLoader, LocalPlatformConfig]:
    loader = RuntimeConfigLoader()
    return loader, loader.load_local_platform_config()


@lru_cache(maxsize=1)
def build_source_document_processing_use_case() -> SourceDocumentProcessingUseCase:
    """Monta o caso de uso da DAG 1 com adaptadores concretos explícitos."""
    loader, config = _settings()
    http_client = HttpClient()
    return SourceDocumentProcessingUseCase(
        config=config,
        config_loader=loader,
        http_client=http_client,
        ri_client=RiResultsClient(http_client=http_client),
        minio_client=MinioStorageClient(config),
        docling_client=DoclingPipelineClient(
            config_loader=loader,
            http_client=http_client,
        ),
    )


@lru_cache(maxsize=1)
def build_abecip_monitor_use_case() -> MonitoredSourceIngestionUseCase:
    """Monta o monitor dos informativos mensais da ABECIP com adaptadores concretos."""
    loader, config = _settings()
    http_client = HttpClient()
    return MonitoredSourceIngestionUseCase(
        source=AbecipInformativosClient(http_client=http_client),
        respect_raw_checkpoints=True,
        http_client=http_client,
        config=config,
        config_loader=loader,
        minio_client=MinioStorageClient(config),
    )


@lru_cache(maxsize=1)
def build_resolution_use_case() -> ResolveSchemaUseCase:
    """Monta o caso de uso da DAG 2 com o repositório MinIO explícito."""
    loader, config = _settings()
    return ResolveSchemaUseCase(
        config_loader=loader,
        project_paths=PROJECT_PATHS,
        minio_client=MinioStorageClient(config),
    )


@lru_cache(maxsize=1)
def build_construtoras_payload_builder() -> ConstrutorasPayloadBuilder:
    """Monta o gerador de runtime legado da DAG 2 sem importar plugins."""
    loader, _config = _settings()
    return ConstrutorasPayloadBuilder(
        config_loader=loader,
        project_paths=PROJECT_PATHS,
        docling_client=DoclingPipelineClient(config_loader=loader),
        metadata_client=OperationalMetadataClient(),
    )


@lru_cache(maxsize=1)
def build_fallback_llm_service() -> FallbackLlmService:
    """Monta o caso de uso da DAG 3 com clientes concretos explícitos."""
    loader, config = _settings()
    http_client = HttpClient()
    return FallbackLlmService(
        config_loader=loader,
        minio_client=MinioStorageClient(config),
        llm_client=FallbackLlmClient(
            config_loader=loader,
            http_client=http_client,
        ),
    )


@lru_cache(maxsize=1)
def build_execution_tracer() -> AtlasExecutionTracer:
    """Monta o projetor de execucoes para o Langfuse com clientes concretos."""
    loader, config = _settings()
    return AtlasExecutionTracer(
        config_loader=loader,
        minio_client=MinioStorageClient(config),
    )


@lru_cache(maxsize=1)
def build_historical_ingestion_use_case():
    from document_processing.application.use_cases.documents.historical_ingestion import (
        HistoricalIngestionUseCase,
    )

    loader, config = _settings()
    http_client = HttpClient()
    abecip = AbecipInformativosClient(http_client=http_client)
    return HistoricalIngestionUseCase(
        abecip_source=abecip,
        ri_source=RiResultsClient(http_client=http_client),
        ingestion=MonitoredSourceIngestionUseCase(
            source=abecip, http_client=http_client, config=config, config_loader=loader,
            minio_client=MinioStorageClient(config), reuse_existing_origins=True,
        ),
    )


@lru_cache(maxsize=1)
def build_raw_ingestion_use_case():
    from document_processing.application.use_cases.raw.ingestion import RawIngestionUseCase
    from document_processing.infrastructure.storage.raw_repository import RawRepository
    from document_processing.shared.config.raw import load_raw_storage_config

    _loader, config = _settings()
    return RawIngestionUseCase(
        source=MinioStorageClient(config), target=RawRepository(load_raw_storage_config()),
    )

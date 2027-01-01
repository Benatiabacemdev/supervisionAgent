from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from langfuse.span_filter import is_default_export_span
from langfuse.types import MaskOtelSpansParams, MaskOtelSpansResult, OtelSpanPatch
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.trace import Status

MASQUE = "<masqué>"

# Champs qui peuvent contenir du texte : remplacés par MASQUE.
TEXTES = (
    "langfuse.observation.input",
    "langfuse.observation.output",
    "langfuse.observation.status_message",
)

# Champs techniques envoyés tels quels. Tout ce qui n'est pas listé est supprimé.
AUTORISES = (
    "langfuse.trace.name",
    "langfuse.observation.type",
    "langfuse.observation.level",
    "langfuse.observation.model.",
    "langfuse.observation.usage_details",
    "langfuse.observation.cost_details",
    "langfuse.observation.completion_start_time",
    "langfuse.observation.metadata.langgraph_node",
    "langfuse.observation.metadata.langgraph_step",
    "langfuse.environment",
    "langfuse.release",
    "langfuse.version",
    "langfuse.internal.",
)


def masquer(*, params: MaskOtelSpansParams) -> MaskOtelSpansResult:
    """Retire le contenu des traces juste avant l'envoi. En cas d'erreur ici, Langfuse n'envoie rien."""
    return MaskOtelSpansResult(span_patches={
        identifiant: OtelSpanPatch(
            set_attributes={cle: MASQUE for cle in TEXTES if cle in span.attributes},
            delete_attributes=tuple(cle for cle in span.attributes if not cle.startswith(AUTORISES)),
        )
        for identifiant, span in params.spans.items()
    })


def vider_statut(span: ReadableSpan) -> bool:
    """Retire le message d'erreur du statut, que masquer() ne peut pas modifier. Garde le filtre par défaut."""
    span._status = Status(span.status.status_code)
    return is_default_export_span(span)


def creer_handler(masquage: bool, **options) -> CallbackHandler:
    """Crée le client Langfuse, avec ou sans masquage, et le handler qui l'utilise."""
    if masquage:
        options |= {"mask_otel_spans": masquer, "should_export_span": vider_statut}
    Langfuse(**options)
    return CallbackHandler(public_key=options.get("public_key"))

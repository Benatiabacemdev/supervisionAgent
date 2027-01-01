import pytest
from langchain_core.messages import AIMessage, HumanMessage
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import config
import main
import tools
import traces

SECRET = "texte-confidentiel"


class FauxModele:
    def __init__(self):
        self.reponses = [
            AIMessage(SECRET, tool_calls=[{"name": "chat_logs", "args": {"days": SECRET}, "id": "1"}]),
            AIMessage(SECRET),
        ]

    def invoke(self, messages):
        return self.reponses.pop(0)


@pytest.fixture
def envoyer(monkeypatch):
    """Joue une question et renvoie ce qui serait envoyé à Langfuse, sans réseau."""

    def _envoyer(masquage, erreur=None):
        def logs(*args):
            if erreur:
                raise erreur
            return [{"question": SECRET}]

        export = InMemorySpanExporter()
        provider = TracerProvider()
        cle = f"pk-test-{masquage}-{erreur is not None}"
        handler = traces.creer_handler(
            masquage, public_key=cle, secret_key="sk-test", base_url="http://localhost:9",
            tracer_provider=provider, span_exporter=export)
        monkeypatch.setattr(main, "llm_with_tools", FauxModele())
        monkeypatch.setattr(tools, "get_chat_logs", logs)
        main.vpsGraph.invoke({"messages": [HumanMessage(SECRET)]}, config={"callbacks": [handler]})
        provider.force_flush()
        return [s.to_json() for s in export.get_finished_spans()]

    return _envoyer


@pytest.mark.parametrize("erreur", [None, RuntimeError(SECRET)])
def test_masquage_actif(envoyer, erreur):
    spans = envoyer(True, erreur)
    assert spans
    assert not any(SECRET in s for s in spans)
    assert any("chat_logs" in s for s in spans)  # le nom du tool reste visible


def test_masquage_inactif(envoyer):
    assert any(SECRET in s for s in envoyer(False))


@pytest.mark.parametrize("valeur, attendu", [
    (None, True), ("", True), ("true", True), ("faute", True), ("false", False), (" FALSE ", False),
])
def test_parametre(valeur, attendu):
    assert config.lire_masquage(valeur) is attendu

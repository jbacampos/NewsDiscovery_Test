"""Configuração da integração com o NewsCatcher (preparação de infraestrutura).

Este módulo é **separado** dos coletores existentes (Google News/GDELT) e
ainda não realiza nenhuma chamada à API. Suas responsabilidades são:

- ler a API key de ``local_secrets.py`` (arquivo local, ignorado pelo Git);
- validar se a chave foi configurada;
- nunca exibir a chave em mensagens de erro, ``repr`` ou logs;
- disponibilizar a configuração (base URL, timeout) para os futuros
  módulos de consulta.

O arquivo ``secrets.py`` da biblioteca padrão **não** é utilizado, para
evitar conflito de nomes: as credenciais vivem em ``local_secrets.py``,
na raiz do projeto, a partir do modelo versionado
``local_secrets.example.py``.

Estado atual: infraestrutura preparada, **não operacional** para coleta.
Nenhuma consulta foi implementada ainda.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SECRETS_PATH = PROJECT_ROOT / "local_secrets.py"
EXAMPLE_PATH = PROJECT_ROOT / "local_secrets.example.py"

#: Host oficial da nova News API (POST /news-api/search, x-api-key).
#: O endpoint legado v3 (v3-api.newscatcherapi.com, x-api-token) é
#: incompatível com chaves da nova API — ver docs/NEWSCATCHER.md.
DEFAULT_BASE_URL = "https://api.newscatcherapi.com"
DEFAULT_TIMEOUT = 15
API_TOKEN_HEADER = "x-api-key"
USER_AGENT = "NewsDiscovery_Test/0.1"  # mesmo identificador dos demais coletores
MASKED_KEY = "***"  # placeholder — a chave real nunca aparece em repr/logs

_MISSING_FILE_MESSAGE = (
    "Credenciais do NewsCatcher não encontradas: o arquivo "
    f"{SECRETS_PATH.name} não existe na raiz do projeto. "
    f"Copie {EXAMPLE_PATH.name} para {SECRETS_PATH.name} e preencha "
    "NEWSCATCHER_API_KEY com a sua chave."
)
_EMPTY_KEY_MESSAGE = (
    "NEWSCATCHER_API_KEY está vazia em local_secrets.py. "
    "Preencha a chave real no arquivo local (nunca no modelo versionado)."
)
_INVALID_KEY_MESSAGE = "NEWSCATCHER_API_KEY deve ser uma string não vazia."


class NewsCatcherConfigError(RuntimeError):
    """Configuração do NewsCatcher ausente ou inválida (sem expor a chave)."""


def _load_module_from_path(path: Path):
    """Carrega um módulo Python a partir de um caminho explícito."""
    spec = importlib.util.spec_from_file_location("_newsdiscovery_local_secrets", path)
    if spec is None or spec.loader is None:
        raise NewsCatcherConfigError(_MISSING_FILE_MESSAGE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_api_key(secrets_path: Path | None = None) -> str:
    """Lê ``NEWSCATCHER_API_KEY`` de ``local_secrets.py`` (raiz do projeto).

    Levanta :class:`NewsCatcherConfigError` com mensagem acionável — e sem
    nenhum trecho da chave — quando o arquivo não existe, a variável está
    ausente/vazia ou não é uma string.
    """
    path = Path(secrets_path) if secrets_path is not None else SECRETS_PATH
    if not path.is_file():
        raise NewsCatcherConfigError(
            "Credenciais do NewsCatcher não encontradas: o arquivo "
            f"{path.name} não existe em {path.parent}. "
            f"Copie {EXAMPLE_PATH.name} para {path.name} e preencha "
            "NEWSCATCHER_API_KEY com a sua chave."
        )
    module = _load_module_from_path(path)
    key = getattr(module, "NEWSCATCHER_API_KEY", None)
    if not isinstance(key, str):
        raise NewsCatcherConfigError(_INVALID_KEY_MESSAGE)
    key = key.strip()
    if not key:
        raise NewsCatcherConfigError(_EMPTY_KEY_MESSAGE)
    return key


@dataclass(frozen=True)
class NewsCatcherConfig:
    """Configuração resolvida para os futuros módulos de consulta.

    O campo ``api_key`` é excluído do ``repr`` (``compare=False`` +
    ``repr=False``) para que a chave nunca apareça em logs, tracebacks
    formatados pelo dataclass ou depuradores.
    """

    api_key: str = field(repr=False, compare=False)
    base_url: str = DEFAULT_BASE_URL
    timeout: float = DEFAULT_TIMEOUT

    def __post_init__(self) -> None:
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            raise NewsCatcherConfigError(_EMPTY_KEY_MESSAGE)
        object.__setattr__(self, "api_key", self.api_key.strip())
        base_url = (self.base_url or "").rstrip("/")
        if not base_url.startswith("https://"):
            raise NewsCatcherConfigError(
                "base_url do NewsCatcher deve ser uma URL https://… válida."
            )
        object.__setattr__(self, "base_url", base_url)
        if self.timeout is None or float(self.timeout) <= 0:
            raise NewsCatcherConfigError("timeout do NewsCatcher deve ser positivo.")

    @classmethod
    def from_local_secrets(
        cls,
        *,
        secrets_path: Path | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> NewsCatcherConfig:
        """Constrói a configuração lendo a chave de ``local_secrets.py``."""
        return cls(
            api_key=read_api_key(secrets_path),
            base_url=base_url,
            timeout=timeout,
        )

    @property
    def auth_headers(self) -> dict[str, str]:
        """Cabeçalhos de autenticação para as futuras consultas.

        Expõe a chave **apenas** ao cliente HTTP, no momento da chamada;
        quem constrói os headers não deve logá-los.
        """
        return {API_TOKEN_HEADER: self.api_key}

    @property
    def masked_api_key(self) -> str:
        """Representação mascarada da chave, segura para logs."""
        return MASKED_KEY


def ensure_project_root_on_path() -> Path:
    """Garante a raiz do projeto em ``sys.path`` (para importar local_secrets)."""
    root = str(PROJECT_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    return PROJECT_ROOT

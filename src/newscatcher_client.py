"""Cliente HTTP mínimo para a News API do NewsCatcher (infraestrutura).

Este módulo **não** implementa consultas, parâmetros de busca nem
processamento de artigos — apenas prepara o transporte para experimentos
futuros:

- endpoint base configurável (host oficial da nova News API);
- autenticação pelo cabeçalho HTTP ``x-api-key`` (nova API; o legado v3
  usava ``x-api-token`` e é incompatível com as chaves atuais);
- timeout configurável;
- tratamento básico de erros HTTP (401/403/429/5xx/outros) e de falhas
  de conexão/timeout;
- **sem retries automáticos** nesta primeira versão;
- a API key nunca é registrada em logs nem incluída nas mensagens de erro.

A sessão HTTP é injetável (mesmo padrão dos coletores existentes), o que
permite testar tudo offline com uma sessão fake — nenhuma chamada real
é feita pelos testes.

Estado: infraestrutura preparada, **não operacional** para coleta até a
implementação da primeira consulta em experimento posterior.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import requests

from newscatcher_config import (
    API_TOKEN_HEADER,
    USER_AGENT,
    NewsCatcherConfig,
    NewsCatcherConfigError,
)

logger = logging.getLogger(__name__)


class NewsCatcherError(RuntimeError):
    """Erro base do cliente NewsCatcher (nunca contém a API key)."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class NewsCatcherAuthError(NewsCatcherError):
    """HTTP 401/403 — chave ausente, inválida ou sem permissão."""


class NewsCatcherRateLimitError(NewsCatcherError):
    """HTTP 429 — limite de requisições excedido (não repetir)."""


class NewsCatcherServerError(NewsCatcherError):
    """HTTP 5xx — falha temporária do serviço."""


class NewsCatcherConnectionError(NewsCatcherError):
    """Falha de conexão/timeout/DNS ao alcançar a API."""


_STATUS_TO_ERROR: dict[int, type[NewsCatcherError]] = {
    401: NewsCatcherAuthError,
    403: NewsCatcherAuthError,
    429: NewsCatcherRateLimitError,
}


def _error_for_status(status_code: int) -> type[NewsCatcherError]:
    if status_code in _STATUS_TO_ERROR:
        return _STATUS_TO_ERROR[status_code]
    if 500 <= status_code <= 599:
        return NewsCatcherServerError
    return NewsCatcherError


def _describe_status(status_code: int) -> str:
    hints = {
        401: "verifique NEWSCATCHER_API_KEY em local_secrets.py",
        403: "verifique a chave e as permissões do plano",
        429: "limite de requisições excedido; não repetir a chamada",
    }
    hint = hints.get(status_code)
    if hint:
        return f"HTTP {status_code}: {hint}"
    if 500 <= status_code <= 599:
        return f"HTTP {status_code}: erro temporário do serviço"
    return f"HTTP {status_code}: erro inesperado da API"


class NewsCatcherClient:
    """Transporte HTTP para a News API — ainda sem consultas implementadas."""

    def __init__(
        self,
        config: NewsCatcherConfig,
        *,
        session=None,
    ) -> None:
        if config is None:
            raise NewsCatcherConfigError(
                "NewsCatcherClient exige uma NewsCatcherConfig válida."
            )
        self._config = config
        self._session = session if session is not None else requests.Session()

    @property
    def config(self) -> NewsCatcherConfig:
        return self._config

    @property
    def base_url(self) -> str:
        return self._config.base_url

    @property
    def timeout(self) -> float:
        return self._config.timeout

    def build_headers(self, extra: Mapping[str, str] | None = None) -> dict[str, str]:
        """Monta os headers da requisição, incluindo ``x-api-key``.

        Headers extras fornecidos pelo chamador não podem sobrescrever a
        autenticação. O resultado contém a chave — não deve ser logado.
        """
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        }
        if extra:
            for name, value in extra.items():
                if name.lower() == API_TOKEN_HEADER.lower():
                    continue
                headers[name] = value
        headers[API_TOKEN_HEADER] = self._config.api_key
        return headers

    def build_url(self, path: str) -> str:
        """Concatena base URL e caminho (sem consultar a API)."""
        return f"{self._config.base_url}/{path.lstrip('/')}"

    def get_json(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict:
        """Executa **uma** requisição GET e retorna o JSON (sem retries).

        Ponto único de transporte para os futuros módulos de consulta.
        Erros são traduzidos para exceções tipadas sem expor a chave;
        o corpo de erro da API não é incluído nas mensagens.

        Levanta:
            NewsCatcherAuthError: HTTP 401/403.
            NewsCatcherRateLimitError: HTTP 429.
            NewsCatcherServerError: HTTP 5xx.
            NewsCatcherError: demais HTTP não-2xx ou JSON inválido.
            NewsCatcherConnectionError: falha de conexão/timeout.
        """
        url = self.build_url(path)
        effective_timeout = self._config.timeout if timeout is None else timeout
        try:
            response = self._session.get(
                url,
                headers=self.build_headers(),
                params=dict(params) if params else None,
                timeout=effective_timeout,
            )
        except requests.RequestException as exc:
            # A mensagem do requests não contém headers; mesmo assim,
            # só registramos o tipo do erro — nunca URL com credenciais
            # nem o corpo da requisição.
            logger.warning(
                "NewsCatcher: falha de conexão (%s) ao chamar %s",
                type(exc).__name__,
                path,
            )
            raise NewsCatcherConnectionError(
                f"Falha de conexão com a API do NewsCatcher ({type(exc).__name__})."
            ) from exc

        status = int(response.status_code)
        if 200 <= status < 300:
            try:
                payload = response.json()
            except ValueError as exc:
                raise NewsCatcherError(
                    "Resposta da API do NewsCatcher não é JSON válido.",
                    status_code=status,
                ) from exc
            if not isinstance(payload, dict):
                raise NewsCatcherError(
                    "Resposta da API do NewsCatcher não é um objeto JSON.",
                    status_code=status,
                )
            return payload

        error_type = _error_for_status(status)
        logger.warning("NewsCatcher: erro HTTP %s ao chamar %s", status, path)
        raise error_type(_describe_status(status), status_code=status)

    def post_json(
        self,
        path: str,
        payload: Mapping[str, Any] | None = None,
        *,
        timeout: float | None = None,
    ) -> dict:
        """Executa **uma** requisição POST com corpo JSON (sem retries).

        Ponto único de transporte para a nova News API de busca
        (``POST /news-api/search``). Aplica as mesmas regras de
        autenticação, timeout e erros tipados de :meth:`get_json`;
        o corpo da requisição/resposta nunca é logado.
        """
        url = self.build_url(path)
        effective_timeout = self._config.timeout if timeout is None else timeout
        headers = self.build_headers({"Content-Type": "application/json"})
        try:
            response = self._session.post(
                url,
                headers=headers,
                json=dict(payload) if payload else None,
                timeout=effective_timeout,
            )
        except requests.RequestException as exc:
            logger.warning(
                "NewsCatcher: falha de conexão (%s) ao chamar %s",
                type(exc).__name__,
                path,
            )
            raise NewsCatcherConnectionError(
                f"Falha de conexão com a API do NewsCatcher ({type(exc).__name__})."
            ) from exc

        status = int(response.status_code)
        if 200 <= status < 300:
            try:
                data = response.json()
            except ValueError as exc:
                raise NewsCatcherError(
                    "Resposta da API do NewsCatcher não é JSON válido.",
                    status_code=status,
                ) from exc
            if not isinstance(data, dict):
                raise NewsCatcherError(
                    "Resposta da API do NewsCatcher não é um objeto JSON.",
                    status_code=status,
                )
            return data

        error_type = _error_for_status(status)
        logger.warning("NewsCatcher: erro HTTP %s ao chamar %s", status, path)
        raise error_type(_describe_status(status), status_code=status)

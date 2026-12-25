"""Testes offline da infraestrutura NewsCatcher (config + cliente HTTP).

Nenhum teste chama a rede nem exige uma API key válida: a sessão HTTP é
fake e a chave usada é sintética (``test-key-…``), apenas para verificar
que ela **nunca** aparece em reprs, mensagens de erro ou logs.
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
import requests

from newscatcher_client import (
    NewsCatcherAuthError,
    NewsCatcherClient,
    NewsCatcherConnectionError,
    NewsCatcherError,
    NewsCatcherRateLimitError,
    NewsCatcherServerError,
)
from newscatcher_config import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    NewsCatcherConfig,
    NewsCatcherConfigError,
    read_api_key,
)

SECRET = "test-key-NAO-DEVE-APARECER-12345"


class FakeResponse:
    def __init__(self, status_code=200, payload=None, json_error=False):
        self.status_code = status_code
        self._payload = {"ok": True} if payload is None else payload
        self._json_error = json_error

    def json(self):
        if self._json_error:
            raise ValueError("not json")
        return self._payload


class FakeSession:
    """Registra as chamadas e devolve respostas roteirizadas."""

    def __init__(self, response=None, exc=None):
        self._response = response if response is not None else FakeResponse()
        self._exc = exc
        self.calls = []

    def get(self, url, *, headers=None, params=None, timeout=None):
        self.calls.append(
            {"url": url, "headers": headers, "params": params, "timeout": timeout}
        )
        if self._exc is not None:
            raise self._exc
        return self._response

    def post(self, url, *, headers=None, json=None, timeout=None):
        self.calls.append(
            {"url": url, "headers": headers, "json": json, "timeout": timeout}
        )
        if self._exc is not None:
            raise self._exc
        return self._response


def write_secrets(tmp_path, body):
    path = tmp_path / "local_secrets.py"
    path.write_text(body, encoding="utf-8")
    return path


def make_client(session=None, **config_kwargs):
    config = NewsCatcherConfig(api_key=SECRET, **config_kwargs)
    return NewsCatcherClient(config, session=session or FakeSession())


def assert_secret_hidden(text, caplog=None):
    assert SECRET not in text
    if caplog is not None:
        assert SECRET not in caplog.text


# --- configuração: leitura de local_secrets.py ---


def test_read_api_key_from_local_secrets(tmp_path):
    path = write_secrets(tmp_path, f'NEWSCATCHER_API_KEY = "{SECRET}"\n')
    assert read_api_key(path) == SECRET


def test_read_api_key_strips_whitespace(tmp_path):
    path = write_secrets(tmp_path, f'NEWSCATCHER_API_KEY = "  {SECRET}  "\n')
    assert read_api_key(path) == SECRET


def test_missing_secrets_file_gives_actionable_message(tmp_path):
    with pytest.raises(NewsCatcherConfigError) as excinfo:
        read_api_key(tmp_path / "local_secrets.py")
    message = str(excinfo.value)
    assert "local_secrets.example.py" in message
    assert "NEWSCATCHER_API_KEY" in message
    assert_secret_hidden(message)


def test_empty_api_key_is_rejected(tmp_path):
    path = write_secrets(tmp_path, 'NEWSCATCHER_API_KEY = ""\n')
    with pytest.raises(NewsCatcherConfigError) as excinfo:
        read_api_key(path)
    assert "vazia" in str(excinfo.value)
    assert_secret_hidden(str(excinfo.value))


def test_missing_api_key_variable_is_rejected(tmp_path):
    path = write_secrets(tmp_path, "OUTRA_VARIAVEL = 1\n")
    with pytest.raises(NewsCatcherConfigError):
        read_api_key(path)


def test_non_string_api_key_is_rejected(tmp_path):
    path = write_secrets(tmp_path, "NEWSCATCHER_API_KEY = 12345\n")
    with pytest.raises(NewsCatcherConfigError) as excinfo:
        read_api_key(path)
    assert_secret_hidden(str(excinfo.value))


def test_from_local_secrets_builds_config(tmp_path):
    path = write_secrets(tmp_path, f'NEWSCATCHER_API_KEY = "{SECRET}"\n')
    config = NewsCatcherConfig.from_local_secrets(secrets_path=path, timeout=7)
    assert config.api_key == SECRET
    assert config.base_url == DEFAULT_BASE_URL
    assert config.timeout == 7


def test_config_rejects_empty_key_and_non_https_base_url():
    with pytest.raises(NewsCatcherConfigError):
        NewsCatcherConfig(api_key="")
    with pytest.raises(NewsCatcherConfigError):
        NewsCatcherConfig(api_key=SECRET, base_url="http://inseguro.example")
    with pytest.raises(NewsCatcherConfigError):
        NewsCatcherConfig(api_key=SECRET, timeout=0)


def test_config_repr_and_str_hide_the_key():
    config = NewsCatcherConfig(api_key=SECRET)
    assert_secret_hidden(repr(config))
    assert_secret_hidden(str(config))
    assert config.masked_api_key == "***"
    assert_secret_hidden(config.masked_api_key)


# --- cliente HTTP: headers, URL, timeout ---


def test_build_headers_sets_x_api_key():
    client = make_client()
    headers = client.build_headers()
    assert headers["x-api-key"] == SECRET
    assert headers["Accept"] == "application/json"
    assert headers["User-Agent"]


def test_extra_headers_cannot_override_auth_header():
    client = make_client()
    headers = client.build_headers({"x-api-key": "forjada", "X-Extra": "1"})
    assert headers["x-api-key"] == SECRET
    assert headers["X-Extra"] == "1"


def test_build_url_joins_base_and_path():
    client = make_client()
    assert client.build_url("/search") == f"{DEFAULT_BASE_URL}/search"
    assert client.build_url("search") == f"{DEFAULT_BASE_URL}/search"
    custom = make_client(base_url="https://api.example.test/")
    assert custom.build_url("/v3/search") == "https://api.example.test/v3/search"


def test_get_json_uses_config_timeout_and_auth_header():
    session = FakeSession(FakeResponse(200, {"articles": []}))
    client = make_client(session=session, timeout=9)
    result = client.get_json("/search", params={"q": "teste"})
    assert result == {"articles": []}
    (call,) = session.calls
    assert call["url"] == f"{DEFAULT_BASE_URL}/search"
    assert call["headers"]["x-api-key"] == SECRET
    assert call["params"] == {"q": "teste"}
    assert call["timeout"] == 9


def test_get_json_default_timeout():
    session = FakeSession()
    make_client(session=session).get_json("/search")
    assert session.calls[0]["timeout"] == DEFAULT_TIMEOUT


def test_get_json_timeout_override():
    session = FakeSession()
    make_client(session=session, timeout=9).get_json("/search", timeout=3)
    assert session.calls[0]["timeout"] == 3


def test_client_requires_config():
    with pytest.raises(NewsCatcherConfigError):
        NewsCatcherClient(None, session=FakeSession())


# --- cliente HTTP: tratamento de códigos e falhas ---


@pytest.mark.parametrize(
    "status, expected",
    [
        (401, NewsCatcherAuthError),
        (403, NewsCatcherAuthError),
        (429, NewsCatcherRateLimitError),
        (500, NewsCatcherServerError),
        (503, NewsCatcherServerError),
        (400, NewsCatcherError),
        (404, NewsCatcherError),
    ],
)
def test_http_error_mapping(status, expected, caplog):
    caplog.set_level(logging.WARNING)
    session = FakeSession(FakeResponse(status))
    client = make_client(session=session)
    with pytest.raises(expected) as excinfo:
        client.get_json("/search")
    assert excinfo.value.status_code == status
    assert str(status) in str(excinfo.value)
    assert len(session.calls) == 1  # sem retries automáticos
    assert_secret_hidden(str(excinfo.value), caplog)


def test_connection_error_is_translated_and_hides_key(caplog):
    caplog.set_level(logging.WARNING)
    session = FakeSession(exc=requests.ConnectionError("falha simulada"))
    client = make_client(session=session)
    with pytest.raises(NewsCatcherConnectionError) as excinfo:
        client.get_json("/search")
    assert excinfo.value.status_code is None
    assert len(session.calls) == 1
    assert_secret_hidden(str(excinfo.value), caplog)


def test_timeout_error_is_translated(caplog):
    caplog.set_level(logging.WARNING)
    session = FakeSession(exc=requests.Timeout("estourou o tempo"))
    client = make_client(session=session)
    with pytest.raises(NewsCatcherConnectionError) as excinfo:
        client.get_json("/search")
    assert_secret_hidden(str(excinfo.value), caplog)


def test_invalid_json_response_is_error_without_key():
    session = FakeSession(FakeResponse(200, json_error=True))
    client = make_client(session=session)
    with pytest.raises(NewsCatcherError) as excinfo:
        client.get_json("/search")
    assert excinfo.value.status_code == 200
    assert_secret_hidden(str(excinfo.value))


def test_non_object_json_response_is_error():
    session = FakeSession(FakeResponse(200, payload=[1, 2, 3]))
    client = make_client(session=session)
    with pytest.raises(NewsCatcherError):
        client.get_json("/search")


def test_successful_response_repr_hides_key():
    client = make_client()
    client.get_json("/search")
    assert_secret_hidden(repr(client.config))
    assert_secret_hidden(repr(client))


# --- cliente HTTP: POST da nova News API ---


def test_post_json_uses_x_api_key_and_json_body():
    session = FakeSession(FakeResponse(200, {"articles": []}))
    client = make_client(session=session, timeout=11)
    payload = {"query": "teste", "languages": ["en"], "effort": "low"}
    result = client.post_json("/news-api/search", payload)
    assert result == {"articles": []}
    (call,) = session.calls
    assert call["url"] == f"{DEFAULT_BASE_URL}/news-api/search"
    assert call["headers"]["x-api-key"] == SECRET
    assert call["headers"]["Content-Type"] == "application/json"
    assert call["json"] == payload
    assert call["timeout"] == 11


def test_post_json_maps_rate_limit_without_retry(caplog):
    caplog.set_level(logging.WARNING)
    session = FakeSession(FakeResponse(429))
    client = make_client(session=session)
    with pytest.raises(NewsCatcherRateLimitError) as excinfo:
        client.post_json("/news-api/search", {"query": "teste"})
    assert excinfo.value.status_code == 429
    assert len(session.calls) == 1
    assert_secret_hidden(str(excinfo.value), caplog)


def test_post_json_connection_error_hides_key(caplog):
    caplog.set_level(logging.WARNING)
    session = FakeSession(exc=requests.ConnectionError("falha simulada"))
    client = make_client(session=session)
    with pytest.raises(NewsCatcherConnectionError) as excinfo:
        client.post_json("/news-api/search", {"query": "teste"})
    assert len(session.calls) == 1
    assert_secret_hidden(str(excinfo.value), caplog)

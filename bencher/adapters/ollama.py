from dataclasses import asdict, dataclass
from email.message import Message
from http.client import HTTPException
import json
import re
from typing import IO
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, OpenerDirector, ProxyHandler, Request, build_opener

from bencher.protocol import JsonValue, ProtocolError, decode_json


DEFAULT_ENDPOINT = "http://127.0.0.1:11434"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_MODELS = 10_000
SOCKET_TIMEOUT_SECONDS = 2


class DiscoveryError(ValueError):
    pass


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req: Request, fp: IO[bytes], code: int, msg: str, headers: Message, newurl: str) -> None:
        return None


@dataclass(frozen=True)
class ModelInfo:
    model: str
    digest: str
    size_bytes: int


@dataclass(frozen=True)
class OllamaDiscovery:
    endpoint: str
    server_version: str
    models: tuple[ModelInfo, ...]


@dataclass(frozen=True)
class OllamaInspection:
    endpoint: str
    requested_model: str
    advertised_capabilities: tuple[str, ...] | None
    remote_routing_reported: bool


def model_name(value: object) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9._/:-]{1,256}", value) is None:
        raise DiscoveryError("invalid model name")
    return value


def local_endpoint(value: str) -> str:
    if len(value) > 512 or any(ord(character) <= 32 or ord(character) >= 127 for character in value):
        raise DiscoveryError("invalid local endpoint")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as error:
        raise DiscoveryError("invalid local endpoint") from error
    if (
        parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "::1")
        or parsed.username is not None or parsed.password is not None
        or parsed.path not in ("", "/") or parsed.query or parsed.fragment
        or port is None or port == 0
    ):
        raise DiscoveryError("invalid local endpoint")
    host = "[::1]" if parsed.hostname == "::1" else "127.0.0.1"
    return f"http://{host}:{port}"


def read_metadata(opener: OpenerDirector, endpoint: str, path: str, model: str | None = None) -> dict[str, JsonValue]:
    try:
        headers = {"Accept": "application/json"}
        data = None
        if model is not None:
            data = json.dumps({"model": model}).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(endpoint + path, data=data, headers=headers, method="POST" if model is not None else "GET")
        with opener.open(request, timeout=SOCKET_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise DiscoveryError("metadata request failed")
            data = response.read(MAX_RESPONSE_BYTES + 1)
        if len(data) > MAX_RESPONSE_BYTES:
            raise DiscoveryError("metadata exceeds byte limit")
        value = decode_json(data)
        if not isinstance(value, dict):
            raise DiscoveryError("invalid metadata object")
        return value
    except HTTPError as error:
        error.close()
        raise DiscoveryError("metadata request failed") from error
    except (OSError, HTTPException, ProtocolError) as error:
        raise DiscoveryError("metadata request failed") from error


def discover(endpoint: str = DEFAULT_ENDPOINT) -> OllamaDiscovery:
    base = local_endpoint(endpoint)
    opener = build_opener(ProxyHandler({}), RejectRedirects())
    version = read_metadata(opener, base, "/api/version").get("version")
    if not isinstance(version, str) or re.fullmatch(r"[A-Za-z0-9._+-]{1,128}", version) is None:
        raise DiscoveryError("invalid server version")
    entries = read_metadata(opener, base, "/api/tags").get("models")
    if not isinstance(entries, list) or len(entries) > MAX_MODELS:
        raise DiscoveryError("invalid model list")
    models = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise DiscoveryError("invalid model record")
        model, digest, size = entry.get("model"), entry.get("digest"), entry.get("size")
        name = model_name(model)
        if not isinstance(digest, str) or re.fullmatch(r"[a-fA-F0-9]{64}", digest) is None:
            raise DiscoveryError("invalid model digest")
        if type(size) is not int or size < 0:
            raise DiscoveryError("invalid model size")
        models.append(ModelInfo(name, digest.lower(), size))
    if len({model.model for model in models}) != len(models):
        raise DiscoveryError("duplicate model name")
    return OllamaDiscovery(base, version, tuple(sorted(models, key=lambda model: model.model)))


def inspect_model(model: str, endpoint: str = DEFAULT_ENDPOINT) -> OllamaInspection:
    name = model_name(model)
    base = local_endpoint(endpoint)
    opener = build_opener(ProxyHandler({}), RejectRedirects())
    metadata = read_metadata(opener, base, "/api/show", name)
    capabilities = None
    if "capabilities" in metadata:
        entries = metadata["capabilities"]
        if not isinstance(entries, list) or len(entries) > 128:
            raise DiscoveryError("invalid capabilities")
        validated = []
        for entry in entries:
            if not isinstance(entry, str) or re.fullmatch(r"[A-Za-z0-9._-]{1,64}", entry) is None:
                raise DiscoveryError("invalid capability")
            validated.append(entry)
        if len(set(validated)) != len(validated):
            raise DiscoveryError("duplicate capability")
        capabilities = tuple(sorted(validated))
    remote_routing_reported = False
    for field in ("remote_host", "remote_model"):
        if field in metadata:
            value = metadata[field]
            if not isinstance(value, str) or len(value) > 4096:
                raise DiscoveryError("invalid routing metadata")
            remote_routing_reported = remote_routing_reported or bool(value)
    return OllamaInspection(base, name, capabilities, remote_routing_reported)


def inspection_report(result: OllamaInspection) -> bytes:
    document = {
        "schema_version": 1,
        "operation": "inspection",
        "adapter": "ollama",
        "metadata": asdict(result),
        "capabilities_verified": False,
        "model_identity_verified": False,
        "transport_location": "loopback",
        "inference_location": "unknown",
        "billing_verified": False,
        "execution_authorized": False,
    }
    return (json.dumps(document, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def discovery_report(result: OllamaDiscovery) -> bytes:
    document = {
        "schema_version": 1,
        "operation": "discovery",
        "adapter": "ollama",
        "metadata": asdict(result),
        "transport_location": "loopback",
        "inference_location": "unknown",
        "billing_verified": False,
        "execution_authorized": False,
    }
    return (json.dumps(document, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode("utf-8")

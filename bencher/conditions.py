from dataclasses import dataclass
from typing import Literal, cast

from bencher.protocol import MAX_ITEMS, JsonValue, ProtocolError, decode_json, identifier, object_fields, require_unique, versioned


ExecutionLocation = Literal["local", "cloud", "hybrid", "unknown"]


@dataclass(frozen=True)
class Budgets:
    context_tokens: int | None
    reasoning_tokens: int | None
    output_tokens: int | None
    time_limit_ms: int | None


@dataclass(frozen=True)
class ConditionManifest:
    id: str
    system_id: str
    model_id: str
    model_revision: str | None
    harness_id: str
    harness_revision: str | None
    execution_location: ExecutionLocation
    tool_permissions: tuple[str, ...]
    budgets: Budgets


def optional_identifier(value: JsonValue) -> str | None:
    return None if value is None else identifier(value)


def budget(value: JsonValue, allow_zero: bool = False) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < (0 if allow_zero else 1):
        raise ProtocolError("invalid execution budget")
    return value


def parse_conditions(data: bytes) -> ConditionManifest:
    obj = versioned(decode_json(data), {
        "id", "system_id", "model_id", "model_revision", "harness_id", "harness_revision",
        "execution_location", "tool_permissions", "budgets",
    })
    location = obj["execution_location"]
    if not isinstance(location, str) or location not in ("local", "cloud", "hybrid", "unknown"):
        raise ProtocolError("invalid execution location")
    tools = obj["tool_permissions"]
    if not isinstance(tools, list) or len(tools) > MAX_ITEMS:
        raise ProtocolError("invalid tool permission list")
    permissions = [identifier(tool) for tool in tools]
    require_unique(permissions)
    limits = object_fields(obj["budgets"], {"context_tokens", "reasoning_tokens", "output_tokens", "time_limit_ms"})
    return ConditionManifest(
        identifier(obj["id"]), identifier(obj["system_id"]), identifier(obj["model_id"]),
        optional_identifier(obj["model_revision"]), identifier(obj["harness_id"]),
        optional_identifier(obj["harness_revision"]), cast(ExecutionLocation, location),
        tuple(sorted(permissions)), Budgets(
            budget(limits["context_tokens"]), budget(limits["reasoning_tokens"], allow_zero=True),
            budget(limits["output_tokens"]), budget(limits["time_limit_ms"]),
        ),
    )

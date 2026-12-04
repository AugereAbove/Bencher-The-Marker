from dataclasses import dataclass
from importlib.resources import files

from bencher.protocol import Dataset, ProtocolError, identifier, item_list, nonempty_text, object_fields, parse_dataset, versioned, decode_json


@dataclass(frozen=True)
class Capability:
    id: str
    name: str


@dataclass(frozen=True)
class Taxonomy:
    version: str
    capabilities: tuple[Capability, ...]


def load_taxonomy() -> Taxonomy:
    data = files("bencher").joinpath("taxonomy.json").read_bytes()
    obj = versioned(decode_json(data), {"version", "capabilities"})
    capabilities = []
    for item in item_list(obj["capabilities"]):
        record = object_fields(item, {"id", "name"})
        capabilities.append(Capability(identifier(record["id"]), nonempty_text(record["name"])))
    identifiers = {capability.id for capability in capabilities}
    if len(identifiers) != len(capabilities):
        raise ProtocolError("duplicate taxonomy capability")
    for capability in capabilities:
        parent, separator, _ = capability.id.rpartition(".")
        if separator and parent not in identifiers:
            raise ProtocolError("missing taxonomy parent")
    return Taxonomy(identifier(obj["version"]), tuple(capabilities))


def validate_taxonomy(dataset: Dataset, taxonomy: Taxonomy) -> None:
    if dataset.taxonomy_version != taxonomy.version:
        raise ProtocolError("unsupported taxonomy version")
    known = {capability.id for capability in taxonomy.capabilities}
    if any(task.capability not in known for task in dataset.tasks):
        raise ProtocolError("unknown dataset capability")


def parse_registered_dataset(data: bytes) -> Dataset:
    dataset = parse_dataset(data)
    validate_taxonomy(dataset, load_taxonomy())
    return dataset


def coverage(dataset: Dataset) -> dict[str, object]:
    taxonomy = load_taxonomy()
    validate_taxonomy(dataset, taxonomy)
    exact: dict[str, int] = {}
    subtree: dict[str, int] = {}
    for task in dataset.tasks:
        exact[task.capability] = exact.get(task.capability, 0) + 1
        components = task.capability.split(".")
        for length in range(1, len(components) + 1):
            prefix = ".".join(components[:length])
            subtree[prefix] = subtree.get(prefix, 0) + 1
    return {
        "schema_version": 1,
        "taxonomy_version": taxonomy.version,
        "dataset_id": dataset.id,
        "dataset_version": dataset.version,
        "measurement": "declared-task-annotations",
        "validity_verified": False,
        "capabilities": [
            {"id": capability.id, "name": capability.name, "direct_tasks": exact.get(capability.id, 0), "subtree_tasks": subtree.get(capability.id, 0)}
            for capability in taxonomy.capabilities
        ],
    }

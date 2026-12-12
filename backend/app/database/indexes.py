"""Idempotent collection and index setup.

`ensure_indexes` can run on every start-up: it skips an index whose key pattern already
exists (whatever its name), so it never creates duplicates or conflicts with indexes
made in earlier phases.
"""
import logging

from pymongo.database import Database
from pymongo.errors import CollectionInvalid, OperationFailure

from app.database.collections import ALL_COLLECTIONS, INDEXES, IndexSpec

logger = logging.getLogger("scamshield.database")


def _normalise_key(key) -> tuple[tuple[str, int], ...]:
    items = key.items() if hasattr(key, "items") else key
    out = []
    for name, direction in items:
        try:
            direction = int(direction)
        except (TypeError, ValueError):
            pass
        out.append((str(name), direction))
    return tuple(out)


def _existing_index(existing: dict, spec: IndexSpec) -> tuple[str, dict] | None:
    for name, info in existing.items():
        if _normalise_key(info.get("key", ())) == spec.keys:
            return name, info
    return None


def ensure_collections(db: Database) -> list[str]:
    """Create any missing collection. Returns the names that were created."""
    present = set(db.list_collection_names())
    created = []
    for name in ALL_COLLECTIONS:
        if name not in present:
            try:
                db.create_collection(name)
                created.append(name)
            except CollectionInvalid:  # created concurrently by another worker
                pass
    return created


def ensure_indexes(db: Database) -> dict:
    """Make sure every collection and index in `collections.INDEXES` exists.

    Returns {"created": [...], "existing": [...], "problems": [...]} with "collection.index" labels.
    Connection errors propagate; a single index problem (e.g. an existing index with the same key
    but different options) is logged and reported, not raised, so one bad index never blocks the app.
    """
    ensure_collections(db)
    report: dict[str, list[str]] = {"created": [], "existing": [], "problems": []}
    cache: dict[str, dict] = {}
    for spec in INDEXES:
        label = f"{spec.collection}.{spec.name}"
        collection = db[spec.collection]
        if spec.collection not in cache:
            cache[spec.collection] = collection.index_information()
        found = _existing_index(cache[spec.collection], spec)
        if found is not None:
            name, info = found
            if bool(info.get("unique", False)) != spec.unique:
                msg = f"{spec.collection}.{name} exists with unique={bool(info.get('unique', False))}, expected unique={spec.unique}"
                logger.warning("Index mismatch: %s", msg)
                report["problems"].append(msg)
            else:
                report["existing"].append(label)
            continue
        try:
            collection.create_index(list(spec.keys), name=spec.name, unique=spec.unique, **spec.options)
            report["created"].append(label)
        except OperationFailure as exc:
            # Typical cause: duplicate values already stored for a new unique index.
            logger.warning("Could not create index %s (code %s)", label, exc.code)
            report["problems"].append(f"{label}: could not be created (MongoDB error code {exc.code})")
    if report["created"]:
        logger.info("Created MongoDB indexes: %s", ", ".join(report["created"]))
    return report

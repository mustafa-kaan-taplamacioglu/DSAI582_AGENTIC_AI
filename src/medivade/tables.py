"""The catalog and the financing rules as prompt text, for the rows that reason over them
without the tool that would (spec v2 §2.7): NoTools, and P - solver's Planner.

The rules drop their citations and keep their values; the catalog keeps everything, prices
included, in kurus.
"""

import json

from pydantic import JsonValue

from medivade.world import World


def _values(node: JsonValue) -> JsonValue:
    """Each cited rule, {"value": v, "cite": ...}, becomes v."""
    if isinstance(node, dict):
        if set(node) == {"value", "cite"}:
            return _values(node["value"])
        return {key: _values(value) for key, value in node.items()}
    if isinstance(node, list):
        return [_values(item) for item in node]
    return node


def rules_table(world: World) -> str:
    return json.dumps(_values(world.rules.model_dump(mode="json")), ensure_ascii=False)


def catalog_table(world: World) -> str:
    return world.catalog.model_dump_json(exclude_none=True)

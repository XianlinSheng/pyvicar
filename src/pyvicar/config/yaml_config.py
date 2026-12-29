"""Expand all YAML selections into ordinary Python containers before dispatch."""

from pathlib import Path
import yaml
from .builders import ProfileError


class Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value):
            raise ValueError(f"Duplicate YAML key near line {node.start_mark.line + 1}")
        return result


def read_config(filename):
    return _read(Path(filename).resolve(), ())


def _read(path, stack):
    if path in stack:
        chain = " -> ".join(map(str, (*stack, path)))
        raise ProfileError(f"Circular reference: {chain}")
    try:
        raw = yaml.load(path.read_text(), Loader=Loader)
        if not isinstance(raw, dict):
            raise ValueError("Expected a mapping")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ProfileError(f"{path}: {exc}") from exc
    return _expand(raw, (*stack, path), set())


def _expand(node, stack, active):
    if not isinstance(node, (dict, list)):
        return node
    if id(node) in active:
        raise ProfileError(f"{stack[-1]}: recursive YAML alias")
    active = active | {id(node)}
    if isinstance(node, list):
        return [_expand(item, stack, active) for item in node]
    if node.keys() == {"type", "config"} and isinstance(node["type"], str):
        cfg = node["config"]
        if isinstance(cfg, str):
            cfg = _read((stack[-1].parent / cfg).resolve(), stack)
        elif isinstance(cfg, dict):
            cfg = _expand(cfg, stack, active)
        else:
            raise ProfileError(
                f"{stack[-1]}: {node['type']} expects a mapping or filename"
            )
        return {"type": node["type"], "config": cfg}
    return {key: _expand(value, stack, active) for key, value in node.items()}

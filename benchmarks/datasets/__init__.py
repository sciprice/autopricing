"""Catalog of candidate real-world datasets. No dataset is stored in this repository."""

from pathlib import Path

import yaml

CATALOG = Path(__file__).with_name("catalog.yml")

_PERMISSION = {"allowed": "Yes", "not_allowed": "No", "unclear": "Not stated"}


class _UniqueKeyLoader(yaml.SafeLoader):
    """Safe loader that rejects a repeated key instead of keeping only the last value."""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=True) for key, _ in node.value]
        repeated = {key for key in keys if keys.count(key) > 1}
        if repeated:
            raise yaml.constructor.ConstructorError(
                None, None, f"repeated keys: {sorted(repeated)}", node.start_mark
            )
        return super().construct_mapping(node, deep=deep)


def load_catalog(path: Path = CATALOG) -> dict:
    """Read the catalog. The format is benchmarks/schemas/dataset-catalog.schema.json."""
    # _UniqueKeyLoader extends SafeLoader, so no Python objects can be constructed.
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)


def render_table(catalog: dict) -> str:
    """Render the summary table in docs/datasets.md."""
    lines = ["| Dataset | Terms | Commercial | Sharing |", "| --- | --- | --- | --- |"]
    for item in catalog["datasets"]:
        terms = item["terms"]
        unstated = terms["commercial_use"] == "unclear"
        label = terms["license"] or ("Not stated" if unstated else "Restricted")
        cells = (
            f"[{item['name']}]({item['source_url']})",
            f"[{label}]({terms['url']})",
            _PERMISSION[terms["commercial_use"]],
            _PERMISSION[terms["redistribution"]],
        )
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)

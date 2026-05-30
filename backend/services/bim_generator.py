import json
import uuid
from typing import Any


_DATATYPE_MAP = {
    "Int64": "int64",
    "Integer": "int64",
    "String": "string",
    "Text": "string",
    "DateTime": "dateTime",
    "Decimal": "double",
    "Boolean": "boolean",
}

_CARDINALITY_MAP = {
    "ManyToOne": "manyToOne",
    "ManyToMany": "manyToMany",
    "OneToOne": "oneToOne",
    "OneToMany": "oneToMany",
}


def generate_bim(model: dict[str, Any], model_name: str = "SM_Builder_Model") -> str:
    tables = []
    for t in model.get("tables", []):
        cols = []
        for c in t.get("columns", []):
            col_def: dict[str, Any] = {
                "name": c["name"],
                "dataType": _DATATYPE_MAP.get(c.get("dataType", "String"), "string"),
                "lineageTag": str(uuid.uuid4()),
                "sourceColumn": c["name"],
            }
            if c.get("isKey"):
                col_def["isKey"] = True
            cols.append(col_def)

        table_def: dict[str, Any] = {
            "name": t["name"],
            "lineageTag": str(uuid.uuid4()),
            "columns": cols,
            "partitions": [
                {
                    "name": t["name"],
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": [
                            f'let',
                            f'    Source = Excel.Workbook(File.Contents(""), null, true),',
                            f'    Sheet = Source{{[Name="{t["name"]}"]}}[Data]',
                            f'in',
                            f'    Sheet',
                        ],
                    },
                }
            ],
        }
        tables.append(table_def)

    relationships = []
    for r in model.get("relationships", []):
        relationships.append(
            {
                "name": str(uuid.uuid4()),
                "fromTable": r["from_table"],
                "fromColumn": r["from_column"],
                "toTable": r["to_table"],
                "toColumn": r["to_column"],
                "cardinality": _CARDINALITY_MAP.get(r.get("cardinality", "ManyToOne"), "manyToOne"),
                "crossFilteringBehavior": "bothDirections" if r.get("cross_filter") == "Both" else "singleDirection",
            }
        )

    bim = {
        "name": model_name,
        "compatibilityLevel": 1550,
        "model": {
            "culture": "it-IT",
            "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": tables,
            "relationships": relationships,
            "annotations": [
                {"name": "PBI_QueryOrder", "value": json.dumps([t["name"] for t in model.get("tables", [])])},
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
            ],
        },
    }

    return json.dumps(bim, ensure_ascii=False, indent=2)

from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest

from spec_contract_pipeline_dev.datagen.definition import (
    Definition,
    DefinitionError,
    Field,
    Lognormal,
    Normal,
    Uniform,
    load_definition,
)

EXAMPLE = Path(__file__).parents[2] / "examples" / "orders.toml"

FIELD_TYPES = [
    "integer",
    "decimal",
    "text",
    "category",
    "date",
    "datetime",
    "boolean",
    "identifier",
]

REQUIRED_SETTINGS: dict[str, dict[str, Any]] = {
    "integer": {"distribution": Uniform(1, 6)},
    "decimal": {"distribution": Uniform(1, 6)},
    "text": {"kind": "name"},
    "category": {"values": {"a": 1}},
    "date": {"start": date(2026, 1, 1), "end": date(2026, 1, 2)},
    "datetime": {"start": datetime(2026, 1, 1), "end": datetime(2026, 1, 2)},
}


def test_valid_definition_keeps_field_order() -> None:
    fields = [Field(t, t, **REQUIRED_SETTINGS.get(t, {})) for t in FIELD_TYPES]
    definition = Definition(fields=fields)

    assert [field.name for field in definition.fields] == FIELD_TYPES


def test_definition_does_not_change_when_the_input_list_does() -> None:
    fields = [Field(name="order_id", type="identifier")]
    definition = Definition(fields=fields)

    fields.append(Field(name="order_id", type="identifier"))

    assert len(definition.fields) == 1


def test_definition_without_fields_is_rejected() -> None:
    with pytest.raises(DefinitionError, match="fields"):
        Definition(fields=[])


@pytest.mark.parametrize("name", ["", "   "])
def test_unnamed_field_is_rejected(name: str) -> None:
    with pytest.raises(DefinitionError, match="name"):
        Field(name=name, type="integer")


def test_duplicate_field_names_are_rejected() -> None:
    fields = [
        Field(name="amount", type="boolean"),
        Field(name="amount", type="identifier"),
    ]

    with pytest.raises(DefinitionError, match="amount.*more than once"):
        Definition(fields=fields)


def test_unknown_field_type_is_rejected() -> None:
    with pytest.raises(DefinitionError, match="amount.*money"):
        Field(name="amount", type="money")


def numeric(**settings: object) -> dict[str, Any]:
    return {"type": "decimal", "distribution": Uniform(0, 10), **settings}


def dated(**settings: object) -> dict[str, Any]:
    return {
        "type": "date",
        "start": date(2026, 1, 1),
        "end": date(2026, 2, 1),
        **settings,
    }


INVALID_FIELDS: list[tuple[dict[str, Any], str]] = [
    ({"type": "integer"}, "distribution"),
    (numeric(distribution=Uniform(5, 5)), "low"),
    (numeric(distribution=Normal(0, 0)), "std"),
    (numeric(distribution=Lognormal(0, 1)), "median"),
    (numeric(distribution=Lognormal(1, 0)), "sigma"),
    (numeric(distribution=Normal(float("nan"), 1)), "mean"),
    (numeric(min=5, max=5), "min"),
    (numeric(min="0"), "min"),
    (numeric(max=float("inf")), "max"),
    (numeric(decimals=-1), "decimals"),
    (numeric(type="integer", decimals=2), "decimals"),
    (numeric(distribution=Normal(0, 1), min=10), "limits"),
    (numeric(type="integer", min=0.2, max=0.8), "limits"),
    ({"type": "text"}, "kind.*pattern"),
    ({"type": "text", "kind": "name", "pattern": "#"}, "kind.*pattern"),
    ({"type": "text", "kind": "phone"}, "phone"),
    ({"type": "text", "pattern": ""}, "pattern"),
    ({"type": "text", "pattern": "a\\"}, "pattern"),
    ({"type": "identifier", "pattern": "ORD-"}, "placeholder"),
    ({"type": "category"}, "values"),
    ({"type": "category", "values": {}}, "values"),
    ({"type": "category", "values": {"a": 0}}, "values"),
    ({"type": "category", "values": {"": 1}}, "values"),
    (dated(start=None), "start"),
    (dated(end=date(2025, 1, 1)), "start"),
    (dated(type="datetime"), "start"),
    ({"type": "boolean", "true_rate": 1.5}, "true_rate"),
    ({"type": "boolean", "kind": "name"}, "kind"),
]


@pytest.mark.parametrize(("settings", "message"), INVALID_FIELDS)
def test_invalid_field_settings_are_rejected(
    settings: dict[str, Any], message: str
) -> None:
    with pytest.raises(DefinitionError, match=f"subject.*{message}"):
        Field(name="subject", **settings)


def test_defaults_are_filled_in() -> None:
    assert Field("amount", **numeric()).decimals == 2
    assert Field("paid", "boolean").true_rate == 0.5


def test_category_values_do_not_change_when_the_input_does() -> None:
    values = {"new": 1.0}
    field = Field("status", "category", values=values)

    values["shipped"] = 1.0

    assert field.values == {"new": 1.0}


TOML = """
[[fields]]
name = "order_id"
type = "identifier"
pattern = "ORD-#####"

[[fields]]
name = "amount"
type = "decimal"
distribution = { kind = "lognormal", median = 40.0, sigma = 0.8 }
min = 0

[[fields]]
name = "ordered_on"
type = "date"
start = 2026-01-01
end = 2026-12-28
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "definition.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_definition_reads_toml(tmp_path: Path) -> None:
    definition = load_definition(write(tmp_path, TOML))

    assert definition == Definition(
        [
            Field("order_id", "identifier", pattern="ORD-#####"),
            Field("amount", "decimal", distribution=Lognormal(40.0, 0.8), min=0),
            Field(
                "ordered_on",
                "date",
                start=date(2026, 1, 1),
                end=date(2026, 12, 28),
            ),
        ]
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("extra = 1\n" + TOML, "extra"),
        (TOML + "colour = 'red'\n", "ordered_on.*colour"),
        (TOML.replace("sigma = 0.8", "sigma = 0.8, mu = 1"), "amount.*mu"),
        (TOML.replace('"lognormal"', '"zipf"'), "amount.*zipf"),
        (TOML.replace(", sigma = 0.8", ""), "amount.*sigma"),
        (TOML.replace('name = "amount"\n', ""), "name"),
        (TOML.replace("min = 0", "min = 'zero'"), "amount.*min"),
        ("fields = 3", "fields"),
        ("not toml [", "TOML"),
    ],
)
def test_load_definition_rejects_bad_input(
    tmp_path: Path, text: str, message: str
) -> None:
    with pytest.raises(DefinitionError, match=message):
        load_definition(write(tmp_path, text))


def test_example_definition_loads() -> None:
    names = [field.name for field in load_definition(EXAMPLE).fields]

    assert names == ["order_id", "email", "amount", "status", "ordered_on"]


def test_distribution_kind_of_the_wrong_type_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, TOML.replace('"lognormal"', "[]"))

    with pytest.raises(DefinitionError, match="amount.*kind"):
        load_definition(path)

from datetime import date, datetime
from pathlib import Path

import pytest

from spec_contract_pipeline_dev.datagen import (
    BooleanField,
    CategoryField,
    DateField,
    DatetimeField,
    DecimalField,
    Definition,
    DefinitionError,
    Field,
    IdentifierField,
    IntegerField,
    Lognormal,
    Normal,
    TextField,
    Uniform,
    load_definition,
)
from spec_contract_pipeline_dev.datagen.distributions import Distribution

EXAMPLE = Path(__file__).parents[2] / "examples" / "orders.toml"

DIE = Uniform(1, 6)


def test_valid_definition_keeps_field_order() -> None:
    """Fields stay in the order given."""
    fields = [
        IntegerField("integer", DIE),
        DecimalField("decimal", DIE),
        TextField("text", kind="name"),
        CategoryField("category", {"a": 1}),
        DateField("date", date(2026, 1, 1), date(2026, 1, 2)),
        DatetimeField("datetime", datetime(2026, 1, 1), datetime(2026, 1, 2)),
        BooleanField("boolean"),
        IdentifierField("identifier"),
    ]

    definition = Definition(fields=fields)

    assert [field.name for field in definition.fields] == [
        field.type for field in fields
    ], "Field order must be preserved."


def test_field_is_only_a_base_class() -> None:
    """The base field cannot be created."""
    with pytest.raises(TypeError, match="abstract"):
        Field("anything")


def test_definition_does_not_change_when_the_input_list_does() -> None:
    """A definition copies its field list."""
    fields = [IdentifierField("order_id")]
    definition = Definition(fields=fields)

    fields.append(IdentifierField("order_id"))

    assert len(definition.fields) == 1, (
        "Later list changes must not reach the definition."
    )


def test_definition_without_fields_is_rejected() -> None:
    """A definition needs at least one field."""
    with pytest.raises(DefinitionError, match="fields"):
        Definition(fields=[])


@pytest.mark.parametrize("name", ["", "   "])
def test_unnamed_field_is_rejected(name: str) -> None:
    """A field needs a name."""
    with pytest.raises(DefinitionError, match="name"):
        IdentifierField(name)


def test_duplicate_field_names_are_rejected() -> None:
    """Field names must be unique."""
    fields = [BooleanField("amount"), IdentifierField("amount")]

    with pytest.raises(DefinitionError, match="amount.*more than once"):
        Definition(fields=fields)


def numeric(
    cls: type[Field] = DecimalField, **settings: object
) -> tuple[type[Field], dict[str, object]]:
    """Pair a numeric field class with its settings."""
    return cls, {"distribution": Uniform(0, 10), **settings}


def dated(
    cls: type[Field] = DateField, **settings: object
) -> tuple[type[Field], dict[str, object]]:
    """Pair a date field class with its settings."""
    return cls, {"start": date(2026, 1, 1), "end": date(2026, 2, 1), **settings}


INVALID_FIELDS = [
    (numeric(distribution=None), "distribution"),
    (numeric(distribution=Uniform(5, 5)), "low"),
    (numeric(distribution=Normal(0, 0)), "std"),
    (numeric(distribution=Lognormal(0, 1)), "median"),
    (numeric(distribution=Lognormal(1, 0)), "sigma"),
    (numeric(distribution=Normal(float("nan"), 1)), "mean"),
    (numeric(min=5, max=5), "min"),
    (numeric(min="0"), "min"),
    (numeric(max=float("inf")), "max"),
    (numeric(decimals=-1), "decimals"),
    (numeric(distribution=Normal(0, 1), min=10), "limits"),
    (numeric(IntegerField, min=0.2, max=0.8), "limits"),
    (numeric(IntegerField, distribution=Uniform(0.2, 0.8)), "whole number"),
    ((TextField, {}), "kind.*pattern"),
    ((TextField, {"kind": "name", "pattern": "#"}), "kind.*pattern"),
    ((TextField, {"kind": "phone"}), "phone"),
    ((TextField, {"pattern": ""}), "pattern"),
    ((TextField, {"pattern": "a\\"}), "pattern"),
    ((IdentifierField, {"pattern": "ORD-"}), "placeholder"),
    ((CategoryField, {"values": None}), "values"),
    ((CategoryField, {"values": {}}), "values"),
    ((CategoryField, {"values": {"a": 0}}), "values"),
    ((CategoryField, {"values": {"": 1}}), "values"),
    (dated(start=None), "start"),
    (dated(end=date(2025, 1, 1)), "start"),
    (dated(DatetimeField), "start"),
    ((BooleanField, {"true_rate": 1.5}), "true_rate"),
    # Finite settings that are still too extreme to generate from.
    (numeric(distribution=Lognormal(1, 1000)), "too large"),
    (numeric(distribution=Normal(1e308, 1e308)), "too large"),
    (numeric(distribution=Uniform(-1e308, 1e308)), "too large"),
    (numeric(IntegerField, min=10**400), "min"),
    (numeric(distribution=Uniform(0, 10**400)), "high"),
    ((CategoryField, {"values": {"a": 1e308, "b": 1e308}}), "total"),
    ((CategoryField, {"values": {"a": 10**308, "b": 10**308}}), "total"),
]


@pytest.mark.parametrize(("field", "message"), INVALID_FIELDS)
def test_invalid_field_settings_are_rejected(
    field: tuple[type[Field], dict[str, object]], message: str
) -> None:
    """Each bad setting is named in the error."""
    cls, settings = field
    with pytest.raises(DefinitionError, match=f"subject.*{message}"):
        cls("subject", **settings)


def test_defaults_are_filled_in() -> None:
    """Omitted settings take their defaults."""
    assert DecimalField("amount", DIE).decimals == 2, (
        "Omitted decimals must default to two."
    )
    assert BooleanField("paid").true_rate == 0.5, (
        "Omitted true_rate must default to even odds."
    )


def test_category_values_do_not_change_when_the_input_does() -> None:
    """A category field copies its values."""
    values = {"new": 1.0}
    field = CategoryField("status", values)

    values["shipped"] = 1.0

    assert field.values == {"new": 1.0}, "Later dict changes must not reach the field."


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
    """Write TOML text to a definition file."""
    path = tmp_path / "definition.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_definition_reads_toml(tmp_path: Path) -> None:
    """TOML loads into the same definition as code."""
    definition = load_definition(write(tmp_path, TOML))

    assert definition == Definition(
        [
            IdentifierField("order_id", pattern="ORD-#####"),
            DecimalField("amount", Lognormal(40.0, 0.8), min=0),
            DateField("ordered_on", date(2026, 1, 1), date(2026, 12, 28)),
        ]
    ), "TOML must build the same definition as code."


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
        (TOML.replace('"decimal"', '"money"'), "amount.*money"),
        (TOML.replace('type = "decimal"\n', ""), "amount.*type"),
        (TOML.replace('"decimal"', "[]"), "amount.*type"),
        (TOML.replace("end = 2026-12-28\n", ""), "ordered_on.*end"),
        (TOML.replace("min = 0", "min = 0\nkind = 'name'"), "amount.*kind"),
        ('[[fields]]\nname = "n"\ntype = "integer"\n', "n.*distribution"),
        ("fields = 3", "fields"),
        ("not toml [", "TOML"),
    ],
)
def test_load_definition_rejects_bad_input(
    tmp_path: Path, text: str, message: str
) -> None:
    """Bad TOML is rejected with the cause named."""
    with pytest.raises(DefinitionError, match=message):
        load_definition(write(tmp_path, text))


def test_example_definition_loads() -> None:
    """The shipped example stays valid."""
    names = [field.name for field in load_definition(EXAMPLE).fields]

    assert names == ["order_id", "email", "amount", "status", "ordered_on"], (
        "The example must define its documented columns."
    )


def test_distribution_kind_of_the_wrong_type_is_rejected(tmp_path: Path) -> None:
    """A non-string kind is a definition error."""
    path = write(tmp_path, TOML.replace('"lognormal"', "[]"))

    with pytest.raises(DefinitionError, match="amount.*kind"):
        load_definition(path)


@pytest.mark.parametrize(
    "distribution", [Normal(1e300, 1), Uniform(0, 1e300), Lognormal(1, 50)]
)
def test_very_large_but_usable_distributions_are_accepted(
    distribution: Distribution,
) -> None:
    """Large but finite distributions still generate."""
    assert len(DecimalField("x", distribution).column(100, seed=1)) == 100, (
        "Large distributions must still fill every row."
    )

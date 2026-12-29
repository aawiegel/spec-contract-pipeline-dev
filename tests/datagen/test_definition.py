import pytest

from spec_contract_pipeline_dev.datagen.definition import (
    Definition,
    DefinitionError,
    Field,
)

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


def test_valid_definition_keeps_field_order() -> None:
    definition = Definition(fields=[Field(name=t, type=t) for t in FIELD_TYPES])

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
        Field(name="amount", type="integer"),
        Field(name="amount", type="decimal"),
    ]

    with pytest.raises(DefinitionError, match="amount.*more than once"):
        Definition(fields=fields)


def test_unknown_field_type_is_rejected() -> None:
    with pytest.raises(DefinitionError, match="amount.*money"):
        Field(name="amount", type="money")

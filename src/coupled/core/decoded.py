"""Reading the plain data JSON and TOML decode to, whose tables and arrays are typed only as
object."""

import msgspec


def as_table(value: object) -> dict[str, object] | None:
    """value if it's a table, keyed by strings, or None."""
    try:
        return msgspec.convert(value, type=dict[str, object])
    except msgspec.ValidationError:
        return None


def as_list(value: object) -> list[object] | None:
    """value if it's an array, or None."""
    try:
        return msgspec.convert(value, type=list[object])
    except msgspec.ValidationError:
        return None

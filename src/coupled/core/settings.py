"""A repository's settings for its COUPLED markers, committed as .config/coupled.toml, or as
coupled.toml at its root, but not both:

    version = 2  # the file format's version: see schema/
    paths-whose-markers-are-ignored = ["README.md", "tests"]
    registry-file = ".config/coupled-registry.toml"
    markers-point-to-registry = true
    markers-show-relations = true

Every setting is required, so the file shows all that applies. A repository with markers or a
registry must have the file; one with neither has nothing to set. The paths it excludes are
skipped on every run, so the check and --update can't disagree about them, nor about which file is
the registry.
"""

from dataclasses import dataclass
from enum import IntEnum
from typing import assert_never, final

from coupled.core.decoded import as_list

# The settings file's paths from the repository's root: in .config, which keeps the root tidy,
# or at the root, where most tools keep theirs.
FILE = ".config/coupled.toml"
ROOT_FILE = "coupled.toml"

# Where a repository with no settings file is looked in for a registry, which then needs one.
REGISTRY_FILE = "coupled-registry.toml"

_IGNORED_PATHS = "paths-whose-markers-are-ignored"
_V1_IGNORED_PATHS = "exclude"
_OTHERS = ("registry-file", "markers-point-to-registry", "markers-show-relations")


@final
@dataclass(frozen=True)
class MarkerMessage:
    """What follows each marker's label, each part turned on on its own: the site's own
    relations, as seen from it, then a pointer saying what to search for and which file
    describes the group."""

    # For a reader who doesn't know the convention, which a reader who does can do without.
    pointer: bool
    # For any reader, so the constraint shows where the value is edited.
    relations: bool


class Version(IntEnum):
    """The versions of coupled.toml's format the lint reads."""

    V1 = 1
    V2 = 2


@final
@dataclass(frozen=True)
class Read:
    """A settings file as it was read: the version of its format, and its other settings."""

    version: Version
    table: dict[str, object]
    # Which file it is, for messages.
    where: str


@final
@dataclass(frozen=True)
class Invalid:
    """Why a settings file can't be used: a message, then any lines of detail."""

    message: str
    details: tuple[str, ...]


@final
@dataclass(frozen=True)
class Settings:
    # The path prefixes whose markers aren't checked, without a trailing slash.
    excludes: list[str]
    # The registry's path from the repository's root.
    registry_file: str
    # What follows each marker's label.
    message: MarkerMessage


def one_file(
    in_config: Read | Invalid | None, at_root: Read | Invalid | None
) -> Read | Invalid | None:
    """The repository's settings file, from what was read at FILE and at ROOT_FILE, None being
    no file there. Invalid when both are there, valid or not, so neither is edited in vain."""
    if in_config is not None and at_root is not None:
        return Invalid(f"There are settings in both {FILE} and {ROOT_FILE}: keep one of them.", ())
    return in_config if in_config is not None else at_root


def without_file() -> Settings:
    """What to look for markers by where there's no settings file."""
    return Settings([], REGISTRY_FILE, MarkerMessage(pointer=False, relations=False))


def settings(read: Read | Invalid | None) -> Settings | Invalid:
    """The settings a repository's file gives, read being None when it has no file."""
    match read:
        case None:
            return without_file()
        case Invalid():
            return read
        case Read():
            match read.version:
                case Version.V1:
                    return _settings(read.table, read.where, _V1_IGNORED_PATHS)
                case Version.V2:
                    return _settings(read.table, read.where, _IGNORED_PATHS)
                case _:
                    assert_never(read.version)
        case _:
            assert_never(read)


def _settings(table: dict[str, object], where: str, ignored_paths: str) -> Settings | Invalid:
    """The settings in a file's table, ignored_paths being its version's name for the paths."""
    known = (ignored_paths, *_OTHERS)
    if unknown := sorted(table.keys() - set(known)):
        return Invalid(f"Unknown settings in {where}: {', '.join(unknown)}.", ())
    if missing := [name for name in known if name not in table]:
        return Invalid(f"{where} doesn't set {', '.join(missing)}: every setting is required.", ())
    paths = as_list(table[ignored_paths])
    if paths is None:
        return Invalid(f"{ignored_paths} in {where} must be a list of paths.", ())
    excludes: list[str] = []
    for path in paths:
        if not isinstance(path, str) or not path:
            return Invalid(f"{ignored_paths} in {where} must be a list of paths.", ())
        excludes.append(path.rstrip("/"))
    registry_file = table["registry-file"]
    if not isinstance(registry_file, str) or not _inside(registry_file):
        return Invalid(
            f"registry-file in {where} must be the path of a file inside the repository.", ()
        )
    pointer = table["markers-point-to-registry"]
    if not isinstance(pointer, bool):
        return Invalid(f"markers-point-to-registry in {where} must be true or false.", ())
    relations = table["markers-show-relations"]
    if not isinstance(relations, bool):
        return Invalid(f"markers-show-relations in {where} must be true or false.", ())
    return Settings(excludes, registry_file, MarkerMessage(pointer=pointer, relations=relations))


def missing_file() -> Invalid:
    """What's wrong with a repository that has markers or a registry, but no settings file."""
    return Invalid(
        f"No {FILE}, which a repository with COUPLED markers or a registry needs.",
        (
            "Add it, with:",
            f"version = {max(Version).value}",
            f"{_IGNORED_PATHS} = []",
            f'registry-file = "{REGISTRY_FILE}"',
            "markers-show-relations = false",
            "markers-point-to-registry = false",
        ),
    )


def _inside(path: str) -> bool:
    """Whether path, from a directory, names a file that can only be inside it: relative, with
    no empty, `.` or `..` part."""
    return all(part not in ("", ".", "..") for part in path.split("/"))

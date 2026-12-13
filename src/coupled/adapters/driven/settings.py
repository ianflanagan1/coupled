"""Reading a repository's settings file from the local disk with repo-settings, which checks
its version."""

from pathlib import Path
from typing import assert_never, final

import repo_settings

from coupled.core.settings import Invalid, Read, Version


@final
class LocalSettings:
    def read(self, root: str, name: str) -> Read | Invalid | None:
        """The file at name under root, which is what the lock's path and excluded paths are
        relative to, whether or not root is a worktree's own root."""
        found = repo_settings.read_file(Path(root) / name, Version)
        match found:
            case repo_settings.Settings():
                return Read(found.version, found.table, found.where)
            case repo_settings.Missing():
                return None
            case repo_settings.Invalid():
                return Invalid(found.message, found.details)
            case _:
                assert_never(found)

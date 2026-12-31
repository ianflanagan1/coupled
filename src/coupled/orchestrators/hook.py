"""The Claude Code hooks: the gate, which stops the first edit in a session to a line a COUPLED
marker covers until Claude has been shown its group, and the context hook, which shows Claude
the groups in a file it reads. A group shown by either isn't shown again in the session. Files
the repository's settings exclude, files holding the ignore directive, and its registry, are
left alone."""

import os
from pathlib import Path
from typing import Protocol, final

from coupled.core import hook
from coupled.core.markers import ignores_file
from coupled.core.registry import entry_text
from coupled.core.review import excluded
from coupled.core.settings import (
    FILE,
    ROOT_FILE,
    Invalid,
    Read,
    Settings,
    one_file,
    settings,
    without_file,
)


class Repositories(Protocol):
    def root(self, directory: str) -> str | None:
        """The top of the git work tree holding directory, or None outside one."""
        ...

    def hits(self, root: str, text: str) -> list[str]:
        """Each line holding text in the work tree at root, as `path:line:text`, path relative
        to root."""
        ...


class Files(Protocol):
    def read(self, path: str) -> str | None:
        """The content of the file at path, or None if it can't be read."""
        ...


class SettingsFile(Protocol):
    def read(self, root: str, name: str) -> Read | Invalid | None:
        """The settings file at name from the repository's root, None if there's none, or
        Invalid if it isn't a settings file in a version the lint reads."""
        ...


class Shown(Protocol):
    def unseen(self, session: str, keys: list[str]) -> list[str]:
        """The keys the session hasn't been shown yet, which are marked shown."""
        ...


@final
class Hook:
    def __init__(
        self, repositories: Repositories, files: Files, settings: SettingsFile, shown: Shown
    ) -> None:
        self._repositories = repositories
        self._files = files
        self._settings = settings
        self._shown = shown

    def gate(self, session: str, path: str, changes: list[hook.Change]) -> str | None:
        """Why an edit to the file at path should stop, or None if it can go ahead."""
        content = self._files.read(path)
        if content is None:
            return None
        found = self._found(path)
        if found is None:
            return None
        root, chosen = found
        keys = self._shown.unseen(session, hook.touched_keys(path, content, changes))
        if not keys:
            return None
        return hook.gate_reason(self._groups(root, chosen, keys), chosen.registry_file)

    def context(self, session: str, path: str) -> str | None:
        """What to tell Claude about the groups in the file at path it has read, or None."""
        content = self._files.read(path)
        if content is None or "COUPLED:" not in content:
            return None
        found = self._found(path)
        if found is None:
            return None
        root, chosen = found
        keys = self._shown.unseen(session, hook.keys_in(content))
        if not keys:
            return None
        shown = path if root is None else os.path.relpath(path, root)
        return hook.context(shown, self._groups(root, chosen, keys), chosen.registry_file)

    def _found(self, path: str) -> tuple[str | None, Settings] | None:
        """The root of the repository holding path, or None outside one, and its settings; or
        None if its settings leave path alone."""
        root = self._repositories.root(str(Path(path).parent))
        if root is None:
            return None, without_file()
        chosen = settings(
            one_file(self._settings.read(root, FILE), self._settings.read(root, ROOT_FILE))
        )
        if isinstance(chosen, Invalid):
            chosen = without_file()
        relative = os.path.relpath(path, root)
        if relative == chosen.registry_file or excluded(relative, chosen.excludes):
            return None
        return root, chosen

    def _groups(self, root: str | None, chosen: Settings, keys: list[str]) -> list[hook.Group]:
        if root is None:
            return [hook.Group(key, None, None) for key in keys]
        text = self._files.read(root + "/" + chosen.registry_file)
        groups: list[hook.Group] = []
        ignored: dict[str, bool] = {}
        for key in keys:
            sites: list[str] = []
            for hit in self._repositories.hits(root, f"COUPLED:{key}:"):
                where = hit.split(":", 1)[0]
                if excluded(where, chosen.excludes) or where == chosen.registry_file:
                    continue
                if where not in ignored:
                    content = self._files.read(root + "/" + where)
                    ignored[where] = content is not None and ignores_file(content.splitlines())
                if not ignored[where]:
                    sites.append(hit)
            table = None if text is None else entry_text(text, key)
            groups.append(hook.Group(key, sites, table))
        return groups

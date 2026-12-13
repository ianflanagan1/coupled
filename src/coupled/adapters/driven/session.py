"""Which COUPLED groups a Claude Code session has been shown, as a marker file per key in
$TMPDIR/claude-coupled/<session>/."""

import re
import tempfile
from pathlib import Path
from typing import final


@final
class SessionMarks:
    def unseen(self, session: str, keys: list[str]) -> list[str]:
        """The keys the session hasn't been shown yet, which are marked shown."""
        state = (
            Path(tempfile.gettempdir())
            / "claude-coupled"
            / (re.sub(r"[^A-Za-z0-9_-]", "_", session) or "unknown")
        )
        state.mkdir(parents=True, exist_ok=True)
        unseen: list[str] = []
        for key in keys:
            try:
                (state / key).touch(exist_ok=False)
            except FileExistsError:
                pass
            else:
                unseen.append(key)
        return unseen

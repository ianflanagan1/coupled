"""The coupled command's entrypoint. The coupled-hook command has its own, coupled_hook, so
that each imports only what it wires, as the hook runs on every file Claude reads."""

import sys

from coupled.adapters.driven.files import LocalFiles
from coupled.adapters.driven.search import GrepSearch
from coupled.adapters.driven.settings import LocalSettings
from coupled.adapters.driving.cli import run
from coupled.orchestrators.lint import Lint


def main() -> None:
    sys.exit(run(Lint(GrepSearch(), LocalFiles(), LocalSettings()), sys.argv[1:]))


if __name__ == "__main__":
    main()

"""The coupled-hook command's entrypoint, the Claude Code hook. It runs on every file Claude
reads, so it imports only what it wires, and not the coupled command's."""

import sys

from coupled.adapters.driven.files import LocalFiles
from coupled.adapters.driven.search import GrepSearch
from coupled.adapters.driven.session import SessionMarks
from coupled.adapters.driven.settings import LocalSettings
from coupled.adapters.driving.hook import run
from coupled.orchestrators.hook import Hook


def main() -> None:
    wired = Hook(GrepSearch(), LocalFiles(), LocalSettings(), SessionMarks())
    sys.exit(run(wired, sys.stdin.read()))

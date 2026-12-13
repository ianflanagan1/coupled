# coupled

After changing a COUPLED group here, record it with `devbox run -- uv run coupled --update <key>`; `.config/coupled.toml` excludes the README, the tests and `examples/`.

The lint is a functional core (`core/`) with orchestrators (`orchestrators/lint.py`, and `orchestrators/hook.py` for the Claude Code hooks) and adapters; test the core with plain values, and the commands through `tests/test_cli.py` and `tests/test_hook.py`, which run them as programs, so they're marked `integration` and only `test:all` and `check` run them, not the commit gate. The marker and registry format is defined in coupled-convention (`~/projects/claude/coupled-convention`): its SKILL.md and README, and this repository's `core/markers.py`, `core/relations.py`, `core/registry.py`, README and `examples/demo`, change together. Write examples of markers in `src/` with placeholders (`COUPLED:<key>: <label>`), or quoted as search text (`"COUPLED:upload-limit:"`), since a concrete one is a marker the lint checks.

`coupled-hook` (`adapters/driving/hook.py`) is the gate and context hook, registered in `~/.claude/settings.json` to run from the main checkout's `.venv`, so a change to it in the main checkout takes effect for Claude at once. It runs on every Read, so each entrypoint, `__main__.py` for `coupled` and `coupled_hook.py` for `coupled-hook`, imports only what it wires. The settings adapter imports repo-settings at its top, as the preset's ruff requires, so each run of the hook loads it, about 25 ms, even for a file with no markers.

The lint doesn't read other repositories: a site in a group's `in-another-registry`, or a `//` file in its `has-no-marker`, is checked only for its form, and listed as not checked. coupled-tags-cross-repo (`~/projects/cli/coupled-tags-cross-repo`) is written against the old bracket-tag core and needs porting to the registry before it works with this version. A repository's settings file, `.config/coupled.toml` or `coupled.toml` at its root but not both, is read through repo-settings by the `LocalSettings` adapter and decided by `core/settings.py`; its format has a schema for each version in `schema/`, and a change an existing file doesn't meet makes a new version. `flake.nix` packages the command for other projects' devbox, which pin a release tag, so a change reaches them only once it's released and they move to the new tag. The flake builds only files git tracks, so a new file needs `git add` before `task markers` sees it.

`examples/demo` is a small project using every form of marker and relation, kept clean by `tests/test_cli.py`. After changing it, record its groups with `devbox run -- uv run coupled --update <key> examples/demo`. `devbox run -- task copy-demo` copies it into a new git repository in a temporary directory, where the hooks and `--fix` work on it as on any project.

## Checks

Every linter, analyzer and unit test runs from the git pre-commit hook,
`.githooks/pre-commit`, which `task setup` turns on. It runs `task
pre-commit`, the fast local gate, which adds what the fixers changed to the
commit. That task refuses to run while the working tree has unstaged changes
or untracked files, so commit with `git add -A && git commit -m "…"`, and
stage everything before running it by hand. No Claude
Code hook checks this project: static-checks leaves alone a project with a
`pre-commit` task.

Run each as `devbox run -- task <name>`:

| Task | Runs |
|---|---|
| `fix` | Every fixer, fixes applied: `uv sync`, ruff's safe fixes and `ruff format`. Fails only when a tool errors, never on a finding it can't fix |
| `fix:check` | The same without fixing: `uv lock --check`, `ruff check --diff`, `ruff format --check`; fails if any would change a file |
| `lint` | The project's own rules: the pinned Python, no comment that turns a check off, no tool settings of the project's own, and `coupled` from devbox's release |
| `markers` | Builds the flake and lints this repository's markers with the command it packages, so it checks this checkout's code rather than the release; `test:all` and `check` run it, not the commit gate, since it takes several seconds |
| `copy-demo` | Copies `examples/demo` into a new git repository in a temporary directory |
| `analyze` | ruff, basedpyright (`typeCheckingMode: "all"`, so every parameter is annotated and nothing is `Any`), vulture at 100% confidence and `uv audit` |
| `test:unit` | pytest, every test not marked `integration` |
| `test:all` (alias `test`) | pytest, every test, then `markers` |
| `pre-commit` | Refuses unless everything is staged, then `fix`, `lint`, `analyze`, `test:unit`, in that order, then `git add -A`; the hook and `task agent:land` run it |
| `check` | `fix:check`, `lint`, `analyze`, `test:all`, `markers`; for CI, and changes nothing |

## Tools and layout

The tools, tasks and their settings come from python-preset-ianf-strict-2
(`~/projects/python/presets/python-preset-ianf-strict-2`), pinned to a release
tag on GitHub: `devbox.json` includes its `plugin.json` at that tag,
`pyproject.toml` takes it as the `dev` dependency group, which pins every tool
in `uv.lock`, and each task in `Taskfile.yml` runs the preset's task of the
same name from the copy in `.venv`. Change a check, or the Python pin, in the
preset, not here; it reaches coupled once the preset is released and both tags
here are raised, followed by `uv lock` and `task setup`.

Read JSON and TOML with msgspec: the type checker can't follow what `json`
and `tomllib` return, and ruff reports them. `core/decoded.py` reads a decoded
table or array whose shape the input decides. The preset leaves `examples/`
out of every check, since `examples/demo` stands in for another project.

Parallel agent sessions each work in a slot of the agent worktree pool
(`task agent:start`; see `~/projects/agent-worktrees/README.md`), configured by
`.agent-worktrees.toml`. A slot is at `~/agent-worktrees/cli/coupled/slot-NN`, so a
path to anything outside the repository must not be relative. Each slot builds
its own `.venv` from `uv.lock`. `coupled-hook` runs from the main checkout's
`.venv`, so a change made in a slot reaches Claude's hooks only once it lands
and the main checkout's `.venv` is synced.

@~/projects/agent-worktrees/AGENT.md

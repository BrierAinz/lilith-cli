<picture><source media="(prefers-color-scheme: light)" srcset="./assets/hero-dia.svg"><img src="./assets/hero-noche.svg" width="100%" alt="Lilith CLI · A runic campfire"></picture>

[Español](./README.es.md)

**Review your coding agent’s edits and test results in one terminal.**

Ask Lilith CLI for a change, inspect the diff and save your decision. Watch what happens when the lighthouse clock hits 18:00.

<picture><source media="(prefers-color-scheme: light)" srcset="./assets/badges-dia.svg"><img src="./assets/badges-noche.svg" width="100%" alt="Python 3.11+ · Textual · MIT"></picture>

<picture><img src="./assets/session.svg" width="100%" alt="Beacon review in Lilith. The diff changes > to >= at dusk, one test passes and the review is accepted."></picture>

The light should come on at 18:00. Changing `>` to `>=` includes that first hour. [Try Lilith in your terminal](#start-in-a-terminal).

This condensed replay uses Lilith’s TaskRun API on a fictional project. A fixture applied the edit offline. The diff, unittest output and review decision are real excerpts. Playback timing is illustrative.

## Start in a terminal

Requires Python ≥ 3.11 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/BrierAinz/lilith-cli.git
cd lilith-cli
uv sync
uv run lilith --help
```

On Windows with Python 3.11, a path containing characters such as `ñ` can cause `No module named 'lilith_cli'` after a successful sync. Run `uv sync --no-editable`, then `uv run --no-editable lilith --help`. Keep `--no-editable` after `uv run` for subsequent commands, including `start`.

[Configure a provider](docs/REFERENCE.md#la-hoguera--personal-workspace), then open a project with `uv run lilith start --root PROJECT_DIR`. Ask for a small change with a test. Use `/capabilities` to inspect the available tools.

## La Hoguera

Choose a project, search saved sessions and resume a task. This is the full Spanish interface with three sample sessions for Beacon.

![La Hoguera with project controls, session search and three Beacon tasks in progress, paused and complete](assets/hoguera.png)

## What's inside

| Package | Role |
| --- | --- |
| [lilith-cli](lilith-cli/) | Terminal commands, chat and IDE |
| [lilith-core](lilith-core/) | Configuration, events and model providers |
| [lilith-skills](lilith-skills/) | Skills, agent cards and shared context |
| [lilith-orchestrator](lilith-orchestrator/) | Agent routing, workflows and MCP integration |
| [lilith-memory](lilith-memory/) | SQLite storage and semantic retrieval |
| [lilith-tools](lilith-tools/) | File edits, code search and delegation |

## Security model

- Review mode only runs tools marked read-only.
- Edit mode can change files before you accept the diff. Acceptance records your review.
- Credentials, external actions and irreversible changes require operator approval.
- After an interruption, check the saved state and any side effects before retrying.
- Optional adapters need explicit configuration. See the [security reference](docs/REFERENCE.md#security-model).

## Explore

- [Verified tasks, recovery and memory](docs/REFERENCE.md#verified-tasks-recovery-and-memory)
- [Versioned installation](docs/REFERENCE.md#local-versioned-installation)
- [Collaborator jobs](docs/REFERENCE.md#inspect-a-collaborator-job-without-a-model) and [optional adapters](docs/REFERENCE.md#optional-collaborator-adapters)
- [Full reference](docs/REFERENCE.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

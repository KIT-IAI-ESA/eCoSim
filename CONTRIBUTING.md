# Contributing

Questions, bug reports and pull requests are welcome. Everyone taking part follows the
[code of conduct](CODE_OF_CONDUCT.md).

## Questions and bugs

Open an issue. There are forms for a bug, a feature and a task.

For a bug, tell us what you ran, what you expected and what happened. The command and the config files help, or a
small example. Attach the `logs` folder of a run with `--debug` as a zip file. Many setup problems are already in
[Troubleshooting](https://ecosim.easimov.com/docs/guides/troubleshooting).

A security problem does not belong in a public issue. [SECURITY.md](SECURITY.md) says how to report it.

## Pull requests

- for anything bigger than a small fix, open an issue first, so we can agree on the way before you
  spend time on it
- keep a pull request small and about one thing
- add or change the tests for what you changed, and update the docs when the behaviour changes
- run the checks of [Testing](docs/content/development/testing.md#before-a-commit) before you push
- write the commit messages as [Conventional Commits](docs/content/development/developing.md), CI
  checks them

## Development setup

Start with these pages:

- [Project setup](docs/content/development/project-setup.md): install uv, set up the environments and the pre-commit hook
- [Architecture](docs/content/development/architecture.md): the subprojects and how they work together
- [Testing](docs/content/development/testing.md): run the tests and the checks before a commit
- [Development tips](docs/content/development/tips.md): what reviews look for

The other development pages are in `docs/content/development/` and in the sidebar of the
[documentation site](https://ecosim.easimov.com/docs/development/project-setup).

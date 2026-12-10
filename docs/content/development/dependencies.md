# Dependencies

## Add a dependency

- add it to the `pyproject.toml` of the subproject that imports it, not to the root
    - runtime dependencies go into `[project] dependencies`, test-only ones into the `dev` group under
      `[dependency-groups]`; a group is not part of the published package
    - a runtime dependency of a published package gets a range, see [Version ranges](#version-ranges)
    - in `ecosim-test-common`, fmpy is an extra, so the subprojects without FMUs don't install it; the ones with FMUs
      already depend on fmpy and keep the plain pin `ecosim-test-common==0.0.1`
    - the root `pyproject.toml` only holds the development tooling (`pre-commit`, `mypy`, `pytest`, `ruff`)
- **either** sync that subproject: `cd ecosim-server && uv sync`, which installs the `dev` group as well
- **or** sync all of them from the root: `python dev/sync_projects.py`
    - it recreates every `.venv` (`uv venv --clear`) first, so prefer the single sync while you work
- commit the subproject's `uv.lock` together with its `pyproject.toml`

## Version ranges

The published packages give every third-party package a range, for example `pydantic>=2.13.4,<3`.
A range says which versions are expected to work. The `uv.lock` files and the Docker images are the
combination that is tested. eCoSim's own packages pin each other exactly, see
[Another eCoSim package](#another-ecosim-package), and the tools in the `dev` groups keep their exact versions.

- start a range at the version you tested: `>=` the version in `uv.lock`
- a package with semantic versioning stops before its next major version; fmpy is still 0.x and stops before `0.4`
- dask and dask-mpi have no upper end, because an existing cluster decides which version runs
- `matlabengine` has no range: every version belongs to one MATLAB release, so the extra `R2024b` is `matlabengine==24.2.*`
- `uv lock` keeps the locked versions, so the tests keep running at the lower end of the ranges;
  `uv lock --upgrade` would move them to the newest versions

## The build tool

The packages are built with setuptools. `[build-system]` accepts every version from 77 on, so a user can
build with a newer one. Our own builds always take the same version, which the `pyproject.toml` of every subproject pins:

```toml
[tool.uv]
build-constraint-dependencies = ["setuptools==84.2.1"]
```

- to update it, change the version in every `pyproject.toml` and run `uv lock` in each subproject

## Another eCoSim package

The subprojects use each other from the working tree:

```toml
[project]
dependencies = ["ecosim-common==0.0.1"]

[tool.uv.sources]
ecosim-common = { path = "../ecosim-common", editable = true }
```

- the version is pinned exactly, so a version bump changes every `pyproject.toml` at once
    - `cd dev && python -m release.bump_version 0.1.0` sets the version and every pin, then refreshes each `uv.lock`;
      the pull request of a [release](releasing.md) runs it, so it is not meant to be run by hand
- for mypy, add the package to `mypy_path` in `[tool.mypy]`: `mypy_path = ["../ecosim-common"]`

## Libraries without type hints

mypy uses the settings in each subproject's `[tool.mypy]` (`check_untyped_defs` and
`disallow_untyped_defs`), not `--strict`. Only the scripts in `dev/` are checked with `--strict`.
A library without type hints fails with `import-untyped`, or with `import-not-found` if it is not
installed. Add an override to the subproject's `[tool.mypy]` instead of loosening the settings:

```toml
[[tool.mypy.overrides]]
module = ["fmpy", "fmpy.*"]
ignore_missing_imports = true
```

- a subproject whose `mypy_path` includes another one needs that one's overrides too
- add the override to the root `mypy.ini` as well, which the IDE uses

## Updates from Dependabot

Dependabot opens one grouped pull request a week for the GitHub Actions and one a month for the packages of
the docs site in `docs/`, as set in `.github/dependabot.yml`. It leaves out new major versions of TypeScript,
because Docusaurus has to support them first.
The Python packages are updated by hand for now: the same exact pins appear in several subprojects, and
Dependabot updates one directory at a time, so its updates can't be resolved.

## Update the pre-commit hooks

`uv run pre-commit autoupdate` rewrites the versions in `.pre-commit-config.yaml`. It is a deliberate
step for maintainers, `dev/init_dev.py` does not run it:

- run it in the repository root, then `uv run pre-commit run --all-files`, because a new hook version
  may rewrite or reject files
- commit the result as its own change

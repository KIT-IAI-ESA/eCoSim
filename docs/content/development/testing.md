# Testing

## Run the tests

- each subproject has its own virtual environment, so there is no test run in the project root
    - `cd ecosim-server && uv run pytest`
    - PyCharm can set `UV_PROJECT_ENVIRONMENT`, and `uv` then uses that environment instead of the
      subproject's `.venv`; unset it for runs by hand: `env -u UV_PROJECT_ENVIRONMENT uv run pytest`
- a single test, without the coverage report the `addopts` add:
    - `cd ecosim-server && uv run pytest tests/simulation/test_interface_value_history_thread.py -k history --no-cov`
- all subprojects except the integration tests and `ecosim-test-common`: `python dev/run_unit_tests.py`
    - it keeps going after a failure, prints a summary and exits non-zero if anything failed
    - subprojects without tests are reported as `no tests`, not as failures
    - limit the run: `python dev/run_unit_tests.py ecosim-server ecosim-common`
    - forward arguments to pytest after `--`: `python dev/run_unit_tests.py ecosim-server -- -k history --no-cov`
- a test fails after 120 s (`timeout` in the subproject's `pyproject.toml`), switch that off in a debugger or for a long local run: `--timeout=0`

| Subproject | Tests |
| --- | --- |
| `ecosim-cli`, `ecosim-common`, `ecosim-common-fmpy`, `ecosim-server`, `ecosim-client-fmu-v2`, `ecosim-client-fmu-v3`, `ecosim-client-matlab`, `ecosim-client-python`, `ecosim-hpc` | `tests/` |
| `integration-tests` | `integration_tests/` |
| `ecosim`, `ecosim-client-pyro5`, `ecosim-test-common` | none |

`ecosim-server/tests/tech/db/` starts its own throwaway PostgreSQL clusters on a free port if `initdb`
is installed, as it is on the Ubuntu runners of GitHub. Without `initdb`, those tests are skipped.

Mark a test that loads an FMU with `@skip_unless_fmpy_loads(fmu_file)` from `ecosim_test_common/fmpy_platform.py`,
so it is skipped where fmpy cannot load the FMU's binary. For the house FMUs, use
`@HouseSimulationData.skip_unless_fmpy_loads_the_fmus()`, which also skips the platforms that have no build of them.

The applications read `sys.argv` unless a test passes the arguments. Under pytest, `sys.argv` has pytest's own
arguments and the applications reject them. Pass the arguments to the console script,
`main(passed_arguments=["--config-file", ...])`, or to its options class, `CLIArguments(passed_arguments=[...])`.
Older tests set `sys.argv` with `esp_monkey_patch` from `ecosim-test-common`.

Without `--debug`, the `main` of a console script prints an error as one line on stderr and raises `SystemExit`
with `ShutdownManager.FAILED_RUN_EXIT_CODE`. A test checks those, or passes `--debug` to get the error itself.

## Integration tests

- `python dev/run_integration_tests.py`, the same as `cd integration-tests && uv run pytest -m integration`
    - every test is marked `integration`, except the performance tests, which are marked `performance`
    - a plain `uv run pytest` leaves the performance tests out
    - the output and the logs of a test are shown when it fails; for the logs while the tests run, add `--log-cli-level=DEBUG`
- some start PostgreSQL through `testcontainers`, so they need Docker
- the tests in `integration_tests/locally/` need external models or an HPC environment, so the
  `addopts` ignore them, as CI does
- `integration_tests/server_client/` runs a real server against real clients for every protocol and
  storage backend, the quickest way to see a whole run

### Write a server and client test

`SimpleTestServer` and `SimpleTestClient` in `integration_tests/test_data/server_client/` run a real server and real
clients inside one test:

```python
def test_run_stores_every_step(communication_protocol: CommunicationProtocol) -> None:
    host = "localhost"
    port = get_free_port()
    steps = 3
    client_id = ClientID(model_name="model", simulator_name="simulator")
    server = SimpleTestServer.for_client_ids(
        communication_protocol=communication_protocol,
        host=host,
        port=port,
        client_ids=(client_id,),
        steps=steps,
    )

    server.start_in_thread()
    server.wait_until_listening()
    SimpleTestClient.of_client_id(
        communication_protocol=communication_protocol,
        server_host=host,
        server_port=port,
        client_id=client_id,
    ).start()

    server.assert_finishing_in_time()
    assert len(server.measurement_repository(client_id=client_id).all()) == steps
```

- the `communication_protocol` fixture runs the test once with TCP and once with Dask
- `for_client_ids()` and `of_client_id()` are for clients without interfaces;
  `integration_tests/server_client/test_single_client_server.py` shows a client with an output
- `start_in_thread()` runs the server in the background and keeps what it raises
- start the clients after `wait_until_listening()`; a TCP client that starts before the server listens waits a second
  and tries again
- `assert_finishing_in_time()` fails if the server raised or is still running after the timeout
- to change what a client answers, for example to answer late or to raise, pass `on_simulation_start_return` or
  `on_simulation_step_return` to `of_client_id()`
- for a run that has to fail, keep the thread that `start_in_thread()` returns, wait with its `assert_ends_within()`
  and check its `error`, as `integration_tests/server_client/test_lost_client.py` does
- the server looks for lost clients when its wait for an answer times out, after 30 s for a step; a test that loses a
  client passes shorter `ResponseTimeouts` to the server

### Simulations

`ecosim_test_common/resources/simulations/` holds complete simulations with their expected results:

- `HouseSimulationData`: weather, house, heating and ventilation as FMI 2.0 FMUs, 200 steps. The
  resources are in `resources/fmu_v2/models/house/`, with one FMU build per platform (`linux/`,
  `windows/`). `integration-tests/integration_tests/server_client/house_simulation/` runs it and
  is the example to follow for a test of a whole simulation.

## Performance tests

The performance tests in `integration-tests/integration_tests/server_client/performance/` are not sophisticated
performance tests. They run the integration tests of `server_client/`, a long running house simulation and a run that
stores a year of hourly steps in PostgreSQL, and compare
the times of each run with the expected times of the same test, machine and protocol. So they only show bigger
deviations: a time counts as slower only if it is beyond its tolerance and also more than `MINIMUM_DIFFERENCE_IN_SECONDS`
above the expected time, so that times of a few milliseconds do not fail on small differences. The tolerances and the
minimum difference are in `tooling/performance_setup.py`. A summary of all times is printed at the end of the run.

- run them: `python dev/run_performance_tests.py` runs the tests marked `performance` (arguments are forwarded to pytest, e.g. `-k batch_steps`)
- the PostgreSQL run starts its database through `testcontainers`, so it needs Docker; it runs with TCP only, because
  the steps of Dask clients take longer than the writes
- create new expected data (locally): `python dev/create_performance_test_data.py` runs them several times (`--repetitions N`)
  and writes the mean of each time as new expected data
- create new expected data (GitHub): `.github/workflows/performance-tests.yml` runs them and `.github/workflows/create-performance-test-data.yml`
  (manual trigger) creates new expected data; both upload their results as artifacts, commit them to make them
  the expected data of later runs
- a new test fails with `No current result` until its expected times are committed for each machine; only the newest
  file of a machine and protocol is compared, so that file has to hold every test

The results are stored as JSON lines in `integration-tests/integration_tests/resources/performance/`, one file per
date, protocol and machine (`DATE_TIME_PROTOCOL_MACHINE.jsonl`). The files in the folder itself are the expected data,
every run writes its results and its summary to `actual/` (git-ignored). Historical data is available in `historical/`.

Environment variables:

- `ECOSIM_PERFORMANCE_MACHINE`: overwrite the machine name that's running the tests; `local_*` are local machines, `github_ci_*` runs on
  GitHub (the workflows use `github_ci_default`); default `local_<host name>`
  - the machine name is also used to match with the expected data
  - the specs of the machines are in [Performance Machines](performance/performance-machines.md)
- `ECOSIM_MACHINE_NAME_FOR_FALLBACK_LOCAL_REPOSITORY`: a local machine without expected data of its own is compared
  with the expected data of this machine; default `local_tuxedo_infinity_book_pro_15_gen9_amd`


## Before a commit

1. pre-commit on the changed files: `uv run pre-commit run --files $(git diff --name-only --diff-filter=d HEAD)`
    - `git diff` does not list new files, so `git add` them first or pass them as well
    - some hooks rewrite files (whitespace, trailing commas, ruff), so run it again until it reports nothing
    - after a change across many subprojects, `--all-files` is the thorough check; it runs mypy for every
      subproject and takes minutes
2. mypy for each changed subproject: `python dev/run_mypy.py ecosim-server`
    - each subproject has its own `[tool.mypy]`; the root `mypy.ini` is only for the IDE
    - the hook `mypy (dev)` checks the scripts in `dev/` with `--strict`; to check one by hand:
      `MYPYPATH=dev uv run mypy --strict --ignore-missing-imports dev/<script>.py`
3. the tests of each changed subproject; after a change to `ecosim-common`, all of them
    - after a change in `dev/`: `uv run pytest dev/tests` in the repository root
4. a quick end-to-end run: `cd integration-tests && uv run pytest integration_tests/server_client/test_three_client_server.py`

The workflow `.github/workflows/tests.yml` runs these checks on GitHub for every pull request and every push to `main`.
A pull request can only be merged when `tests-passed`, `docs-reference`, `docs-build` and `commit-messages` pass.

`.github/workflows/windows-tests.yml` runs the tests of `ecosim-common`, `ecosim-server`, both FMU clients, the Python
client and `ecosim-cli`, plus the end-to-end run and the building example of the quick start, on Windows. It is not required: a failed test turns the run red, but does not block a merge.

`.github/workflows/macos-tests.yml` runs the unit tests of all subprojects that have some and the integration tests
that need no Docker on macOS. It is not required either.

## Secret leaks

[Betterleaks](https://github.com/betterleaks/betterleaks) looks for leaked secrets such as passwords, tokens and API keys.

- the pre-commit hook `betterleaks` checks the staged changes on every commit
- `python dev/check_for_leaked_secrets.py` checks the whole git history; the job `leaked-secrets` in
  `.github/workflows/tests.yml` runs it on GitHub
- known leaks, e.g. the passwords of test databases, are listed in `.betterleaksignore` and no longer reported;
  `python dev/check_for_leaked_secrets.py --interactive-update-known-leaks` shows every new leak and asks whether to
  add it there

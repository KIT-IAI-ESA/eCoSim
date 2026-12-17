# Release History

The public releases start at 0.1.1.

## 0.1.2 (2026-12-17)

- **One package to install**: `uv tool install ecosim` installs the `ecosim` command. `ecosim-cli` only has the
  code of it.
- **New address**: the repository is now `eASiMOV/eCoSim`, the container images are on `ghcr.io/easimov`.
- **Start values of an FMU**: `ecosim parameters` lists what an FMU lets you set and writes it into the
  `preferences.ini`, see [Start values](https://ecosim.easimov.com/docs/reference/configuration-files#start-values).
- **One CSV file per simulator**: `ecosim results --csv-folder`, see
  [Read the results](https://ecosim.easimov.com/docs/guides/results).
- **PostgreSQL**: `ecosim run` takes `--database-schema` directly, and result tables have a `_json` column only
  when an output or input is an array.
- **HPC clusters**: a run no longer picks up clients of a stopped run, and it ends with an error when a model
  sends something that cannot be written as JSON. The local example keeps Dask on your own machine.
- **Python client**: whole numbers and true or false are stored as numbers.
- **Clearer messages**: the hints name the right install and command for uv, uvx and pip.

## 0.1.1 (2026-12-15)

The first public release, under the Apache-2.0 license, including packages for PyPI and container
images on `ghcr.io/kit-iai-esa`.

- **Couple models of different kinds** in one simulation: FMUs (FMI 2.0 and 3.0), MATLAB scripts,
  plain Python clients and Pyro5 clients.
- **The `ecosim` command** to set up, check and run a simulation and to read its results, see the
  [command-line reference](https://ecosim.easimov.com/docs/reference/command-line).
- **Extensive documentation**: see the [official docs](https://ecosim.easimov.com/docs), including a
  [quick start guide](https://ecosim.easimov.com/docs/getting-started/quick-start).
- **Results in files or PostgreSQL**: choose between file-based storage that needs no database and
  full-featured PostgreSQL, see [Read the results](https://ecosim.easimov.com/docs/guides/results) and
  [Store the results in PostgreSQL](https://ecosim.easimov.com/docs/guides/run-a-simulation#store-the-results-in-postgresql).
- **HPC clusters**: the `ecosim-hpc` command runs a simulation over Dask, see the
  [HPC guide](https://ecosim.easimov.com/docs/guides/hpc-cluster).
- **Platform-independent**: support for Windows and Linux, and basic support for macOS.
- **Coming from an internal version**: the option `--database-directory` is now called `--results-directory`.

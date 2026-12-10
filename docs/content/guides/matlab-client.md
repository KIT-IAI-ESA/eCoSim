---
title: MATLAB client
description: Couple a model written as MATLAB scripts.
---

# MATLAB client

`ecosim-client-matlab` runs a model written as MATLAB scripts. It needs a MATLAB installation and
Python 3.12.

## The model scripts

The model is split into three scripts in one folder:

| Script | Runs |
| --- | --- |
| `setup.m` | once, before the simulation starts |
| `step.m` | every step |
| `finishing.m` | once, after the simulation ends |

- Pre- and postprocessing belong into the script where they are needed. Additional data, such as CSV
  files, is read inside the scripts as well.
- The current simulated time is available as `client_time`, in seconds. Calculate timestamps from it.
- Inputs and outputs are variables in the MATLAB workspace with the names from the `.fmc` file. An input cannot
  be an array.
- Every output that other simulators use has to be initialized in the MATLAB workspace in `setup.m`.
- What the scripts print goes to the client's log, their error output as warnings.

## Configuration

The client's `preferences.ini` names the folder with the scripts, relative to the ini file. The client
does not start if one of the three scripts is missing.

```ini
[matlab]
scriptfolder = path/to/the/scripts
```

The other keys are the same as for every client, see the [configuration reference](../reference/configuration-files.md).

## Install

The client needs Python 3.12 and an installed MATLAB R2024b. The extra `R2024b` installs the MATLAB engine
for this MATLAB version:

```shell
cd ecosim-client-matlab
uv sync --extra R2024b
```

Without it, the simulation start fails with an `ImportError` that names the extra.

`ecosim run` starts the MATLAB client of its own environment if it is installed there. `examples` installs it
without the MATLAB engine. A run there fails with the same `ImportError`. An `ecosim` command installed with
`uv tool install` has no MATLAB client and looks for `ecosim-client-matlab` on the PATH. Put the environment
with the MATLAB engine on the PATH before the run, on Linux with `export PATH="$PWD/.venv/bin:$PATH"` in
`ecosim-client-matlab`, see [Run a simulation](run-a-simulation.md).

`ecosim check` and `ecosim run` find a MATLAB model by the `.m` files in the simulator folder, like
`ecosim-hpc`. Keep the scripts there and set `scriptfolder = .`.

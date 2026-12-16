---
title: MATLAB client
description: Run a model written as MATLAB scripts.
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

The inputs and outputs are variables in the MATLAB workspace, with the names from the `.fmc` file. An input cannot
be an array. Give every output that other simulators use a value in `setup.m`, because the client reads the outputs
right after it.

The client sets `client_time`, the seconds since the start of the simulation, and `step`, the number of the step
starting at 1. It does not pass the step size, so keep that in `setup.m`.

The client runs no other scripts, so read extra data, such as CSV files, in these three. Anything the scripts print
ends up in the client's log. What they write to the error output shows up there as a warning.

A small room with the input `heating_power` and the output `temperature` in its `.fmc` file needs only two lines.
`finishing.m` has to exist even when it has nothing to do:

```matlab
% setup.m
temperature = 20;

% step.m
temperature = temperature + 0.001 * heating_power;

% finishing.m
% nothing to clean up
```

## Configuration

The client's `preferences.ini` names the folder with the scripts, relative to the ini file. Keep the scripts in the
simulator folder and set `scriptfolder = .`, because `ecosim check`, `ecosim run` and `ecosim-hpc` find a MATLAB
model by its `.m` files. The client does not start if one of the three scripts is missing.

```ini
[matlab]
scriptfolder = .
```

The [configuration reference](../reference/configuration-files.md) has the other keys, which are the same for every
client.

## Install and run

The client needs the MATLAB engine for Python. The extra `R2024b` brings the engine for MATLAB R2024b, which is the
only version with an extra today. The engine is built during the install, so MATLAB R2024b has to be on the same
computer. Install the client as a command of its own:

```shell
uv tool install "ecosim-client-matlab[R2024b]" --python 3.12
```

Keep `--python 3.12`, because uv would otherwise take a newer Python that the engine does not support. With pip,
run `pip install "ecosim-client-matlab[R2024b]"` in the virtual environment of `ecosim`, which then needs Python
3.12.

`ecosim run` finds the client in its own environment or on the PATH. Without the extra, the start fails with an
`ImportError` that names it.

In a clone, the MATLAB client of `examples` has no engine, so a run there stops with the same `ImportError`. Use the
installed `ecosim` command instead.

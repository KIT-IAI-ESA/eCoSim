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

The extra `R2024b` brings the MATLAB engine for MATLAB R2024b. Install it in the clone:

```shell
cd ecosim-client-matlab
uv sync --extra R2024b
```

Only MATLAB R2024b has an extra today. Without the extra, the simulation start fails with an `ImportError` that
names it.

A run in `examples` stops with the same `ImportError`, because its MATLAB client has no engine. Use the `ecosim`
command from [Installation](../getting-started/installation.md#use-ecosim-in-any-folder) instead. It has no MATLAB
client of its own and takes `ecosim-client-matlab` from the PATH. So put the environment you just made at the front
of the PATH, then call `ecosim run` in the same terminal. In `ecosim-client-matlab` on Linux:

```shell
export PATH="$PWD/.venv/bin:$PATH"
```

In PowerShell:

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
```

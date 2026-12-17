---
title: Troubleshooting
description: The messages you see when something goes wrong, and what to do.
---

# Troubleshooting

The messages on this page are from the building example of the [quick start](../getting-started/quick-start.md)
on Linux. Yours have other paths and names.

## The command is not found

```text
bash: uv: command not found
```

[uv](https://docs.astral.sh/uv/) is not installed, or the terminal was open before you installed it. Install uv
and open a new terminal. On Ubuntu it says `Command 'uv' not found`, in PowerShell `The term 'uv' is not recognized`.

```text
bash: ecosim: command not found
```

The folder that `uv tool install` put the command in is not on your `PATH` yet. Run `uv tool update-shell` and open a
new terminal. After an install with pip, activate its virtual environment first. On Ubuntu it says
`Command 'ecosim' not found`, in PowerShell `The term 'ecosim' is not recognized`.

```text
error: Failed to spawn: ecosim
  cause: No such file or directory (os error 2)
```

In a clone, you started `uv run ecosim` outside `examples`. It only works in `examples` and in the folders below
it, so change to that folder first. In the main folder of the clone, `--project` does the same:

```shell
uv run --project examples ecosim check examples/building
```

To use `ecosim` in every folder, install it once as
[Installation](../getting-started/installation.md#use-ecosim-in-any-folder) shows. After that the commands need no
`uv run`.

## pip finds no version

```text
ERROR: Could not find a version that satisfies the requirement ecosim (from versions: none)
ERROR: No matching distribution found for ecosim
```

eCoSim needs Python 3.12 or newer, and pip only looks at versions that work with the Python it runs on. Ubuntu 22.04,
for example, comes with Python 3.10, and `python3 --version` shows yours. Install with `uv tool install ecosim`,
which downloads a newer Python, or make the virtual environment with Python 3.12 or newer, for example with
`uv venv --seed --python 3.12`.

## An FMU does not load

`ecosim check` reads every FMU and lists what is wrong under `Problems:`. `ecosim run` does the same check and does
not start when it finds a problem.

### No binary for this system

```text
building/modules/house/house.fmu has no binary for this platform (linux64), only for win64. Get an FMU built for linux64.
```

An FMU needs a binary for the system it runs on. This one only has a Windows binary, but the check ran on Linux, so
get the FMU with a binary for your system. The FMUs of the examples have one for Linux and Windows only.

With `--no-check` the run starts, and the client of the FMU stops with `Cannot find shared library` and the path
of the binary.

### Linux is too old

```text
house#house stopped with exit code 1. From building/results/2026-12-16_14-42-06/logs/house#house.log:
    ecosim-client-fmu-v2: error: Failed to load shared library .../binaries/linux64/B_1.so. /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.33' not found (required by .../binaries/linux64/B_1.so)
```

The FMUs of the examples were built on a newer Linux and need glibc 2.34 or newer, which Ubuntu 22.04, Debian 12 and
RHEL 9 have. `ecosim check` does not notice this, so the run stops at the start. Use a newer system, or run the
example with [Docker](docker.md), whose images are new enough. An FMU of your own works when it was built on a Linux
that is not newer than yours.

### An umlaut in the folder on Windows

```text
occupancy#occupancy stopped with exit code 1. From building\results\2026-12-17_17-03-32\logs\occupancy#occupancy.log:
    [ERROR] Not possible to open file "C:/Übung/building/results/2026-12-17_17-03-32/tmp/tmpnusue2on/resources/B_1_numOcc.txt": No such file or directory
```

Some FMUs, like two of the building example, read a data file when they start. On Windows they do not find it when the
path has a letter like ä, ö, ü or ß, also in your user name. Put the simulation into a folder without such letters, like
`C:\ecosim`, and run it there.

### Not exported for co-simulation

```text
building/modules/house/preferences.ini: building/modules/house/house.fmu has no co-simulation part. eCoSim runs co-simulation FMUs only.
```

The FMU was exported for model exchange only. Export it again for co-simulation.

### The other FMI version

```text
ecosim-client-fmu-v3: error: The FMU /home/user/ecosim/examples/building/modules/house/house.fmu is FMI 2.0, but this client runs FMI 3 FMUs only. (run with --debug for the full traceback)
```

You only see this when you start a client yourself, because `ecosim run` picks the client from the FMI version of
the FMU. `ecosim-client-fmu-v2` runs FMI 2.0 FMUs and `ecosim-client-fmu-v3` runs FMI 3.0 FMUs, so start the other
one. `ecosim check` shows the FMI version of each FMU.

### An input or output that the FMU does not have

```text
building/modules/house/house.fmc: The FMU building/modules/house/house.fmu has no output T_indor. Did you mean T_indoor?
```

The `.fmc` file lists an input or an output that the FMU does not have. Here the name has a typo. Write the name
in the `.fmc` file as it is in the FMU. To avoid this, let `ecosim new` write the `.fmc` file from the FMU, as
[Your own models](../getting-started/your-own-models.md) shows.

## A client does not connect or the run stops

When the server or a client fails, `ecosim run` names it, shows the errors in its log and stops the others:

```text
server: Client house#house closed the connection
house#house stopped with exit code 1. From building/results/2026-12-10_23-09-58/logs/house#house.log:
    [ERROR] Error: The following error was detected at time: 3643.575341108364
    [ERROR]   In B_1.vol.dynBal.medium: Temperature T exceeded its maximum allowed value of 150 degC (423.15 Kelvin)
    house#house: the model failed in step 4: FMICallException: fmi2DoStep failed with status 3 (error).
    Receive loop on localhost:57637 failed, closing the channel: fmi2DoStep failed with status 3 (error).
    house#house failed in step 4. The error above says why.
Stopping the server and the other clients.
Failed after 3.5 s. The results so far: files in building/results/2026-12-10_23-09-58
```

The line with `stopped with exit code` names what failed, the `server` or a client like `house#house`. The indented
lines below it are the first and the last errors in its log, or its last lines if the log has no error. A line that
starts with `[ERROR]` or `[FATAL]` comes from the FMU itself, and a line that starts with `server:` is a warning or
an error of the server.

Here the house had the start value `U_wall = 1e30` and its FMU failed in step 4. The check found no problem,
because it does not run the models. The lines of the FMU name the cause: a temperature in the model went above
150 degC. The file `house#house.log` has every message of the model.

If the line that names the client says `was killed by signal 9 (SIGKILL)` instead of `stopped with exit code 1`,
the client did not fail by itself. Something outside eCoSim ended it, for example `kill -9`. Often the computer or
the SLURM job ran out of memory.

When you start the server and the clients yourself, a client that does not reach the server stops after 30 seconds:

```text
ecosim-client-fmu-v2: error: No server answered at localhost:1234 via tcp_socket within 30 s. Start the server first, or check ip and port in the [server] section of the client config. (run with --debug for the full traceback)
```

The server waits until every client in `simulation.json` has connected. Every 5 seconds it names the missing ones:

```text
2026-12-10 23:06:00,321 - INFO - Progress: Still waiting for 2 of 3 clients to connect: occupancy#occupancy, weather#weather
```

Start the clients it names. The server rejects a client whose `simulator_name` or `model_name` is not in
`simulation.json`. That client says so and stops.

## Where the logs are and what to send

`ecosim run` writes the output of the server and of each client to the `logs` folder of the run. It prints the
folder at the start:

```text
Started the server and 3 clients. Logs: building/results/2026-12-10_23-09-58/logs
```

| File in `logs` | Content |
| --- | --- |
| `server.log` | the output of the server. It ends with a summary, `SIMULATION FINISHED` or `SIMULATION FAILED` |
| `<model>#<simulator>.log` | the output of one client and the messages of its model, like `house#house.log` |

Each log starts with the command that started the program. A client log may say
`Cannot connect to the server ... yet`, which is fine as long as `Connected to the server` comes after it.

When you start the server and the clients yourself, they print to the terminal and write no `logs` folder.

`--debug` adds the debug messages and the full traceback of an error to the logs:

```shell
ecosim run building --steps 100 --debug
```

When you are stuck, [open an issue](https://github.com/eASiMOV/eCoSim/issues) and attach the `logs` folder of
the run as a zip file. The logs hold the paths of your folders, so look through them first.

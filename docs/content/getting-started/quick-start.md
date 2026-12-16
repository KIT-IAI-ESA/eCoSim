---
title: Quick start
description: Check the building example, run it and look at its results with the ecosim command.
---

# Quick start

The building example has three FMI 2.0 models: a house, its weather and the people in it. The weather and
occupancy models send their values to the house. The run below covers 100 steps of 15 minutes and writes its
results to files, so you need no database.

```mermaid
flowchart LR
  weather -- "11 values" --> house
  occupancy -- "7 values" --> house
```

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). If you do not have Python 3.12 or newer, uv
downloads it for you. The example runs on Windows and on newer Linux, such as Ubuntu 22.04, Debian 12 or RHEL 9. It does not
run on macOS yet, because its FMUs have no binary for it. Everything runs in one terminal, and the commands are the same in PowerShell.

## 1. Install eCoSim and get the example

```shell
uv tool install ecosim-cli
ecosim example building
```

The first line installs the `ecosim` command, the second downloads and writes the example into the folder `building`.
All commands on this page run in the folder that contains `building`. [Installation](installation.md) shows the extras,
the install with pip and how to run eCoSim from a clone.

## 2. Check the example

```shell
ecosim check building
```

```text
Checked building: 3 simulators, no problems.
  house      FMI 2.0  building/modules/house      18 inputs   6 outputs
  occupancy  FMI 2.0  building/modules/occupancy   0 inputs   7 outputs
  weather    FMI 2.0  building/modules/weather     0 inputs  11 outputs
```

`ecosim check` reads the config files and the FMUs but does not run anything yet.
[Run a simulation](../guides/run-a-simulation.md) shows what is in the folder `building`.

## 3. Run it

```shell
ecosim run building --steps 100
```

```text
Checked building: 3 simulators, no problems.
Run 2026-11-14_17-35-27: 100 steps of 15 min, from 2023-01-01 00:00 to 2023-01-02 01:00 UTC.
Started the server and 3 clients. Logs: building/results/2026-11-14_17-35-27/logs
Finished after 2.5 s. Results: files in building/results/2026-11-14_17-35-27
Read them with: ecosim results building
```

`ecosim run` checks the simulation again, then starts the server and one client per model. Each run gets a new
folder in `building/results`, named after its start time, with a `logs` folder inside.

`logs/server.log` ends with a summary of the run. The few warnings from the house model at time 0 in
`logs/house#house.log` are normal.

Ctrl-C stops a run.

## 4. Look at the results

```shell
ecosim results building
```

```text
Results:     building/results/2026-11-14_17-35-27
Run:         finished, 100 steps of 15 min
Simulated:   2023-01-01 00:00 to 2023-01-02 01:00 UTC
Simulators:  house, occupancy, weather
Columns:     24 outputs, 18 inputs are left out (add --inputs)

Column                                  Unit      Minimum       Mean    Maximum
house.T_indoor                          K          291.14    293.752    295.001
house.Pe_gen                            W               0          0          0
house.Pe_load                           W        -485.435   -426.473   -182.925
...
```

`ecosim results` shows the newest run with the minimum, mean and maximum of each output.
`ecosim results building --csv results.csv` writes the values to `results.csv`, one row per step and one
column per output. [Read the results](../guides/results.md) shows how to open the file in Excel, MATLAB or pandas
and how to read the results in Python.

## Change a parameter of the house

The settings of the house are in `building/modules/house/preferences.ini`. The file ends with the key
`start_values`:

```ini
start_values =
    # Remove the # to give the walls a U-value of 0.3 W/(m2.K) instead of the 1.2 in the FMU
    # U_wall = 0.3
```

Remove the `#` before `U_wall = 0.3` and leave the line indented. Then run the simulation again and look only at
the room temperature:

```shell
ecosim run building --steps 100
ecosim results building --interface house.T_indoor
```

```text
...
Column          Unit      Minimum       Mean    Maximum
house.T_indoor  K         291.917    293.889    295.161
```

With the better walls the room stays a little warmer than the 293.752 K mean of the first run. The house log of the
new run shows the value under `Start values`. Put the `#` back to use the value from the FMU again.

`start_values` takes any parameter of the FMU, one per indented line, as
[Start values](../reference/configuration-files.md#start-values) explains.

## Make a simulation from FMUs

`ecosim new` writes a simulation folder from FMU files. Here it gets the three FMUs of the example, with the same
steps and start date:

```shell
ecosim new my_building building/modules/house/house.fmu building/modules/occupancy/occupancy.fmu building/modules/weather/weather.fmu --steps 100 --start-date 2023-01-01
```

It connects each input to the output with the same name and lists the 18 connections. The new simulation
remembers the 100 steps, so this time `ecosim run` needs no `--steps`:

```shell
ecosim run my_building
ecosim results my_building --interface house.T_indoor
```

You get the same room temperature as in your first run, before you changed the walls.
[Your own models](your-own-models.md) shows what else `ecosim new` can do, like `--connect` for an input and an
output with different names.

## When something goes wrong

You get a single line, often with a guess at the name you meant:

```text
ecosim results: error: The results have no column house.T_indor. Did you mean house.T_indoor? (run with --debug for the full traceback)
```

[Troubleshooting](../guides/troubleshooting.md) explains the other messages and what to send when you are stuck.

## Next steps

For your own FMUs, go on with [Your own models](your-own-models.md). For a model in Python, see the
[Python client](../guides/python-client.md). [Run a simulation](../guides/run-a-simulation.md) explains the options
of a run, and how to stop a run and continue it later.

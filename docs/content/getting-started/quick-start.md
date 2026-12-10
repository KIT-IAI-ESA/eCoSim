---
title: Quick start
description: Check the building example, run it and look at its results with the ecosim command.
---

# Quick start

The building example couples three FMI 2.0 models. The weather and the occupancy feed the house,
which is simulated for 100 steps of 15 minutes each. The results are written as files, so no
database is needed.

```mermaid
flowchart LR
  weather -- "11 interfaces" --> house
  occupancy -- "7 interfaces" --> house
```

You need git and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python if you have none
from 3.12 to 3.14. The example runs on Linux and Windows. Its FMUs have no binary for macOS yet. Everything runs in
one terminal.

## 1. Get the source

```shell
git clone https://github.com/KIT-IAI-ESA/ecosim.git
cd ecosim/examples
```

All commands on this page run in `examples`. The first `uv run` creates the environment. That takes a
moment.

## 2. Check the example

```shell
uv run ecosim check building
```

```text
Checked building: 3 simulators, no problems.
  house      FMI 2.0  building/modules/house      18 inputs   6 outputs
  occupancy  FMI 2.0  building/modules/occupancy   0 inputs   7 outputs
  weather    FMI 2.0  building/modules/weather     0 inputs  11 outputs
```

`ecosim check` reads the config files and the FMUs of the simulation. It starts nothing.
[Run a simulation](../guides/run-a-simulation.md) shows the files of the simulation folder `building`.

## 3. Run it

```shell
uv run ecosim run building --steps 100
```

```text
Checked building: 3 simulators, no problems.
Run 2026-11-14_17-35-27: 100 steps of 15 min, from 2023-01-01 00:00 to 2023-01-02 01:00 UTC.
Started the server and 3 clients. Logs: building/results/2026-11-14_17-35-27/logs
Finished after 2.5 s. Results: files in building/results/2026-11-14_17-35-27
Read them with: uv run ecosim results building
```

`ecosim run` checks the simulation again. Then it starts the server and one client per model. Each run gets a new
folder in `building/results`, named after its start time.

The server and the clients write their output to the `logs` folder of the run. `logs/house#house.log` has some warnings
of the house model at time 0. They are expected. `logs/server.log` ends with a summary of the run.

`--debug` adds the debug messages to the logs. Ctrl-C stops the run. To continue it later, see
[Run a simulation](../guides/run-a-simulation.md#stop-and-continue-a-run).

## 4. Look at the results

```shell
uv run ecosim results building
```

```text
Results:     building/results/2026-11-14_17-35-27
Run:         finished, 100 steps of 15 min
Simulated:   2023-01-01 00:00 to 2023-01-02 01:00 UTC
Simulators:  house, occupancy, weather
Columns:     24 outputs, 18 inputs are left out (add --inputs)

Column                                  Unit         Minimum          Mean       Maximum
house.T_indoor                          K             291.14       293.752       295.001
house.Pe_gen                            W                  0             0             0
house.Pe_load                           W           -485.435      -426.473      -182.925
...
```

It shows the newest run of the simulation with the minimum, mean and maximum of each output.
`uv run ecosim results building --csv results.csv` writes the values to `results.csv`, one row per step and one
column per output. [Read the results](../guides/results.md) shows how to open the file in Excel, MATLAB or pandas
and how to read the results in Python.

The run folder has the result files of the three models and the logs, see
[The run folder](../guides/run-a-simulation.md#the-run-folder).

## Change a parameter of the house

The client config of the house, `building/modules/house/preferences.ini`, ends with the key `start_values`:

```ini
start_values =
    # Remove the # to give the walls a U-value of 0.3 W/(m2.K) instead of the 1.2 in the FMU
    # U_wall = 0.3
```

Remove the `#` before `U_wall = 0.3` and leave the line indented. Then run the simulation again and look only at
the room temperature:

```shell
uv run ecosim run building --steps 100
uv run ecosim results building --interface house.T_indoor
```

```text
Results:     building/results/2026-11-14_17-35-51
Run:         finished, 100 steps of 15 min
Simulated:   2023-01-01 00:00 to 2023-01-02 01:00 UTC
Simulators:  house
Columns:     1 output

Column          Unit         Minimum          Mean       Maximum
house.T_indoor  K            291.917       293.889       295.161

Add --csv results.csv to write the table to a file.
```

With the better walls the room stays a little warmer. `logs/house#house.log` of the run lists the value under
`Start values`. The key takes any parameter of the FMU, one per indented line, see
[Start values](../reference/configuration-files.md#start-values). Put the `#` back to use the value of the FMU again.

## Make a simulation from FMUs

`ecosim new` writes a simulation folder from FMU files. Here it gets the three FMUs of the example:

```shell
uv run ecosim new my_building building/modules/house/house.fmu building/modules/occupancy/occupancy.fmu building/modules/weather/weather.fmu --steps 100 --start-date 2023-01-01
```

It connects each input to the output with the same name and lists the 18 connections. A dot and an underscore
count as the same. The 100 steps are stored in the new simulation. The run needs no `--steps`:

```shell
uv run ecosim run my_building
uv run ecosim results my_building --interface house.T_indoor
```

The room temperature is the same as in the first run. The weather model stores 24 outputs instead of 11.
`ecosim new` keeps every output. [Your own models](your-own-models.md) shows the output of the command and
explains the options, like `--connect` for an input and an output with different names.

## When something goes wrong

An error is one line, often with the closest name:

```text
ecosim results: error: The results have no column house.T_indor. Did you mean house.T_indoor? (run with --debug for the full traceback)
```

Run the same command with `--debug` to see the full traceback. `ecosim check` lists every problem of a simulation
with its file, see [Check the simulation](../guides/run-a-simulation.md#check-the-simulation). `ecosim run` runs
the same check first and starts nothing if it finds a problem. [Troubleshooting](../guides/troubleshooting.md)
explains more messages.

If you are stuck, open an [issue on GitHub](https://github.com/KIT-IAI-ESA/eCoSim/issues) and attach the `logs`
folder of the run.

## Next steps

[Your own models](your-own-models.md) is for your own FMUs and [Run a simulation](../guides/run-a-simulation.md)
for the options of a run. The other guides are in the sidebar.

---
title: Your own models
description: Write a simulation folder from your FMUs with one command.
---

# Your own models

`ecosim new` writes a simulation folder from FMU files. Each model gets its own folder with a copy of the FMU, its
`.fmc` file and its client config. The folder `server/` holds the server config and `simulation.json`. Inputs and
outputs with the same name are connected, and you can change all these files later.

This page is about FMUs. For a Python class, MATLAB scripts or a Pyro5 object, make the folder in `modules/` by
hand, as the [Python](../guides/python-client.md), [MATLAB](../guides/matlab-client.md) or
[Pyro5](../guides/pyro5-client.md) guide shows. Then add the simulator to `server/simulation.json` yourself. The
Python client guide [shows such an entry](../guides/python-client.md#run-it).

## With your own FMUs

An FMU must be exported for co-simulation, as FMI 2.0 or FMI 3.0, and it needs a binary for your operating system.
eCoSim only passes real numbers between models, type Real in FMI 2.0 and Float64 in FMI 3.0, so `ecosim new` leaves
out inputs and outputs of other types and lists them. If your FMU does not load,
[Troubleshooting](../guides/troubleshooting.md#an-fmu-does-not-load) lists the usual causes.

`uv run ecosim` only works inside `examples`. To use `ecosim` in your own folders, install it once. In the `ecosim`
folder of the clone, run:

```shell
uv tool install --editable ./ecosim-cli
```

The command runs from the clone, so keep it. [Installation](installation.md#use-ecosim-in-any-folder) has the
extras and says how to update.

Then go to the folder with your FMUs and give their names to `ecosim new`, here `plant.fmu` and `controller.fmu`:

```shell
ecosim new my_simulation plant.fmu controller.fmu
```

This writes the folder `my_simulation`. The other commands work the same way without `uv run`, like
`ecosim run my_simulation`.

The folder `my_simulation` must be empty or not exist yet. At the end `ecosim new` checks the new simulation like
`ecosim check`. If it finds a problem, it still writes the files, lists the problem under `Problems:` and ends with
exit code 1. Fix the file it names and run `ecosim check` again.

## The models

Each FMU argument is an `.fmu` file, a folder with `.fmu` files, or `NAME=FILE`. A model is named after its file,
and `NAME=FILE` gives it another name, for example `house2=house.fmu` for a second house. The simulator and its
folder in `modules/` get the same name.

## How the inputs get connected

An input is connected to the output of another model with the same name. A dot and an underscore count as the
same, so `weatherBus_TDryBul` gets its value from `weatherBus.TDryBul`. eCoSim does not convert units, so the list
marks a connection between two different units, like `degC` and `K`.

An input without a matching output keeps the start value from its FMU. `ecosim new` lists it under `Not connected`
and suggests the closest output name if it finds one.

The next example has four FMUs whose names do not all match: a house, its weather, and a heater and a ventilation
system that control the room temperature. The house FMU spells two names wrong, so you see the suggestions. The FMUs
are in `ecosim-test-common/ecosim_test_common/resources/fmu_v2/models/house/linux`. On Windows, use the `windows`
folder next to it:

```shell
uv run ecosim new house_simulation ../ecosim-test-common/ecosim_test_common/resources/fmu_v2/models/house/linux --step-size 1min --steps 200
```

```text
Wrote house_simulation: 4 simulators, 2 connections, no problems.
200 steps of 1 min, from 2024-01-01 00:00 to 2024-01-01 03:20 UTC.
The start date 2024-01-01 is the default. Choose another with --start-date.
  heating      FMI 2.0  house_simulation/modules/heating      0 inputs    1 output
  house        FMI 2.0  house_simulation/modules/house        2 inputs    1 output
  ventilation  FMI 2.0  house_simulation/modules/ventilation  0 inputs   2 outputs
  weather      FMI 2.0  house_simulation/modules/weather      0 inputs  26 outputs
Connections:
  house <- weather, 1 connection
    T_out  <-  T_out
  house <- ventilation, 1 connection
    ventilation_pressure_control_signal  <-  ventilation_pressure_control_signal
Not connected. These inputs keep the start value of their FMU:
  heating.T_room: no output of another model has this name.
  house.dir_sol_iradiance: no output of another model has this name. Did you mean weather.dir_sol_irradiance? Then add --connect house.dir_sol_iradiance=weather.dir_sol_irradiance
  house.heating_heatExchanger_control_signal: no output of another model has this name.
  house.vetnilation_valve_control_signal: no output of another model has this name. Did you mean ventilation.ventilation_valve_control_signal? Then add --connect house.vetnilation_valve_control_signal=ventilation.ventilation_valve_control_signal
  ventilation.T_room: no output of another model has this name.
After a change, check it with: uv run ecosim check house_simulation
Run it with: uv run ecosim run house_simulation
```

The table counts only the connected inputs. An input that is not connected is in the `.fmc` file but not in
`simulation.json`. To connect it later, add it to its simulator in `simulation.json` with `connected_to`, as
[Simulation config](../reference/configuration-files.md#simulation-config) shows.

## Other names and loops

To connect an input to an output with another name, add `--connect INPUT=OUTPUT` once per input, like
`--connect heating.T_room=house.room_temperature`.

With all five connections the house and its two controllers form a loop. The house needs the signals of the
controllers, and the controllers need the room temperature of the house, so no model can take a step first.

Break the loop with `--logical-delay INPUT`. The input then gets the value of the previous step. In the first step
it gets the start value of the FMU, or the value after `=`, like `--logical-delay heating.T_room=293.15`.

Delete the `house_simulation` folder of the first command, then run this one. In PowerShell end each line with
`` ` `` in place of `\`:

```shell
uv run ecosim new house_simulation ../ecosim-test-common/ecosim_test_common/resources/fmu_v2/models/house/linux --step-size 1min --steps 200 \
    --connect house.dir_sol_iradiance=weather.dir_sol_irradiance \
    --connect house.heating_heatExchanger_control_signal=heating.heating_control_signal \
    --connect house.vetnilation_valve_control_signal=ventilation.ventilation_valve_control_signal \
    --connect heating.T_room=house.room_temperature --connect ventilation.T_room=house.room_temperature \
    --logical-delay heating.T_room=293.15 --logical-delay ventilation.T_room=293.15
```

The list shows each delayed input with its start value:

```text
  heating <- house, 1 connection
    T_room  <-  room_temperature   (given with --connect, one step later, starts at 293.15)
  ...
  ventilation <- house, 1 connection
    T_room  <-  room_temperature   (given with --connect, one step later, starts at 293.15)
```

Choose the start value yourself, because without `=293.15` the controllers would start at 0 K, the value in their
FMUs. An input connected to an output of its own model always needs a logical delay.

Without the two `--logical-delay` lines, `ecosim new` finds the loop, writes nothing and stops with:

```text
ecosim new: error: heating, house and ventilation form a loop:
  heating.T_room  <-  house.room_temperature
  house.ventilation_pressure_control_signal  <-  ventilation.ventilation_pressure_control_signal
  house.heating_heatExchanger_control_signal  <-  heating.heating_control_signal
  house.vetnilation_valve_control_signal  <-  ventilation.ventilation_valve_control_signal
  ventilation.T_room  <-  house.room_temperature
Break the loop with a logical delay, for example:
  --logical-delay heating.T_room --logical-delay ventilation.T_room
(run with --debug for the full traceback)
```

## What goes into the files

The new folder has the layout that [Run a simulation](../guides/run-a-simulation.md) shows.

Choose the time with `--step-size`, `--duration` or `--steps`, and `--start-date`. Without them a simulation has
steps of 15 minutes for one day from 2024-01-01, and the output says which values are defaults.

The models always start at time 0, and `--start-date` only puts dates on the results. So if the weather data in
your FMU starts on 1 January, keep the start date on 1 January, or the dates will not match the weather.

`simulation.json` has every output of every model. Remove the outputs you do not need to get smaller result files.

For results in PostgreSQL, give `ecosim new` the option `--database-type postgres`. The `[database]` section of
`server/preferences.ini` then has `server = localhost` and an empty `username`, so fill in your PostgreSQL user.

To change a parameter of an FMU, put it under `start_values` in its client config, as
[Start values](../reference/configuration-files.md#start-values) shows. Use the name from `modelDescription.xml`
inside the FMU, which is a zip file. After any change, check the simulation again with `ecosim check my_simulation`.

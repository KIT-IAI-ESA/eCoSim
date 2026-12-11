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
and suggests the closest output name if it finds one. Such an input is in the `.fmc` file but not in
`simulation.json`. To connect it later, add it to its simulator in `simulation.json` with `connected_to`, as
[Simulation config](../reference/configuration-files.md#simulation-config) shows.

## Other names and loops

To connect an input to an output with another name, add `--connect INPUT=OUTPUT` once per input, like
`--connect controller.T=plant.T_out`.

Models that need each other's outputs in the same step form a loop, so no model can take a step first. When
`ecosim new` finds a loop, it writes nothing, names the models in the loop and suggests the inputs to delay.

Break the loop with `--logical-delay INPUT`. The input then gets the value of the previous step. In the first step
it gets the start value of the FMU, or the value after `=`, like `--logical-delay controller.T=293.15`. An input
connected to an output of its own model always needs a logical delay.

[A house with four FMUs](house-with-four-fmus.md) shows all of this, from two misspelled names to a loop.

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

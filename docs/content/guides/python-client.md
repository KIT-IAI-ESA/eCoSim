---
title: Python client
description: Run a model written as a Python class, in the process of the client.
---

# Python client

`ecosim-client-python` runs a model that is a plain Python class, for example a pandapower grid or a controller.
The client imports the class and calls it once per step, all in one process, so you need no Pyro5 daemon. A model
that runs in the Pyro5 client today can [move to this client](pyro5-client.md#move-a-model-to-the-python-client).

## The model

The model is a class with three methods:

| Method | Called |
| --- | --- |
| `initialize()` | once, before the first step. It returns a dictionary with every output. |
| `do_step(inputs, current_simulation_time, step_size_in_seconds)` | every step. It returns a dictionary with every output. |
| `clear()` | once, at the end |

`do_step` gets the inputs from the other models and two times in seconds. `current_simulation_time` is the start of
this step, counted from the start of the simulation, and `step_size_in_seconds` is the length of the step.

`PythonModel` in `ecosim_client_python.python_model` shows these methods with their types. Your editor can check
your class against it, and your class does not have to inherit from it.

A room that is heated in the morning and in the evening, with an input `outdoor_temperature` and an output
`temperature`:

```python
class Room:
    def __init__(self) -> None:
        self.temperature = 293.15

    def initialize(self) -> dict[str, float]:
        return {"temperature": self.temperature}

    def do_step(self, inputs: dict[str, float], current_simulation_time: float, step_size_in_seconds: float) -> dict[str, float]:
        hour = current_simulation_time / 3600 % 24
        heating_power = 2000.0 if 6 <= hour < 9 or 17 <= hour < 22 else 0.0
        heat_loss = 50.0 * (self.temperature - inputs["outdoor_temperature"])
        self.temperature += (heating_power - heat_loss) * step_size_in_seconds / 1.0e6
        return {"temperature": self.temperature}

    def clear(self) -> None:
        pass
```

An output is a float or a list of floats. The client sends an int or a bool as a float, so `True` arrives as `1.0`.
Convert numpy values with `float()` or `tolist()` first.

## Configuration

Save the class as `room.py` next to the client's `preferences.ini` and set it in the `[python]` section:

```ini
[server]
ip = localhost
port = 1234

[simulator]
simulator_name = room
model_name = room
type = python
fmc_file = [room.fmc]

[python]
model = room:Room
```

`model = room:Room` means the class `Room` in the file `room.py`. The client looks for the file next to the ini
file first, then in the installed packages, so `model = mypackage.grid:Grid` works too. The client calls `Room()`
with no arguments, so put your settings in the class itself.

The client imports the file when it starts, so code at its top level runs right away. Do not start anything there
that waits, like a Pyro5 daemon.

`room.fmc` lists the inputs and outputs, as for every client:

```json
{"inputs": [{"name": "outdoor_temperature", "unit": "K", "required": "true"}], "outputs": [{"name": "temperature", "unit": "K"}]}
```

The [configuration reference](../reference/configuration-files.md) has the other keys, which are the same for
every client.

## Run it

`ecosim new` only knows FMUs. Make the simulation from your FMUs first, then add the Python model by hand. Put the
folder with `room.py`, `preferences.ini` and `room.fmc` into `modules/` and add the simulator to `simulators` in
`server/simulation.json`. To try it, copy `building` to `my_simulation` and put the room into
`my_simulation/modules/room`. This entry in `my_simulation/server/simulation.json` connects the room to the outdoor
temperature of the weather:

```json
{
  "name": "room",
  "model": "room",
  "interfaces": [
    {
      "name": "outdoor_temperature",
      "type": "Input",
      "unit": "K",
      "connected_to": [{"simulator": "2", "interface": "weatherBus.TDryBul"}]
    },
    {"name": "temperature", "type": "Output", "unit": "K"}
  ]
}
```

`"simulator": "2"` is the position of `weather` in `simulators`, counting from 0. A controller that reads the house
and writes back to it forms a loop, and a [logical delay](../reference/configuration-files.md#logical-delays)
breaks it.

`ecosim run my_simulation` then starts the Python client for the room. To start the client yourself, as when
you [start the server and the clients manually](run-a-simulation.md#start-the-server-and-the-clients-manually),
install `ecosim-client-python` and run this in the simulation folder:

```shell
ecosim-client-python --config-file modules/room/preferences.ini
```

The model runs in the Python environment of the client, so the packages it imports have to be there.
[Installation](../getting-started/installation.md#use-ecosim-in-any-folder) shows how to add them for `ecosim run`. A client you
start yourself needs them in its own install:

```shell
uv tool install ecosim-client-python --with pandapower
```

`ecosim run` starts the client in the folder of the run, so a relative path does not find a file next to your model.
Build the path from the model file, like `Path(__file__).parent / "grid.json"`.

The client loads the model before it connects to the server. A missing module, class, method or package
stops it right away:

```text
ecosim-client-python: error: The model room:Rom could not be loaded: module 'room' has no attribute 'Rom' (run with --debug for the full traceback)
```

An error in `initialize()` or `do_step()` stops the client too. Its log shows the error and the step:

```text
room#room: the model failed in step 2: ZeroDivisionError: float division by zero
```

With `--debug`, the log also shows the line of the model code that failed.

## On an HPC cluster

`ecosim-hpc` starts the Python client for every simulator whose `preferences.ini` has `model` in a `[python]`
section. The client runs on any Dask worker, and nothing has to be started before the job.

- The packages the model imports have to be installed in the environment of the job.
- Several clients share one Python process on a worker. Two models whose modules have the same name, for
  example two copies of `room.py` in two folders, cannot run in one process. Use a different file name for
  each.
- A model that computes for a long time in plain Python slows down the other clients on the same worker.
  Use more workers for the job or keep such a model in the Pyro5 client.

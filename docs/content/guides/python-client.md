---
title: Python client
description: Couple a Python model that runs in the process of the client.
---

# Python client

`ecosim-client-python` couples a Python model, for example a pandapower grid or a controller. The model
runs in the process of the client. No Pyro5 daemon is needed.

## The model

The model is a class with three methods:

| Method | Called |
| --- | --- |
| `initialize()` | once, before the first step. It returns a dictionary with every output. |
| `do_step(inputs, current_simulation_time, step_size_in_seconds)` | every step. It returns a dictionary with every output. |
| `clear()` | once, at the end |

`do_step` gets, in this order:

- `inputs`: the inputs from the other simulators
- `current_simulation_time`: the seconds since the start of the simulation, at the start of this step
- `step_size_in_seconds`: the length of this step in seconds

`PythonModel` in `ecosim_client_python.python_model` has these methods with their types. The class of the
model does not need to inherit from it.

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

An output is a float or a list of floats. Convert numpy values with `float()` or `tolist()` first.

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

`model` is the module without `.py`, a `:` and the class. The client looks for the module in the folder of the
ini file first, then in the installed packages. `model = mypackage.grid:Grid` works too. The client creates
the model without arguments, as `Room()`.

The client imports the module. The code at its top level runs when the client starts. Do not start anything
there that waits, such as a Pyro5 daemon.

As for every client, the `.fmc` file lists the inputs and outputs:

```json
{"inputs": [{"name": "outdoor_temperature", "unit": "K", "required": "true"}], "outputs": [{"name": "temperature", "unit": "K"}]}
```

The other keys are the same as for every client, see the [configuration reference](../reference/configuration-files.md).

## Run it

Put the folder with `room.py`, `preferences.ini` and `room.fmc` into `modules/` of a simulation and add the
simulator to `server/simulation.json`, see
[Simulation config](../reference/configuration-files.md#simulation-config). `uv run ecosim run my_simulation`
then starts the Python client for it. To start the client yourself, as in
[Start the server and the clients manually](run-a-simulation.md#start-the-server-and-the-clients-manually), run
this in a simulation folder in `examples`:

```shell
uv run --project .. ecosim-client-python --config-file modules/room/preferences.ini
```

The model runs in the Python environment of the client. The packages it imports have to be installed there,
for example with `uv add --project .. pandapower`. For one run only, add the package with `--with`:

```shell
uv run --project .. --with pandapower ecosim-client-python --config-file modules/grid/preferences.ini
```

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

## Move a model from the Pyro5 client

The `do_step(value_dict)` of a Pyro5 object gets no time and no step size. A small class in its own module
wraps the object, here the `Room` of the [Pyro5 client](pyro5-client.md#the-pyro-object) in `room.py`:

```python
from room import Room


class RoomModel:
    def __init__(self) -> None:
        self.room = Room()

    def initialize(self) -> dict[str, float]:
        return self.room.initialize()

    def do_step(self, inputs: dict[str, float], current_simulation_time: float, step_size_in_seconds: float) -> dict[str, float]:
        return self.room.do_step(inputs)

    def clear(self) -> None:
        self.room.clear()
```

`import Pyro5.api` and `@Pyro5.api.expose` in `room.py` can stay if Pyro5 is installed in the environment
of the client. Otherwise delete both. Move the lines that start the daemon under `if __name__ == "__main__":`
or delete them. The client would wait in `requestLoop()` when it imports the module. Save the wrapper as
`room_model.py` next to `room.py`. In `preferences.ini`, replace the `[pyro]` section with a `[python]`
section with `model = room_model:RoomModel` and set `type = python`. Then start `ecosim-client-python` in
place of the daemon and `ecosim-client-pyro5`.

Keep the Pyro5 client for a model that needs another Python environment or another machine.

## On an HPC cluster

`ecosim-hpc` starts the Python client for every simulator whose `preferences.ini` has `model` in a `[python]`
section. The client runs on any Dask worker. Nothing has to be started before the job.

- The packages the model imports have to be installed in the environment of the job.
- Several clients share one Python process on a worker. Two models whose modules have the same name, for
  example two copies of `room.py` in two folders, cannot run in one process. Use a different file name for
  each.
- A model that computes for a long time in plain Python slows down the other clients on the same worker.
  Use more workers for the job or keep such a model in the Pyro5 client.

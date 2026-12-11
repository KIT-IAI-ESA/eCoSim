---
title: Pyro5 client
description: Run a Python model that lives in its own process or on another machine.
---

# Pyro5 client

`ecosim-client-pyro5` runs a Python model that lives in its own process and is published as a
[Pyro5](https://pyro5.readthedocs.io/) object. Use it when your model needs its own Python environment or runs on
another machine. For anything else the [Python client](python-client.md) is simpler, because it needs no daemon.

`examples` has the Pyro5 client. For the `ecosim` command from `uv tool install`, add the extra `[pyro5]` as
[Installation](../getting-started/installation.md#use-ecosim-in-any-folder) shows.

## Configuration

The `[pyro]` section of the client's `preferences.ini` tells the client where to find the object:

| Key | Meaning |
| --- | --- |
| `pyro_host` | Host name or IP address of the machine where the Python process with the Pyro object runs |
| `pyro_port` | The port Pyro uses. Choose a port that the server and the database do not use. |
| `pyro_object_name` | The name of the published Pyro object, the `objectId` passed to `daemon.register()` |

The section is `[pyro]` in lower case. The [configuration reference](../reference/configuration-files.md) has the
other keys, which are the same for every client.

## The Pyro object

The object has three methods:

| Method | Called |
| --- | --- |
| `initialize()` | once, before the simulation starts. The method must return a dictionary with every output. |
| `do_step(value_dict)` | every step. `value_dict` holds the inputs from the other simulators. The method must return a dictionary with every output. |
| `clear()` | once, after the simulation ends |

The model gets neither the simulation time nor the step size, so it has to keep its own clock and know the step size.

A small Pyro object, with an input `heating_power` and an output `temperature` in the client's `.fmc` file:

```python
import Pyro5.api


@Pyro5.api.expose
class Room:
    def __init__(self) -> None:
        self.temperature = 20.0
        self.running = True

    def initialize(self) -> dict[str, float]:
        return {"temperature": self.temperature}

    def do_step(self, value_dict: dict[str, float]) -> dict[str, float]:
        self.temperature += 0.001 * value_dict["heating_power"]
        return {"temperature": self.temperature}

    def clear(self) -> None:
        self.running = False


room = Room()
daemon = Pyro5.api.Daemon(host="localhost", port=51234)
daemon.register(room, objectId="room")
daemon.requestLoop(loopCondition=lambda: room.running)
daemon.close()
```

The `[pyro]` section for this object:

```ini
[pyro]
pyro_host = localhost
pyro_port = 51234
pyro_object_name = room
```

eCoSim does not start this script, so start it yourself before the run. It ends after the client has called
`clear()`. [Reach the Pyro object](#reach-the-pyro-object) shows how a client on another machine gets to it.

Keep the script in the simulator folder, because `ecosim check`, `ecosim run` and `ecosim-hpc` find a Pyro5
simulator by the `.py` file in its folder.

## Reach the Pyro object

The object has to be registered under `pyro_object_name` before the simulation starts, because the client
connects when it calls `initialize()`.

A Pyro object started on `localhost` only answers on `localhost`, not on the IP address of its machine. A
`Pyro5.api.Daemon()` without a host listens on `localhost` too. For a client on another machine, give the daemon
the host name or IP address of its machine:

```python
daemon = Pyro5.api.Daemon(host="<host name or IP address>", port=<pyro_port>)
daemon.register(model, objectId="<pyro_object_name>")
daemon.requestLoop()
```

Set `pyro_host` and `pyro_port` in `preferences.ini` to the same host and port. Make sure no firewall blocks the port.
Several Pyro objects on one host need different ports. On an HPC cluster the client usually runs on a different
machine from the Pyro object, as [HPC cluster](hpc-cluster.md#pyro5-simulators) explains.

If nothing answers on `pyro_host` and `pyro_port` yet, `ecosim check` only warns, because you may start the object
later. `ecosim run` counts it as a problem and does not start. A client that cannot reach the Pyro object, or
loses it during the run, stops with an error that names its ini file, `pyro_host` and `pyro_port`.

## Move a model to the Python client

The Python client passes the time and the step size to `do_step` of its [model](python-client.md#the-model), but
`do_step(value_dict)` of a Pyro5 object takes neither. So wrap the object in a small class in its own module. Here
it wraps the `Room` from [The Pyro object](#the-pyro-object), saved as `room.py`:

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

1. Save the wrapper as `room_model.py` next to `room.py`.
2. In `room.py`, move the lines that start the daemon under `if __name__ == "__main__":` or delete them.
   Otherwise the client hangs in `requestLoop()` when it imports the file. If Pyro5 is not installed where the
   Python client runs, also delete `import Pyro5.api` and `@Pyro5.api.expose`.
3. In `preferences.ini`, replace the `[pyro]` section with a `[python]` section that has
   `model = room_model:RoomModel`, and set `type = python`.
4. You no longer start the daemon. `ecosim run` now starts `ecosim-client-python` for the model. If you start
   the clients yourself, start `ecosim-client-python` in place of `ecosim-client-pyro5`.

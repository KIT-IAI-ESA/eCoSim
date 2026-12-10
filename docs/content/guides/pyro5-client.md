---
title: Pyro5 client
description: Couple a Python model that runs in its own process.
---

# Pyro5 client

`ecosim-client-pyro5` couples a Python model that runs in its own process and is published as a
[Pyro5](https://pyro5.readthedocs.io/) object, for example a pandapower grid.

A model that can run in the Python environment of eCoSim needs no Pyro5. The [Python client](python-client.md)
runs it without a daemon.

The client comes with the extra `ecosim-cli[pyro5]`, see [Installation](../getting-started/installation.md#packages).
`examples` has it.

## Configuration

The `[pyro]` section of the client's `preferences.ini` tells the client where to find the object:

| Key | Meaning |
| --- | --- |
| `pyro_host` | Host name or IP address of the machine where the Python process with the Pyro object runs |
| `pyro_port` | The port Pyro uses. Choose a different port than the one of the server and the database. |
| `pyro_object_name` | The name of the published Pyro object, the `objectId` passed to `daemon.register()` |

The section is `[pyro]` in lower case. The other keys are the same as for every client, see the
[configuration reference](../reference/configuration-files.md).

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

Start the script before the client. Here `pyro_host` is `localhost`, `pyro_port` is `51234` and
`pyro_object_name` is `room`. For a client on another machine, see
[Reach the Pyro object](#reach-the-pyro-object).

The script ends after the client has called `clear()`.

`ecosim check`, `ecosim run` and `ecosim-hpc` find a Pyro5 simulator by a `.py` file in its folder. Keep the
script of the Pyro object there.

## Reach the Pyro object

eCoSim does not start the Python process with the Pyro object. Start it before the run. The object has to be
registered under `pyro_object_name` before the simulation starts. The client connects when it calls
`initialize()`.

A Pyro object started on `localhost` only answers on `localhost`, not on the IP address of its machine. A
`Pyro5.api.Daemon()` without a host listens on `localhost` too. For a client on another machine, give the daemon
the host name or IP address of its machine:

```python
daemon = Pyro5.api.Daemon(host="<host name or IP address>", port=<pyro_port>)
daemon.register(model, objectId="<pyro_object_name>")
daemon.requestLoop()
```

`pyro_host` and `pyro_port` in `preferences.ini` are the same host and port. No firewall may block the port.
Several Pyro objects on one host need different ports. On an HPC cluster the client most likely runs on another
machine than the Pyro object, see [HPC cluster](hpc-cluster.md#pyro5-simulators).

`ecosim check` warns when nothing listens on `pyro_host` and `pyro_port` yet. `ecosim run` then starts nothing.
A client that cannot reach the Pyro object, or loses it during the run, stops with an error that names its ini
file, `pyro_host` and `pyro_port`.

## Move a model to the Python client

The Python client gives the `do_step` of its [model](python-client.md#the-model) the time and the step size. The
`do_step(value_dict)` of a Pyro5 object gets neither. A small class in its own module wraps the object, here the
`Room` of [The Pyro object](#the-pyro-object) in `room.py`:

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

# ecosim-client-python

`ecosim-client-python` connects a Python model to an eCoSim server. The model runs in the process of
the client, so no Pyro5 daemon is needed.

The model is a class with three methods:

- `initialize()` returns a dictionary with every output
- `do_step(inputs, current_simulation_time, step_size_in_seconds)` gets the inputs and the time and returns a dictionary with every output
- `clear()` runs once at the end

The `[python]` section of the client's `preferences.ini` sets the module and the class:

```ini
[python]
model = room:Room
```

The client finds `room.py` next to the ini file or in the installed packages.

```shell
ecosim-client-python --config-file modules/room/preferences.ini
```

See the [Python client guide](https://ecosim.easimov.com/docs/guides/python-client) for the details.

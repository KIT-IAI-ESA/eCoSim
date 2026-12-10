# eCoSim client for Pyro5 models

`ecosim-client-pyro5` couples a Python model that runs in its own process with an eCoSim server. The model is
published as a [Pyro5](https://pyro5.readthedocs.io/) object.

```shell
pip install ecosim-client-pyro5
```

The Pyro object has three methods:

- `initialize()` returns a dictionary with every output
- `do_step(value_dict)` gets the inputs and returns a dictionary with every output
- `clear()` runs once at the end

The `[pyro]` section of the client's `preferences.ini` says where the object is:

- `pyro_host` is the host name or IP address of the machine with the Pyro object
- `pyro_port` is the port Pyro uses
- `pyro_object_name` is the `objectId` passed to `daemon.register()`

See the [Pyro5 client guide](https://ecosim.easimov.com/docs/guides/pyro5-client) for the details.

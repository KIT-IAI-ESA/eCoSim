# ecosim

eCoSim runs several simulation models together as one simulation, for example a house, its heating
and the weather. In every step it passes the outputs of each model on to the models that need them.

This package gives you the `ecosim` command to write, check and run a simulation locally. The code is in `ecosim-cli`,
which it installs in the same version. Install `ecosim` with uv, or with pip into a virtual environment with
Python 3.12 or newer:

```shell
uv tool install ecosim
# or
pip install ecosim
```

`ecosim --help` lists the commands. The extra `[pyro5]` adds the Pyro5 client and `[pandas]` adds pandas for the
results, for example `uv tool install "ecosim[pyro5,pandas]"`.

See the [documentation](https://ecosim.easimov.com/docs) for the details.

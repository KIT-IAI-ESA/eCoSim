# ecosim

Installs `ecosim-cli` in the same version, which gives the `ecosim` command to write, check and run a simulation locally.
The package has no code of its own. Install it into a virtual environment with Python 3.12 or newer:

```shell
pip install ecosim
ecosim --help
```

`pip install "ecosim[pyro5]"` adds the Pyro5 client, `pip install "ecosim[pandas]"` adds pandas for reading the results.

See the [documentation](https://ecosim.easimov.com/docs) for the details.

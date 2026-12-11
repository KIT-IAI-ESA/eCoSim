# eCoSim CLI

eCoSim runs several simulation models together as one simulation, for example a house, its heating
and the weather. In every step it passes the outputs of each model on to the models that need them.

`ecosim` runs a simulation locally with one command. It installs the eCoSim server, both FMU clients and the
Python client. It needs Python 3.12 or newer.

```shell
pip install ecosim-cli
```

Write a simulation from your FMUs, check it, run it and look at the results:

```shell
ecosim new my_simulation house.fmu weather.fmu
ecosim check my_simulation
ecosim run my_simulation
ecosim results my_simulation
```

`ecosim new` writes a simulation folder from FMU files. The folder has `server/simulation.json`,
`server/preferences.ini` and one folder per simulator in `modules/`, like `examples/building` in the repository.

`ecosim check` reads the config files and the models of a simulation. It lists every problem with its file.

`ecosim run` checks the simulation, then starts the server and one client per simulator. Each run gets its own
folder in `my_simulation/results` with the results and the logs. Ctrl-C stops the run.

`ecosim results` shows the newest run of a simulation with the minimum, mean and maximum of every output.
`--csv results.csv` writes the values as one table.

`ecosim parameters house.fmu wall` lists the variables of an FMU that can get a start value and have `wall` in
their name or description.

The extras add the Pyro5 client (`ecosim-cli[pyro5]`) and pandas for the results (`ecosim-cli[pandas]`). The MATLAB client
needs Python 3.12 and is installed separately, see the
[MATLAB client guide](https://ecosim.easimov.com/docs/guides/matlab-client).

See the [documentation](https://ecosim.easimov.com/docs) for the details.

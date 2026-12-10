# eCoSim client for MATLAB models

`ecosim-client-matlab` couples a model written as MATLAB scripts with an eCoSim server. It needs a MATLAB
installation and Python 3.12.

The extra `R2024b` installs the MATLAB engine for MATLAB R2024b. Install the client in a Python 3.12 environment:

```shell
pip install "ecosim-client-matlab[R2024b]"
```

The model is three scripts in one folder:

- `setup.m` runs once before the simulation starts
- `step.m` runs every step
- `finishing.m` runs once after the simulation ends

The `[matlab]` section of the client's `preferences.ini` names the folder with `scriptfolder`, relative to the ini file.

See the [MATLAB client guide](https://ecosim.easimov.com/docs/guides/matlab-client) for the details.

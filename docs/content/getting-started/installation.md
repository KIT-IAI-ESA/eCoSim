---
title: Installation
description: What you need, how to get eCoSim, and how to use the ecosim command in any folder.
---

# Installation

## Requirements

- Linux, Windows or macOS. An FMU needs a binary for the system it runs on. The FMUs of the examples have one for
  Windows and for newer Linux only, such as Ubuntu 22.04, Debian 12 or RHEL 9, so the quick start does not run on
  macOS or an older Linux yet.
- [uv](https://docs.astral.sh/uv/), or pip
- Python 3.12 or newer, which uv downloads if you have none. The MATLAB client needs exactly 3.12.
- PostgreSQL, only if you want the results
  [in a database](../guides/run-a-simulation.md#store-the-results-in-postgresql)
- Docker or Podman, only for the [Docker example](../guides/docker.md)

## Use eCoSim in any folder

eCoSim is on PyPI. Install the `ecosim` command once with uv:

```shell
uv tool install ecosim
# or with both extras
uv tool install "ecosim[pyro5,pandas]"
```

The first line is enough for a run on one computer, because it brings the server, both FMU clients and the Python
client. `[pyro5]` adds the Pyro5 client and `[pandas]` adds pandas for reading results in Python. If your Python model
imports a package, add it to the install, like `uv tool install ecosim --with pandapower`, because `ecosim run`
starts the Python client from there.

If uv warns that a folder is not on your `PATH`, run `uv tool update-shell` and open a new terminal.
`uv tool upgrade ecosim` updates the command and `uv tool uninstall ecosim` removes it.

Without uv, install the same package with pip into a virtual environment with Python 3.12 or newer:

```shell
pip install ecosim
# or with both extras
pip install "ecosim[pyro5,pandas]"
```

A package that your Python model imports goes into the same environment, like `pip install pandapower`.

`ecosim example building` then downloads the building example of the [quick start](quick-start.md) into the folder
`building`.

## From the source

The [HPC guide](../guides/hpc-cluster.md), the examples [A house model with four FMUs](house-with-four-fmus.md)
and [Docker](../guides/docker.md#one-container-per-program), and the work on eCoSim itself need a clone:

```shell
git clone https://github.com/eASiMOV/ecosim.git
cd ecosim
```

In the clone, `uv run ecosim` works in the folder `examples`, which also has the server, every client and
`ecosim-hpc`. The first `uv run` in a folder sets up what it needs, which takes a minute. To use the command of the clone in any
folder, install it from the clone instead of from PyPI. Run this in the main folder of the clone:

```shell
uv tool install --editable ./ecosim
```

This command uses the files of the clone, so keep the clone. After a `git pull` it runs the new code. If a package is
missing after that, run the install line again with `--reinstall`. To go back to the version from PyPI, run
`uv tool uninstall ecosim` before you install it again, because uv keeps the clone otherwise.

The MATLAB client is not part of this install. The [MATLAB client](../guides/matlab-client.md) page shows how to set
it up with the MATLAB engine. The [command-line reference](../reference/command-line.md) lists every command and its
options.

To work on eCoSim itself, start with [Project setup](../development/project-setup.md).

## Network

The server and the clients talk without a login and without encryption, so anyone who can reach the
server port can join a run. By default the server only listens on `localhost`. When you set another
host, run eCoSim only in a network you trust, for example behind a firewall. An HPC run also opens the
ports of Dask, which run any code they get. The
[security policy](https://github.com/eASiMOV/eCoSim/blob/main/SECURITY.md) says more about this and how
to report a security problem.

---
title: Installation
description: What you need, how to get eCoSim, and how to use the ecosim command in any folder.
---

# Installation

## Requirements

- Linux, Windows or macOS. An FMU needs a binary for the system it runs on. The FMUs of the examples have one for
  Linux and Windows only, so the quick start does not run on macOS yet.
- git and [uv](https://docs.astral.sh/uv/)
- Python 3.12 to 3.14, which uv downloads if you have none. The MATLAB client needs exactly 3.12.
- PostgreSQL, only if you want the results
  [in a database](../guides/run-a-simulation.md#store-the-results-in-postgresql)
- Docker or Podman, only for the [Docker example](../guides/docker.md)

## Get the source

```shell
git clone https://github.com/KIT-IAI-ESA/ecosim.git
cd ecosim
```

If you did the quick start, you have it already. You run eCoSim from this folder, because the packages are not on
PyPI yet. The first `uv run` in a folder sets up what it needs, which takes a minute. `examples` has the `ecosim`
command, the server, every client and `ecosim-hpc`, so the [quick start](quick-start.md) runs there.

## Use ecosim in any folder

`uv run ecosim` only works inside `examples`. To use `ecosim` in any folder, install it once. Run this in the
`ecosim` folder of the clone:

```shell
uv tool install --editable ./ecosim-cli
# or with both extras
uv tool install --editable "./ecosim-cli[pyro5,pandas]"
```

The first line is enough for a run on one computer, because it brings the server, both FMU clients and the Python
client. `[pyro5]` adds the Pyro5 client and `[pandas]` adds pandas for reading results in Python. If your Python model
imports a package, add it with `--with`, like `--with pandapower`, because `ecosim run` starts the Python client
from this install.

If uv warns that a folder is not on your `PATH`, run `uv tool update-shell` and open a new terminal.

The command uses the files of the clone, so keep the clone. After a `git pull` it runs the new code. If a package is
missing after that, run the install line again with `--reinstall`. `uv tool uninstall ecosim-cli` removes the
command.

The MATLAB client is not part of this install. The [MATLAB client](../guides/matlab-client.md) page shows how to set
it up with the MATLAB engine. The [command-line reference](../reference/command-line.md) lists every command and its
options.

To work on eCoSim itself, start with [Project setup](../development/project-setup.md).

## Network

The server and the clients talk without a login and without encryption, so anyone who can reach the
server port can join a run. By default the server only listens on `localhost`. When you set another
host, run eCoSim only in a network you trust, for example inside a cluster job or behind a firewall.
The [security policy](https://github.com/KIT-IAI-ESA/eCoSim/blob/main/SECURITY.md) says how to report
a security problem.

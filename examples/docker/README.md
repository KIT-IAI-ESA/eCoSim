# Docker example

The guide for this example is part of the documentation:
[Docker](../../docs/content/guides/docker.md).

## How the compose files are set up

No service publishes a port. The clients reach the server over the compose network. Both variants can run at the
same time, even next to something on the host that uses port `1234` or `5432`.

The client configs next to the models point at `localhost:1234`. The compose files give the clients
`--server-host=server` on the command line, and the configs stay as they are. The clients start together with the
server and try to connect for 30 seconds. The models are mounted from `../../../ecosim-test-common/`. With a wrong
path a client fails on a missing model, not on the mount.

In the `postgres` variant the server writes into the database `sim_control` and the schema `ecosim_example`.
`--database-drop-existing-schema` in the compose file lets the example run again. Without it the server stops
when the schema of an earlier run is still there. `ssl=false` in `server_config.ini` fits the database
container, where TLS is off.

In the `file` variant `type=file` and `directory=/results` in `server_config.ini` make the server write files.
A second run adds its results to the files that are already there.

The command of an image is its `ENTRYPOINT`. `command:` in a compose file only lists the arguments, and
`docker run ghcr.io/kit-iai-esa/ecosim-server --help` works the same way.

The images come from `ghcr.io/kit-iai-esa`. `build-and-run.sh` sets `ECOSIM_IMAGE_REGISTRY=localhost` to use the
ones it built. Each service in `dev/docker/compose.yaml` sets `image: localhost/<service>:latest`. Without it
compose puts the folder name in front, like `localhost/docker_<service>`, and the example keeps using an older
image.

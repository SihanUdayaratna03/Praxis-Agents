# Running Praxis on OpenChoreo (local k3d)

Nothing here has been run on a cluster yet. The Dockerfiles and the YAML are
written from the OpenChoreo v1.3.x docs and checked only as far as CI can check
them. The first real run is yours, and its result goes in `docs/PLATFORM.md`.

## Steps

1. Install OpenChoreo on k3d with the docs' one-liner, pinned to v1.3.3:
   <https://openchoreo.dev/docs/getting-started/try-it-out/on-k3d-locally/>
   (needs Docker 26+ with 8 GB RAM and 4 CPU).
2. Build the two images from the repo root:
   ```
   docker build -t praxis:local .
   docker build -t victim:local -f deploy/victim/Dockerfile .
   ```
3. Load them into the cluster the install created (named `openchoreo`):
   ```
   k3d image import praxis:local victim:local -c openchoreo
   ```
4. Deploy:
   ```
   kubectl apply -f deploy/openchoreo/
   kubectl get component,workload
   ```
5. Find the URLs. The docs give the pattern
   `http://development-default.openchoreoapis.localhost:19080/<component>-<endpoint>/`,
   so the victim is at `/victim-http/healthz`.
6. Clean up with `k3d cluster delete openchoreo`.

## Known unknowns

- **The dashboard behind a path prefix.** Found on the first k3d run: the pages
  asked for `/static/...` and `/api/...` from the root, which the gateway does
  not route, so the dashboard loaded without its assets. The pages and scripts
  now use relative URLs. Checked in a browser behind a stand-in proxy that strips
  `/praxis-http`, and in CI by `tests/web/test_static.py`. Not yet re-checked
  through the real gateway. The API docs page (`/api/docs`) is not covered: it
  asks for its schema from the root.
- **`parameters`** (`exposed`, `port`, `replicas`) are taken from the docs'
  private-registry example. `kubectl apply` will say if the type rejects them.
- **Storage.** Praxis seeds its demo store at container start, on the container's
  own disk. It resets when the pod restarts. The docs page read does not cover
  volumes.
- **Project.** Both components use the `default` project that the install
  creates. No Project resource is authored here.
- **The images have not been built by the author.** CI builds both.

## Game day

A scripted agent diagnoses faults injected into the victim service, and Praxis
measures it. The agent is a script, not a model: its skill and its stated
confidence are parameters. The injected fault is the ground truth, so no review
is needed.

Without a cluster (the victim runs inside the script):

```
uv run python deploy/gameday/run.py --replay
uv run praxis sre report --path .praxis-tmp/gameday_reports.jsonl
```

Against a running victim, for example through the OpenChoreo gateway:

```
uv run python deploy/gameday/run.py --url http://<gateway>/victim-http --incidents 6
```

Over HTTP a latency fault really sleeps, so keep `--incidents` small.

With the defaults (30 incidents, skill 0.62, claimed confidence 0.85) Praxis
reports the agent as overconfident on both alert classes. Seeds 7, 8 and 9 all
do. A skill of 1.0 gives a calibrated agent and every assumption holds.

# Running Praxis on OpenChoreo (local k3d)

Run once on a k3d cluster, on 2026-12-06, in a GitHub Codespace (OpenChoreo
v1.3.4, Helm v4.3.1, kubectl v1.37.2). Both components came up, the gateway
served them, and a game day ran against the victim. Nothing runs this in CI, so
it is a one-off, not a guarantee. The result is in `docs/PLATFORM.md`.

## Steps

1. Install OpenChoreo on k3d with the docs' one-liner, pinned to v1.3.4 and without `--with-build` or
   `--with-observability` (the images are built by hand below):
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

- **The dashboard behind a path prefix.** Found on the first run: the pages
  asked for `/static/...` and `/api/...` from the root, which the gateway does
  not route, so the dashboard loaded without its assets. The pages and scripts
  now use relative URLs, and `tests/web/test_static.py` keeps it that way.
  Through the real gateway, `curl` got 200 for the page, its assets and the API
  under `/praxis-http/`. A browser was not pointed at the gateway. The API docs
  page (`/api/docs`) is not covered: it asks for its schema from the root.
- **`parameters`** (`exposed`, `port`, `replicas`) were accepted: `kubectl apply`
  created all four resources and both pods ran.
- **Storage.** Praxis seeds its demo store at container start, on the container's
  own disk. It resets when the pod restarts. A restart was not tried, and the
  docs page read does not cover volumes.
- **Project.** Both components use the `default` project that the install
  creates. They ran in `dp-default-default-development-*`.
- **Not tried:** the OpenChoreo RCA agent (it needs an LLM key), `triggerAiRca`
  alert rules, and anything on AWS.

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

Over HTTP a latency fault really sleeps, so keep `--incidents` small. On the
k3d run 6 incidents gave no numbers (three reviewed per class, five needed) and
16 gave eight per class: stated confidence 83% against 75% right, and
time-to-mitigate about 1.9x under on both. Eight is a small sample, so read
that as the pipeline working, not as a finding about any agent.

With the defaults (30 incidents, skill 0.62, claimed confidence 0.85) Praxis
reports the agent as overconfident on both alert classes. Seeds 7, 8 and 9 all
do. A skill of 1.0 gives a calibrated agent and every assumption holds.

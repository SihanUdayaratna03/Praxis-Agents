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

- **The dashboard behind a path prefix.** The gateway routes by that prefix, and
  the dashboard links to `/static/...` and `/api/...` from the root. If the
  prefix is stripped, the page loads without its assets. If this happens it
  needs a base-path option in the dashboard (see `BACKLOG.md`).
- **`parameters`** (`exposed`, `port`, `replicas`) are taken from the docs'
  private-registry example. `kubectl apply` will say if the type rejects them.
- **Storage.** Praxis seeds its demo store at container start, on the container's
  own disk. It resets when the pod restarts. The docs page read does not cover
  volumes.
- **Project.** Both components use the `default` project that the install
  creates. No Project resource is authored here.
- **The images have not been built by the author.** CI builds both.

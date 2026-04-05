# Entry #2

**Date Range:** March 17 – March 23, 2025

---

## 1. Current Progress & Goals

Week two was the core implementation sprint. With the architecture settled, the team moved into parallel development tracks. By end of week, all three application layers were functional in isolation and we began wiring them together.

**Tasks Completed:**
- **Frontend (Member A):**
  - Completed the full HTML structure (`index.html`) with all semantic sections: nav pill, hero column, ledger column, search card, edit modal, and toast notification system.
  - Implemented the complete `style.css` with CSS custom properties, animated cloud drifting, layered hill gradients, and the glassmorphism card system using `backdrop-filter: blur()`.
  - Built the SVG accuracy ring with animated `stroke-dashoffset` transitions.
  - Wrote `app.js` with all four CRUD functions (`fetchMovies`, `logMovie`, `saveEdit`, `deleteMovie`) and the TMDB search handler.
  - Wrote the Nginx `Dockerfile` and `nginx.conf`.

- **Backend (Member B):**
  - Completed `main.py` with all five endpoints: `GET /movies`, `POST /movies`, `PUT /movies/{id}`, `DELETE /movies/{id}`, `GET /search`.
  - Implemented duplicate detection on `POST /movies` using the `tmdb_id` field.
  - Configured CORS middleware to allow all origins (acceptable for localhost lab).
  - Added `startup` event to auto-create the `movies` table using SQLAlchemy `metadata.create_all()` — eliminating the need for manual migration scripts.
  - Wrote the backend `Dockerfile` with `python:3.11-slim` base image.
  - Tested all endpoints locally against a Docker-run PostgreSQL container.

- **Kubernetes (Member C):**
  - Wrote all nine manifest files (Namespace through frontend Service).
  - Used `envFrom` pattern replaced with explicit `valueFrom` references for clarity and auditability.
  - Configured `readinessProbe` and `livenessProbe` for all three workloads.
  - Set `imagePullPolicy: Never` on both Deployments to ensure K8s uses local Docker images.

---

## 2. Challenges & Roadblocks

- **`DATABASE_URL` Environment Variable Composition:** FastAPI's `databases` library requires a full connection string. Constructing it dynamically in a K8s manifest from multiple `valueFrom` fields is not natively supported in YAML. We needed a workaround.
- **CORS During Local Testing:** Before the full K8s stack was running, the frontend (opened via `file://`) could not reach the backend running on `localhost:8000` due to browser CORS restrictions in some browsers.
- **StatefulSet `PGDATA` Subdirectory:** PostgreSQL inside a container fails if the mounted volume root is not empty. The `PGDATA=/var/lib/postgresql/data/pgdata` subdirectory pattern is required to avoid this.
- **Image Not Found in K8s:** On first `kubectl apply`, the pods crashed with `ErrImagePull` because images hadn't been built yet with the correct tag expected by the manifests.

---

## 3. Problem Solving & Pivots

- **`DATABASE_URL` Fix:** We used Kubernetes's variable substitution feature — defining `POSTGRES_USER`, `POSTGRES_PASSWORD`, etc. as individual env vars first, then referencing them in the `DATABASE_URL` value using `$(VAR_NAME)` syntax. This is a native K8s feature that works without any init containers or scripts.
- **CORS for Dev:** Member A used the VS Code Live Server extension and a browser flag (`--disable-web-security`) only during solo testing. In the full K8s stack, both frontend and backend are on the same cluster, so CORS is a non-issue in production-equivalent mode.
- **`PGDATA` Subdirectory:** Documented the subdirectory pattern in the StatefulSet manifest as an inline comment. This is now a permanent team note.
- **Image Build Order:** Created a `build.sh` helper script that builds both Docker images with correct tags before any `kubectl apply` commands are run. Added this to the README as a mandatory first step.

**Lesson Learned:** Reading the Kubernetes documentation on dependent environment variables saved hours of debugging. The `$(VAR_NAME)` interpolation feature is not widely documented in tutorials.

---

## 4. Discussion of Next Steps

- **Member A:** Polish UI details — hover animations on movie cards, loading states during API calls, and the search result item click handlers. Test the full CRUD flow end-to-end in the browser once the stack is up.
- **Member B:** Write the `build.sh` convenience script. Verify the `/health` endpoint responds correctly to K8s probes by watching pod events with `kubectl describe pod`.
- **Member C:** Perform the full deployment sequence: apply all manifests in order (00 → 09), verify all pods reach `Running` state, confirm PVC is `Bound`, and do a pod-delete test to verify PostgreSQL data persistence.
- **Whole Team:** Draft the README and narration script. Begin rehearsing the demo walkthrough. Prepare the self-healing, scaling, and rollback demonstrations.

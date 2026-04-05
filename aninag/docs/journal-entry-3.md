# Entry #3

**Date Range:** March 24 – March 30, 2025

---

## 1. Current Progress & Goals

The final week focused on integration testing, demo preparation, and documentation. This was the most satisfying phase — watching the fully containerized, orchestrated application come alive on a local Kubernetes cluster for the first time.

**Tasks Completed:**
- **Full Stack Integration:** Successfully ran the complete deployment sequence. All pods reached `Running` status within 90 seconds. The frontend loads cleanly at `http://localhost:30080` and the backend API is reachable at `http://localhost:30800`.
- **CRUD Verification:** Performed manual end-to-end testing of all four operations:
  - **Create:** Searched "Interstellar" via TMDB, clicked Log — appeared instantly in the ledger.
  - **Read:** Refreshed the page — all entries persisted correctly from PostgreSQL.
  - **Update:** Clicked Edit on "Interstellar," gave it a 9/10 rating and notes — saved successfully.
  - **Delete:** Removed a test entry — disappeared from the UI and confirmed gone via `GET /movies`.
- **Persistence Test:** Deleted the `postgres-0` pod manually. StatefulSet recreated it within ~20 seconds. After reconnection, all movie entries were intact — PVC worked correctly.
- **Self-Healing Demo:** Manually deleted `frontend` and `backend` pods. Kubernetes ReplicaSet controllers brought new pods online within seconds. The app remained accessible during backend pod replacement (rolling update behavior).
- **Scaling Demo:** Scaled backend from 2 → 4 replicas using `kubectl scale`. Scaled back to 1. No data loss or downtime observed.
- **Rollback Demo:** Used `kubectl rollout undo` on the backend deployment. Verified previous ReplicaSet was restored.
- **README:** Completed the full `README.md` with setup instructions, demo guide, and troubleshooting section.
- **Narration Script:** Finalized the 3-member script and rehearsed twice as a team.

---

## 2. Challenges & Roadblocks

- **Backend Pod Not Ready After Postgres Restart:** When the `postgres-0` pod was deleted, the backend pods began failing their readiness probes (since the DB was temporarily unavailable). They showed `0/1 READY` briefly, which briefly interrupted the frontend's ability to load movies.
- **TMDB Poster Images Blocked:** In one test environment (a campus network), TMDB's CDN (`image.tmdb.org`) was partially blocked. Poster images failed to load for some search results.
- **Narration Timing:** Initial rehearsal ran 9 minutes — over the assumed 7-minute budget. Required trimming.

---

## 3. Problem Solving & Pivots

- **Backend Readiness During DB Restart:** We increased the backend's `livenessProbe.initialDelaySeconds` to 15 and `failureThreshold` to 6. This gives the backend more retries before being killed. Additionally, the FastAPI app's `startup` event includes a retry loop that waits for the database to become available before accepting traffic — a graceful reconnection pattern.
- **TMDB Image Fallback:** Added a placeholder image URL in `app.js` as a fallback when `poster_path` is null or when the `<img>` element fires an `onerror` event. The app degrades gracefully without broken image icons.
- **Script Trimming:** Removed redundant explanation of YAML syntax from Member C's section. The demo now focuses on observable behavior (pods appearing, data persisting) rather than config file narration.

**Lesson Learned:** Kubernetes probes are not just a deployment checkbox — they are the mechanism by which the cluster decides whether your app is healthy. Tuning `initialDelaySeconds` and `failureThreshold` requires understanding your app's actual cold-start time under load.

**Biggest Takeaway of the Project:** Persistent Volumes are what truly differentiate a "stateful" Kubernetes application from a stateless one. Watching movie data survive a pod deletion — data that would have been completely lost in a volume-less setup — made the concept deeply concrete in a way that reading documentation never could.

---

## 4. Discussion of Next Steps

The project is complete and ready for submission. If time permits before the final presentation, the team would like to explore:

- **Horizontal Pod Autoscaler (HPA):** Automatically scale backend replicas based on CPU load — a natural next step beyond manual `kubectl scale`.
- **Ingress Controller:** Replace NodePort Services with a proper Ingress resource and `nginx-ingress-controller`, which is closer to production patterns.
- **Health Dashboard Enhancement:** Make the Kubernetes status widget on the frontend pull live data from the `/health` endpoint on a polling interval, rather than showing static mock data.
- **TMDB "Now Playing" Widget:** Add a read-only panel showing what's currently in theaters — purely a `GET` to TMDB, no database interaction needed.

These features are out of scope for WPH-01-LAB but represent a clear growth path for the application.

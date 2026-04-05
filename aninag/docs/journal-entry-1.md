# Entry #1

**Date Range:** March 10 – March 16, 2025

---

## 1. Current Progress & Goals

This week marked the official kickoff of the Aninag project. Our primary goal was to establish the project's architectural foundation and agree on the full technology stack before writing any production code.

**Tasks Completed:**
- Held initial team planning session; assigned roles: Member A (Frontend/UI), Member B (Backend/API), Member C (Kubernetes/DevOps).
- Finalized the technology stack: **HTML/CSS/JS** for the frontend (served via Nginx), **FastAPI (Python)** for the backend REST API, and **PostgreSQL 15** as the persistent database.
- Decided to use **Docker Desktop's built-in Kubernetes** for the local cluster, eliminating the need for Minikube or Kind.
- Sketched the UI wireframes for the Frutiger Aero aesthetic — the sky background, glassmorphic card system, the greeting hero panel, and the Kubernetes status widget.
- Created the GitHub repository and established branch conventions (`main`, `dev`, `feature/*`).
- Drafted the initial data schema for the `movies` table: `id`, `tmdb_id`, `title`, `year`, `poster_path`, `tmdb_rating`, `status`, `user_rating`, `notes`, `created_at`.
- Registered for a TMDB API key and confirmed the `/search/movie` endpoint works as expected via Postman.
- Outlined all required Kubernetes objects: Namespace, ConfigMap, Secret, PVC, StatefulSet (Postgres), two Deployments (frontend, backend), and three Services.

---

## 2. Challenges & Roadblocks

- **TMDB API Key Policy:** We initially considered embedding the TMDB key directly in the frontend JavaScript for simplicity. After reviewing TMDB's terms and considering security best practices, we pivoted to building a backend proxy. This added scope but was the correct architectural decision.
- **K8s Storage Class Uncertainty:** There was initial confusion about which `storageClassName` to use on Docker Desktop. After research, we confirmed `hostpath` is the correct value for the Docker Desktop local provisioner.
- **Team Skill Gap in Kubernetes:** Member C had limited prior experience with StatefulSets specifically. We identified this early and allocated extra research time for the database layer.

---

## 3. Problem Solving & Pivots

- **Backend Proxy Decision:** Instead of exposing the TMDB API key in frontend code, we designed a `/search?q=` endpoint on the FastAPI backend. The key is stored in a Kubernetes Secret and injected as an environment variable at runtime. This is the professionally correct pattern for API key management.
- **StorageClass Research:** Reviewed the Docker Desktop documentation and confirmed `hostpath` as the default StorageClass. Documented this in the project README so the team could reference it quickly.
- **K8s Learning:** Member C completed the official Kubernetes "StatefulSets" tutorial and shared a summary with the team. We also bookmarked the `pg_isready` command for use in readiness probes.

**Lesson Learned:** Front-loading architectural decisions — even for a simple CRUD project — saves significantly more time than discovering blockers mid-implementation.

---

## 4. Discussion of Next Steps

- **Member A:** Begin coding the HTML/CSS shell for the frontend. Implement the sky background, navigation pill, and glass card layout. No JavaScript logic yet — structure and aesthetics first.
- **Member B:** Scaffold the FastAPI application. Implement the `/health` endpoint and stub all four CRUD routes. Configure `databases` + `sqlalchemy` for async PostgreSQL access.
- **Member C:** Write the Namespace, ConfigMap, Secret, and PVC manifests. Set up Docker Desktop with Kubernetes enabled and verify `kubectl cluster-info` returns a healthy cluster.
- **Whole Team:** Reconvene at end of week to do a "paper review" of all K8s manifests before any `kubectl apply` commands are run.

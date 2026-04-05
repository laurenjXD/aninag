# 🎬 Aninag — Cinematic Ledger

> **WPH-01-LAB** · University Final Project · Docker Desktop Kubernetes · CRUD on Persistent Volumes

Aninag is a full-stack movie logging application deployed on a local Kubernetes cluster. Users can search real films via the TMDB API, log them to a PostgreSQL database, edit their ratings, and remove entries — all persisted across pod restarts through a PersistentVolumeClaim.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Step 1 — Build Docker Images](#step-1--build-docker-images)
4. [Step 2 — Configure Your TMDB API Key](#step-2--configure-your-tmdb-api-key)
5. [Step 3 — Deploy to Kubernetes (Ordered)](#step-3--deploy-to-kubernetes-ordered)
6. [Step 4 — Verify Deployment](#step-4--verify-deployment)
7. [Step 5 — Access the Application](#step-5--access-the-application)
8. [Demo Guide — Self-Healing](#demo-guide--self-healing)
9. [Demo Guide — Scaling Up and Down](#demo-guide--scaling-up-and-down)
10. [Demo Guide — Rollback](#demo-guide--rollback)
11. [CRUD Operations Reference](#crud-operations-reference)
12. [Kubernetes Objects Reference](#kubernetes-objects-reference)
13. [Troubleshooting](#troubleshooting)
14. [Group Narration Script](#group-narration-script)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│              Kubernetes Namespace: aninag         │
│                                                       │
│  ┌───────────────┐     ┌───────────────────────────┐ │
│  │   Frontend    │────▶│        Backend            │ │
│  │  Deployment   │     │      Deployment           │ │
│  │ (Nginx:80)    │     │    (FastAPI:8000)          │ │
│  │  2 replicas   │     │     2 replicas            │ │
│  └──────┬────────┘     └────────────┬──────────────┘ │
│         │ NodePort:30080             │                 │
│         │                    ┌──────▼──────────────┐  │
│         │                    │   postgres-service  │  │
│         │                    │    ClusterIP:5432   │  │
│         │                    └──────┬──────────────┘  │
│  NodePort:30800                     │                  │
│                             ┌───────▼───────────────┐ │
│                             │  StatefulSet: postgres │ │
│                             │  postgres-0 (1 pod)   │ │
│                             └───────────┬───────────┘ │
│                                         │              │
│                             ┌───────────▼───────────┐ │
│                             │   aninag-pvc      │ │
│                             │   hostpath · 5Gi      │ │
│                             └───────────────────────┘ │
└─────────────────────────────────────────────────────┘
         ↕ ConfigMap: aninag-config
         ↕ Secret:    aninag-secret
```

**Data Flow:**
1. Browser → `http://localhost:30080` → Nginx (Frontend Service)
2. Frontend JS → `http://localhost:30800` → FastAPI (Backend Service)
3. FastAPI → PostgreSQL (ClusterIP, internal) — reads/writes `movies` table
4. FastAPI → TMDB API (external) — for movie search only

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Docker Desktop | 4.x+ | Enable Kubernetes in Settings → Kubernetes |
| kubectl | 1.28+ | Bundled with Docker Desktop |
| TMDB Account | — | Free at [themoviedb.org](https://www.themoviedb.org/) |

**Enable Kubernetes in Docker Desktop:**
1. Open Docker Desktop → Settings (gear icon)
2. Click **Kubernetes** in the left sidebar
3. Check **Enable Kubernetes**
4. Click **Apply & Restart** — wait for the green Kubernetes indicator

**Verify cluster is ready:**
```bash
kubectl cluster-info
kubectl get nodes
# Expected: docker-desktop   Ready   ...
```

---

## Step 1 — Build Docker Images

Docker Desktop's Kubernetes shares the same Docker daemon, so images built with `docker build` are immediately available to pods with `imagePullPolicy: Never`.

```bash
# From the project root directory

# Build the backend image
docker build -t aninag-backend:latest ./backend

# Build the frontend image
docker build -t aninag-frontend:latest ./frontend

# Confirm images exist
docker images | grep aninag
```

Expected output:
```
aninag-frontend   latest   ...   ...MB
aninag-backend    latest   ...   ...MB
```

---

## Step 2 — Configure Your TMDB API Key

The TMDB API key is stored in a Kubernetes Secret (base64-encoded).

**Get your key:**
1. Log in at [themoviedb.org](https://www.themoviedb.org/)
2. Go to Settings → API → Create → Developer
3. Copy your **API Key (v3 auth)**

**Encode your key:**
```bash
echo -n 'YOUR_ACTUAL_TMDB_API_KEY' | base64
```

**Edit `k8s/02-secret.yaml`:**
Replace the `TMDB_API_KEY` value with your encoded key:
```yaml
data:
  POSTGRES_PASSWORD: Y2luZWNpcmNsZV9zZWNyZXQ=   # leave as-is
  TMDB_API_KEY: <paste_your_base64_encoded_key_here>
```

> ⚠️ Never commit real API keys to version control. Add `02-secret.yaml` to `.gitignore` if pushing to a public repo.

---

## Step 3 — Deploy to Kubernetes (Ordered)

Apply manifests in numerical order. Order matters — the Namespace must exist before any namespaced resources, and the database must start before the backend.

```bash
# 1. Create the namespace first
kubectl apply -f k8s/00-namespace.yaml

# 2. Apply configuration (ConfigMap and Secret)
kubectl apply -f k8s/01-configmap.yaml
kubectl apply -f k8s/02-secret.yaml

# 3. Create the PersistentVolumeClaim (storage for PostgreSQL)
kubectl apply -f k8s/03-pvc.yaml

# 4. Deploy PostgreSQL (StatefulSet) and its internal Service
kubectl apply -f k8s/04-postgres-statefulset.yaml
kubectl apply -f k8s/05-postgres-service.yaml

# Wait for PostgreSQL to be ready before deploying backend
kubectl wait --for=condition=ready pod -l app=postgres -n aninag --timeout=120s

# 5. Deploy backend and its Service
kubectl apply -f k8s/06-backend-deployment.yaml
kubectl apply -f k8s/07-backend-service.yaml

# 6. Deploy frontend and its Service
kubectl apply -f k8s/08-frontend-deployment.yaml
kubectl apply -f k8s/09-frontend-service.yaml
```

**One-liner (apply all at once — only after first successful ordered deploy):**
```bash
kubectl apply -f k8s/
```

---

## Step 4 — Verify Deployment

```bash
# Watch all pods come up (Ctrl+C when all are Running)
kubectl get pods -n aninag -w

# Expected final state:
# NAME                        READY   STATUS    RESTARTS
# backend-xxxx-xxxx           1/1     Running   0
# backend-xxxx-yyyy           1/1     Running   0
# frontend-xxxx-xxxx          1/1     Running   0
# frontend-xxxx-yyyy          1/1     Running   0
# postgres-0                  1/1     Running   0

# Check PVC is Bound
kubectl get pvc -n aninag
# Expected: aninag-pvc   Bound   ...   5Gi

# Check Services
kubectl get svc -n aninag

# Check ConfigMap and Secret exist
kubectl get configmap aninag-config -n aninag
kubectl get secret aninag-secret -n aninag
```

---

## Step 5 — Access the Application

| Service | URL |
|---------|-----|
| **Aninag UI** | http://localhost:30080 |
| **Backend API** | http://localhost:30800 |
| **API Health Check** | http://localhost:30800/health |
| **API Docs (Swagger)** | http://localhost:30800/docs |

---

## Demo Guide — Self-Healing

Kubernetes automatically restarts pods that crash or are deleted. This demonstrates that the cluster maintains the declared `replicas` count.

```bash
# Step 1: Note the current frontend pod names
kubectl get pods -n aninag -l app=frontend

# Step 2: Delete one frontend pod (simulates a crash)
kubectl delete pod <frontend-pod-name> -n aninag

# Step 3: Watch Kubernetes immediately create a replacement
kubectl get pods -n aninag -w

# The app at http://localhost:30080 remains accessible throughout
# because the second replica handles all traffic during replacement.

# Bonus — delete the database pod to test PVC persistence:
kubectl delete pod postgres-0 -n aninag

# Watch StatefulSet recreate it (~20 seconds)
kubectl get pods -n aninag -w -l app=postgres

# Open http://localhost:30080 — all your logged movies are still there!
# This proves the PVC persisted data through the pod lifecycle.
```

---

## Demo Guide — Scaling Up and Down

```bash
# Scale backend UP to 4 replicas
kubectl scale deployment backend --replicas=4 -n aninag

# Verify 4 backend pods are running
kubectl get pods -n aninag -l app=backend

# Scale backend DOWN to 1 replica
kubectl scale deployment backend --replicas=1 -n aninag

# Verify scale-down
kubectl get pods -n aninag -l app=backend

# Scale frontend UP to 3 replicas
kubectl scale deployment frontend --replicas=3 -n aninag

# Return to original replica count
kubectl scale deployment frontend --replicas=2 -n aninag
```

> The app continues to function at all replica counts. The Service load-balances across all available pods automatically.

---

## Demo Guide — Rollback

```bash
# Step 1: Check current rollout history
kubectl rollout history deployment/backend -n aninag

# Step 2: Simulate a bad deploy by patching the image tag to a non-existent version
kubectl set image deployment/backend backend=aninag-backend:v2-broken -n aninag

# Step 3: Watch pods fail (ImagePullBackOff / ErrImagePull)
kubectl get pods -n aninag -l app=backend -w

# Step 4: Roll back to the previous working revision
kubectl rollout undo deployment/backend -n aninag

# Step 5: Confirm rollback succeeded
kubectl rollout status deployment/backend -n aninag
kubectl get pods -n aninag -l app=backend
# All pods should return to Running status
```

---

## CRUD Operations Reference

All operations are accessible through the Aninag UI. For direct API testing:

```bash
# READ — List all logged movies
curl http://localhost:30800/movies

# SEARCH — Search TMDB (requires valid TMDB_API_KEY in Secret)
curl "http://localhost:30800/search?q=inception"

# CREATE — Log a movie manually
curl -X POST http://localhost:30800/movies \
  -H "Content-Type: application/json" \
  -d '{
    "tmdb_id": 27205,
    "title": "Inception",
    "year": "2010",
    "tmdb_rating": "8.4",
    "status": "Watched",
    "user_rating": 10,
    "notes": "Mind-bending masterpiece."
  }'

# UPDATE — Edit a movie (replace 1 with the actual id)
curl -X PUT http://localhost:30800/movies/1 \
  -H "Content-Type: application/json" \
  -d '{"user_rating": 9.5, "status": "Rewatching", "notes": "Even better the second time."}'

# DELETE — Remove a movie log
curl -X DELETE http://localhost:30800/movies/1
```

---

## Kubernetes Objects Reference

| Object | Name | Purpose |
|--------|------|---------|
| Namespace | `aninag` | Isolates all project resources |
| ConfigMap | `aninag-config` | Non-sensitive config (DB name, host, port) |
| Secret | `aninag-secret` | Sensitive values (DB password, TMDB key) |
| PersistentVolumeClaim | `aninag-pvc` | 5Gi storage bound to PostgreSQL pod |
| StatefulSet | `postgres` | Stable network identity + ordered DB pod management |
| Deployment | `backend` | Stateless FastAPI pods, rolling updates |
| Deployment | `frontend` | Stateless Nginx pods, rolling updates |
| Service (ClusterIP) | `postgres-service` | Internal DB access for backend only |
| Service (NodePort) | `backend-service` | Exposes API on `localhost:30800` |
| Service (NodePort) | `frontend-service` | Exposes UI on `localhost:30080` |

---

## Troubleshooting

**Pods stuck in `Pending`:**
```bash
kubectl describe pod <pod-name> -n aninag
# Look for Events section — usually a scheduling or image issue
```

**Backend CrashLoopBackOff:**
```bash
kubectl logs <backend-pod-name> -n aninag
# Common cause: DB not ready yet. Wait 30s and retry, or check postgres-0 status.
```

**PVC stuck in `Pending`:**
```bash
kubectl get storageclass
# Ensure 'hostpath' StorageClass exists. If not, Docker Desktop Kubernetes may not be enabled.
```

**TMDB search returns 503:**
- Your `TMDB_API_KEY` Secret value is missing or incorrectly base64-encoded.
- Verify: `kubectl get secret aninag-secret -n aninag -o jsonpath='{.data.TMDB_API_KEY}' | base64 --decode`

**Reset everything:**
```bash
kubectl delete namespace aninag
# Wait 30 seconds, then re-apply all manifests from Step 3.
```

---

## Group Narration Script

> **Duration:** ~7 minutes  
> **Presenters:** Member A (Frontend/UI), Member B (Backend/API), Member C (Kubernetes/DevOps)  
> **Setup:** Browser open at `http://localhost:30080`. Terminal open with `kubectl get pods -n aninag -w` running in a split pane.

---

### 🎤 Member A — Frontend & User Experience

*[Screen: Aninag UI fully loaded in browser]*

"Good [morning/afternoon], everyone. I'm going to walk you through Aninag — a cinematic ledger built as our WPH-01-LAB final project.

What you're looking at is a Frutiger Aero-inspired interface — a design language from the early 2010s characterized by natural landscapes, soft light, and a sense of digital optimism. You can see the animated sky background with drifting clouds and layered hills, and every card on screen uses CSS `backdrop-filter` to achieve that signature glassmorphism look — frosted, luminous, and layered.

*[Point to hero column]*

On the left, we have the user greeting section with Lauren's name — styled in a Playfair Display serif font for that editorial, personal feel. Below it is the Ledger Accuracy ring — an SVG circle with an animated `stroke-dashoffset` that reflects the percentage of logged films that have been rated. Right now it shows 100%, because every logged film has a rating.

*[Point to K8s widget]*

Below that is the Kubernetes Cloud status widget — it displays the live state of our three workloads: the frontend pod, the backend pod, and the postgres-0 StatefulSet pod. And below that, we have the PVC status showing `aninag-pvc` is Bound with 5 gigabytes — that's our persistent storage.

*[Demonstrate search]*

Let me show you the CRUD flow. I'll type 'Dune' into the search bar and hit Search. This sends a request to our backend, which proxies it to the TMDB API in real time. You can see the results populate with poster images, release years, and TMDB ratings. I'll click the Log button on 'Dune: Part Two.'

*[Movie appears in ledger]*

Instantly, it appears in the ledger below — that's our **Create** operation. Now I'll click Edit, give it a 9 out of 10, set the status to Rewatching, and add a note. Save Changes — and the card updates live. That's our **Update** operation. Finally, I'll hit Remove on a test entry — gone. **Delete** complete. The **Read** happens automatically every time the page loads, pulling all entries from PostgreSQL."

---

### 🎤 Member B — Backend API & Database

*[Screen: Switch to Swagger UI at `http://localhost:30800/docs`]*

"Thanks. Now let me pull back the curtain on what's powering all of that.

Our backend is built with **FastAPI** in Python — a modern async web framework that auto-generates this interactive Swagger documentation you're looking at. Every endpoint Lauren demonstrated maps directly to a REST route here.

`GET /movies` reads all rows from our PostgreSQL `movies` table, ordered newest-first. `POST /movies` inserts a new row — and it includes duplicate protection: if you try to log the same TMDB movie twice, it returns a 409 Conflict. `PUT /movies/{id}` performs a partial update — only the fields you send are changed, so a user can update just their rating without touching their notes. `DELETE /movies/{id}` removes the row. And `GET /search` is our TMDB proxy — it takes the user's query, forwards it to TMDB's API with our key, and streams the results back to the frontend. Our key never touches the browser.

*[Show /health endpoint]*

We also have a `/health` endpoint right here — this is what Kubernetes calls every few seconds to confirm the backend is alive. If it stops responding, K8s automatically restarts the pod.

The database layer uses **SQLAlchemy** for schema definition and **databases** for async queries — meaning the backend never blocks waiting for PostgreSQL. On startup, the application automatically runs `metadata.create_all()`, which creates the `movies` table if it doesn't already exist — no manual migration scripts needed.

All sensitive configuration — the database password and the TMDB key — are never hardcoded. They're injected as environment variables from Kubernetes Secrets at runtime."

---

### 🎤 Member C — Kubernetes Infrastructure

*[Screen: Terminal with kubectl commands]*

"And I'll close us out by showing you the infrastructure layer that holds everything together.

Our entire application runs inside a dedicated **Namespace** called `aninag`. This is Kubernetes best practice — it isolates our resources from anything else running on the cluster.

*[Run: `kubectl get all -n aninag`]*

You can see all our objects here. Two **Deployments** — one for the frontend and one for the backend — each running two replicas for redundancy. One **StatefulSet** for PostgreSQL — we specifically chose a StatefulSet over a Deployment because it provides a stable network identity and guaranteed ordered startup, which databases require.

Three **Services** connect everything. The postgres Service is ClusterIP — internal only, the database is never exposed outside the cluster. The backend and frontend Services are NodePort — they map internal ports to `localhost:30800` and `localhost:30080` respectively, which is how we access the app from our browser.

*[Run: `kubectl get pvc -n aninag`]*

This is the most important piece for data persistence: our **PersistentVolumeClaim**. It's Bound, 5 gigabytes, backed by Docker Desktop's hostpath provisioner. Let me prove it works.

*[Delete postgres-0 pod]*

I'm deleting the postgres pod right now. Watch the terminal — the StatefulSet controller immediately notices one pod is missing and schedules a replacement. While we wait — and this takes about 20 seconds — our frontend is still up at localhost:30080. Now let me refresh the app.

*[Refresh browser — data still present]*

Every single movie log is still there. The PersistentVolumeClaim survived the pod deletion because the data lives on the host filesystem, not inside the container. That is the entire point of PVCs.

Let me also quickly show self-healing — I'll delete a backend pod.

*[Delete backend pod]*

Kubernetes detects the missing pod and the ReplicaSet controller brings a new one online. The app never went down because the second backend replica handled all requests during the restart. This is zero-downtime self-healing.

And finally, rollback. If a bad image gets deployed:

*[kubectl rollout undo deployment/backend -n aninag]*

Kubernetes rolls back to the previous ReplicaSet instantly. No manual intervention. No data loss.

To summarize: Aninag demonstrates all five required Kubernetes primitives — ConfigMap, Secret, PersistentVolumeClaim, StatefulSet, and Services — in a real, working CRUD application. Thank you."

---

*[All three members]*

"We're happy to take any questions."

---

## Project Team

| Role | Responsibility |
|------|---------------|
| Member A | Frontend (HTML/CSS/JS, Nginx, UI/UX) |
| Member B | Backend (FastAPI, PostgreSQL, TMDB Proxy) |
| Member C | Kubernetes (Manifests, DevOps, Demo) |

**Course:** WPH-01-LAB · Final Project  
**Cluster:** Docker Desktop (localhost)  
**Data Source:** [The Movie Database (TMDB)](https://www.themoviedb.org/)

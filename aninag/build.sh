#!/usr/bin/env bash
# build.sh — Build both Docker images for Aninag
# Run this BEFORE applying any kubectl manifests.
set -e

echo "🎬 Aninag — Docker Image Builder"
echo "======================================"

echo ""
echo "📦 Building backend image (aninag-backend:latest)..."
docker build -t aninag-backend:latest ./backend
echo "✅ Backend image built."

echo ""
echo "📦 Building frontend image (aninag-frontend:latest)..."
docker build -t aninag-frontend:latest ./frontend
echo "✅ Frontend image built."

echo ""
echo "🐳 Available Aninag images:"
docker images | grep aninag

echo ""
echo "✨ Done! Run the following to deploy:"
echo "   kubectl apply -f k8s/00-namespace.yaml"
echo "   kubectl apply -f k8s/01-configmap.yaml"
echo "   kubectl apply -f k8s/02-secret.yaml"
echo "   kubectl apply -f k8s/03-pvc.yaml"
echo "   kubectl apply -f k8s/04-postgres-statefulset.yaml"
echo "   kubectl apply -f k8s/05-postgres-service.yaml"
echo "   kubectl wait --for=condition=ready pod -l app=postgres -n aninag --timeout=120s"
echo "   kubectl apply -f k8s/06-backend-deployment.yaml"
echo "   kubectl apply -f k8s/07-backend-service.yaml"
echo "   kubectl apply -f k8s/08-frontend-deployment.yaml"
echo "   kubectl apply -f k8s/09-frontend-service.yaml"
echo ""
echo "   Then open: http://localhost:30080"

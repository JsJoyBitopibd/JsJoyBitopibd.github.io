---
title: "Node.js app from Docker image to Kubernetes on AWS EC2"
summary: "A Node.js app packaged as a non-root Docker image, pushed to Docker Hub, and run as 2 replicas with probes and limits on a kubeadm cluster on AWS EC2."
kind: course-lab
origin: "Ostad Mastering DevOps · Modules 12 & 14"
role: "Solo: design, build, document"
period: "Oct–Nov 2026"
date: 2026-11-01
stack: [Docker, Docker Hub, Kubernetes, kubeadm, containerd, Flannel, AWS EC2, Node.js, Express]
highlights:
  - "Wrote a production Dockerfile: node:22-alpine, npm ci --omit=dev, a non-root user and a HEALTHCHECK on /api."
  - "Published the image to Docker Hub with v1 and latest tags."
  - "Built a single-node kubeadm cluster on EC2 with containerd and Flannel."
  - "Deployed 2 replicas to a production namespace with readiness and liveness probes, CPU and memory requests and limits, and a non-root security context."
  - "Exposed the app through a NodePort Service on port 30080."
  - "Verified pod-to-pod DNS by Service name and self-healing: a deleted pod was replaced automatically."
metrics:
  - { value: "2", label: "replicas with probes and limits" }
  - { value: "30080", label: "NodePort" }
  - { value: "≈82 kB", label: "Docker build context" }
  - { value: "2 → 3", label: "replicas, one command" }
links:
  repo: https://github.com/JsJoyBitopibd/Module-3-deployment
  image: https://hub.docker.com/r/joyantasarkerjoy/module-3-deployment
cover: ../../assets/projects/docker-kubernetes-nodejs-deployment/cover.png
coverAlt: "Flow diagram: the GitHub fork is cloned, built into the image module3-app:v1 and tested locally, then pushed to Docker Hub and GitHub; the EC2 node running single-node Kubernetes v1.37 pulls the image and runs a 2-pod Deployment with a NodePort Service that any browser reaches on port 30080."
gallery:
  - { src: ../../assets/projects/docker-kubernetes-nodejs-deployment/cluster-components.png, alt: "Diagram of the single-node cluster: control-plane pods (kube-apiserver on port 6443, etcd, kube-scheduler, kube-controller-manager) and node services (kubelet, containerd 2.4, kube-proxy, Flannel) all running on the same EC2 instance.", caption: "Everything that runs on the one EC2 node." }
featured: false
order: 7
draft: false
---

## The problem

Modules 12 and 14 of Ostad's Mastering DevOps program (Batch 13) covered the path every containerized service follows: package the app as an image, publish it to a registry, and run it on Kubernetes so that it stays up without anyone watching it. I did both modules in my own AWS account, building the cluster from scratch with kubeadm instead of using a managed service.

The app is a small Node.js/Express server by roy35-909 with two routes: an HTML page at `/` and a JSON response at `/api`. The Dockerfile, `.dockerignore`, Kubernetes manifests and cluster are my work.

## What I built

- **The image.** `node:22-alpine`, production dependencies only (`npm ci --omit=dev`), source files owned by and run as the non-root `node` user, and a Docker `HEALTHCHECK` that calls `/api` every 30 seconds. The `.dockerignore` keeps `node_modules`, `.git`, tests, docs and secrets out, so the build context is about 82 kB.
- **The registry.** I tested the container locally, then tagged and pushed it to Docker Hub as `v1` and `latest`.
- **The cluster.** A single-node kubeadm cluster on an EC2 instance with containerd (CRI enabled, systemd cgroups) and Flannel for the pod network. I used a c7i-flex.large because t3.medium was not available on my AWS Free plan.
- **The workload.** A `production` namespace, a Deployment with 2 replicas, and a NodePort Service that maps port 80 to the container's port 5000 and exposes it on node port 30080.

## How it works

The Deployment defines how much each pod may use and when it is ready for traffic:

```yaml
resources:
  requests:              # minimum the Pod is guaranteed
    cpu: 100m
    memory: 64Mi
  limits:                # maximum the Pod may use
    cpu: 250m
    memory: 128Mi
readinessProbe:          # "is it ready to receive traffic?"
  httpGet:
    path: /api
    port: 5000
  initialDelaySeconds: 5
  periodSeconds: 10
```

A liveness probe on the same path restarts a pod that stops answering, and the pod's security context enforces a non-root user and blocks privilege escalation.

A request from a browser reaches the node on port 30080, which is open in the security group. kube-proxy forwards it to the Service, and the Service picks one of the two ready pods by label.

## What I proved

- **The app is reachable** from a browser and with `curl` on the node port.
- **Pods find each other by name.** A pod can call the Service by its DNS name, and CoreDNS plus kube-proxy route it to a healthy pod, with no pod IP written anywhere.
- **Self-healing.** I deleted one of the two pods. The Deployment created a replacement straight away and the app kept serving from the other pod.
- **Scaling.** One `kubectl scale` command took the Deployment from 2 to 3 replicas, and all three pods were Running and ready.

The Module 12 version of this work, with its own image and cluster scripts, is in [CICD-OSTAD](https://github.com/JsJoyBitopibd/CICD-OSTAD).

## What I learned

- Building the cluster with kubeadm showed me what a managed service hides: the container runtime settings, the CNI plugin, and the control-plane pods.
- Readiness and liveness are different questions. Readiness decides traffic; liveness decides restarts.
- A small image starts with a good `.dockerignore`, and a safe one runs as a non-root user both in the Dockerfile and in the pod spec.

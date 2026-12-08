---
title: "GitOps CI/CD for a 3-tier app on Kubernetes with a SonarQube quality gate"
summary: "A git push is tested, scanned by SonarQube, published and deployed by Argo CD to Kubernetes on AWS in about 5 minutes. A failed quality gate ships nothing."
kind: capstone
origin: "Ostad Mastering DevOps · Capstone"
role: "Solo: design, build, document"
period: "Nov–Dec 2026"
date: 2026-12-01
stack: [Kubernetes, kubeadm, Argo CD, GitHub Actions, SonarQube, Docker, Kustomize, Django, React, PostgreSQL, Redis, AWS EC2]
highlights:
  - "Moved a Django, React, PostgreSQL and Redis app from Docker Compose to a single-node kubeadm cluster on AWS EC2, with PostgreSQL and Redis as StatefulSets on persistent volumes."
  - "Wrote a 5-job GitHub Actions pipeline: backend tests, frontend build, SonarQube scan with a Quality Gate, image build and push, and a commit of the new tag to a separate GitOps repo."
  - "Argo CD auto-syncs the GitOps repo with prune and self-heal, so CI holds no cluster credentials and never runs kubectl."
  - "Proved the gate: CI run #6 put back a hard-coded database password default, SonarQube failed it, and no image was published."
  - "Rolled back with a git revert in the GitOps repo; Argo CD restored the previous version without a rebuild, and PostgreSQL and Redis were not restarted."
  - "Measured about 5 minutes from git push to new pods running."
metrics:
  - { value: "≈5 min", label: "git push to running pods" }
  - { value: "5", label: "CI jobs per commit" }
  - { value: "≈90%", label: "backend coverage (9 tests)" }
  - { value: "Run #6", label: "bad commit blocked by the gate" }
links:
  repo: https://github.com/JsJoyBitopibd/3-tire-app
  gitops: https://github.com/JsJoyBitopibd/result-app-gitops
  image: https://hub.docker.com/r/joyantasarkerjoy/result-backend
cover: ../../assets/projects/gitops-kubernetes-cicd-capstone/cover.png
coverAlt: "Timeline of one release on 6 December 2026: the push at about 13:05, CI run #3 taking 2 min 49 s, Argo CD noticing the bot's GitOps commit, and new pods starting at 13:10."
gallery:
  - { src: ../../assets/projects/gitops-kubernetes-cicd-capstone/big-picture.png, alt: "Architecture diagram: a developer pushes to the app repo; GitHub Actions scans the code with SonarQube, pushes images to Docker Hub and commits a new tag to the GitOps repo; Argo CD on the EC2 Kubernetes node pulls the repo every 60 seconds and syncs the frontend, backend, postgres-0 and redis-0 pods.", caption: "The whole system: CI only changes Git, and Argo CD changes the cluster." }
  - { src: ../../assets/projects/gitops-kubernetes-cicd-capstone/ci-jobs.png, alt: "CI job graph: test-backend and test-frontend run in parallel, then the SonarQube scan waits for the Quality Gate, then build-push tags the images with the commit, then update-gitops commits the tag as github-actions[bot].", caption: "Five jobs. A failed job stops everything after it." }
  - { src: ../../assets/projects/gitops-kubernetes-cicd-capstone/argocd-loop.png, alt: "Diagram of the Argo CD loop: every 60 seconds it compares the desired state in Git with the live cluster; if they match it does nothing, if they differ it applies what Git says. A table explains auto-sync, self-heal and prune.", caption: "Auto-sync deploys new commits, self-heal undoes manual changes, prune removes deleted resources." }
  - { src: ../../assets/projects/gitops-kubernetes-cicd-capstone/gate-fail-run.png, alt: "GitHub Actions screenshot of CI run #6 for commit 9d69718: both test jobs passed, the SonarQube scan and Quality Gate job failed after 42 seconds, and the build and GitOps jobs were skipped.", caption: "Run #6: the gate stopped the release." }
  - { src: ../../assets/projects/gitops-kubernetes-cicd-capstone/failed-gate.png, alt: "Diagram of the failed-gate path: commit 9d69718 passes both test jobs, SonarQube fails it with security rating C for a hard-coded credential, build-push and update-gitops are skipped, Docker Hub has no tag for it, and the cluster keeps the last good image.", caption: "No image tag, no GitOps commit, nothing for Argo CD to sync." }
  - { src: ../../assets/projects/gitops-kubernetes-cicd-capstone/rollback.png, alt: "Rollback diagram: GitOps commit 87f3e42 set the v2 image tag and Argo CD deployed it; a git revert created commit 4eb70cb with the previous tag, and Argo CD synced back by reusing the old ReplicaSets.", caption: "A rollback is a git revert in the GitOps repo." }
featured: true
order: 1
draft: false
---

## The problem

The capstone of Ostad's Mastering DevOps program (Batch 13) asked for a delivery path where a `git push` reaches running Kubernetes pods with no manual step, but only after tests and a code-quality check pass, and with a tested way back when a release goes wrong. I built it in my own AWS account.

The app is a Result Portal: students look up results by ID, and teachers upload results as CSV. It has a Django REST backend, a React (Vite) frontend served by nginx, PostgreSQL 16, and a Redis 7 cache in front of the lookups. The application code is a fork of roy35-909/3-tire-app. The containers, manifests, pipeline and GitOps setup are my work.

## What I built

- **Docker Compose first**, to run all four tiers on one machine and check that they talk to each other.
- **A single-node kubeadm cluster** on EC2 with Flannel networking and local-path storage.
- **PostgreSQL and Redis as StatefulSets** with headless Services and PersistentVolumeClaims.
- **A backend Deployment** with an init container that runs migrations before the app starts, and a readiness probe on `/api/health/` that checks both PostgreSQL and Redis. Settings live in ConfigMaps. Passwords and the Django secret key live in a Kubernetes Secret created from a git-ignored file, never in Git.
- **Self-hosted SonarQube** with a custom Quality Gate that fails when the Security or Reliability rating of the overall code is worse than A.
- **Two repos:** the app repo with the CI pipeline, and a GitOps repo with the manifests and the Kustomize image tags that Argo CD watches.

## How it works

On every push to `main`, the backend tests (9 tests, about 90% coverage, against real PostgreSQL and Redis service containers) and the frontend build run in parallel. The SonarQube job scans both and waits for the gate. If it passes, CI builds both images, tags them with the first 7 characters of the commit, pushes them to Docker Hub, and runs `kustomize edit set image` in the GitOps repo as `github-actions[bot]`.

Argo CD checks the GitOps repo every 60 seconds and applies whatever it says:

```yaml
syncPolicy:
  automated:
    prune: true      # delete resources that were removed from Git
    selfHeal: true   # undo manual changes made directly in the cluster
  syncOptions:
    - CreateNamespace=true
```

CI has no cluster credentials. The only way to change what runs is a commit in the GitOps repo.

## What I proved

- **End to end.** I changed the page heading to "v2" and pushed. CI run #3 took 2 min 49 s, Argo CD synced the bot's commit about two minutes later, and the new pods were running about 5 minutes after the push.
- **The gate blocks bad code.** The first run on the original upstream code failed the gate on two findings: `COPY . .` in both Dockerfiles and a hard-coded default database password in `settings.py`. I fixed both. To prove the gate on demand later, I first added two hard-coded passwords in a new file. SonarQube flagged neither, so both builds shipped (harmlessly, since nothing imported the file). The third try put the original password default back in `settings.py`. Run #6 failed at the gate, the build and GitOps jobs were skipped, Docker Hub has no tag for that commit, and the cluster stayed on the last good version.
- **Rollback.** I reverted the GitOps commit. Argo CD synced the previous tag about a minute after the push, reused the old ReplicaSets, and rebuilt nothing. PostgreSQL and Redis were not restarted.
- **Persistence.** I deleted the `postgres-0` and `redis-0` pods. The new pods mounted the same volumes, and the 9 uploaded result rows and a Redis test key were still there.

## What I learned

- A gate only blocks what its rules detect. Test it with a change you know it must catch.
- Pull-based deployment keeps cluster credentials out of CI entirely.
- With auto-sync on, Argo CD blocks its own Rollback button, because Git decides what runs. The rollback has to happen in Git.

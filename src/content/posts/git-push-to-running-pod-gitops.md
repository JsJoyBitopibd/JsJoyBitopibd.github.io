---
title: "From git push to a running pod: GitHub Actions, a SonarQube Quality Gate and Argo CD"
description: "How my capstone pipeline takes a commit to running Kubernetes pods in about five minutes, and why the SonarQube Quality Gate passed twice before it blocked a build."
pubDate: 2026-12-06
tags: ["gitops", "argo-cd", "kubernetes", "github-actions", "sonarqube", "kustomize"]
cover: "../../assets/projects/gitops-kubernetes-cicd-capstone/cover.png"
coverAlt: "Timeline for 6 December 2026: push of commit 0c47712, CI run #3 taking 2 min 49 s, the bot commit at 13:08:05, then Argo CD syncing new pods at 13:10:18, about five minutes end to end."
relatedProject: "gitops-kubernetes-cicd-capstone"
draft: false
---

For the capstone of my Mastering DevOps course (Batch 13), I had to run a three-tier app on Kubernetes with a full CI/CD and GitOps flow. The app has a React frontend served by nginx, a Django REST backend, PostgreSQL and Redis. I set myself one rule: a `git push` to `main` must reach the running cluster with no manual step, and the CI system must never hold cluster credentials.

The cluster was a single-node kubeadm install on one EC2 instance, with SonarQube running next to it in Docker Compose. Here is the whole system:

![Architecture: a developer pushes to the app repo on GitHub, GitHub Actions scans with SonarQube, pushes images to DockerHub and commits a new tag to the GitOps repo; Argo CD inside Kubernetes pulls the GitOps repo every 60 seconds and syncs the frontend, backend, postgres-0 and redis-0 in namespace result-app.](../../assets/projects/gitops-kubernetes-cicd-capstone/big-picture.png)

Below I cover each piece, one real deployment on 6 December 2026, and the part that surprised me most: a Quality Gate that let two "insecure" commits through before it failed a build.

## Five jobs, one direction

The pipeline is one workflow file, `.github/workflows/ci.yml`, with five jobs. Pushes that only change `*.md`, `docs/` or `sonarqube/` don't start it.

![CI job graph: test-backend and test-frontend run in parallel, then sonarqube scans and waits for the Quality Gate, then build-push tags images with the first 7 characters of the commit, then update-gitops runs kustomize edit set image and pushes as github-actions bot. A failed job stops everything after it.](../../assets/projects/gitops-kubernetes-cicd-capstone/ci-jobs.png)

- **test-backend** runs the Django system check, fails if a migration is missing, and runs 9 tests with coverage against real PostgreSQL and Redis service containers.
- **test-frontend** runs `npm ci` and builds the production bundle.
- **sonarqube** scans the backend and the frontend and waits for the Quality Gate.
- **build-push** builds both images and tags them with the first 7 characters of the commit, so every pod points back to one exact commit.
- **update-gitops** writes that tag into the GitOps repo.

Each job `needs` the one before it, so a failure anywhere skips everything after it. The flag that turns SonarQube into a real blocker is in the scan step:

```yaml
- name: Scan backend and wait for the Quality Gate
  uses: SonarSource/sonarqube-scan-action@v8
  with:
    projectBaseDir: backend
    args: >
      -Dsonar.qualitygate.wait=true
      -Dsonar.qualitygate.timeout=300
  env:
    SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
    SONAR_HOST_URL: ${{ secrets.SONAR_HOST_URL }}
```

`sonar.qualitygate.wait=true` makes the scanner wait for the verdict and fail the job when the gate fails. My gate, "Result App Gate", fails when the Security or Reliability rating of the overall code is worse than A.

## Why a second repo for deployment

The Kubernetes manifests live in a separate repo, `result-app-gitops`, which Argo CD watches. CI's last job only commits a new image tag there. Three reasons for the split:

1. **CI has no cluster access.** There is no kubeconfig in GitHub secrets and no `kubectl` anywhere in the workflow. The token CI uses is a fine-grained GitHub token with Contents read/write on the GitOps repo only.
2. **The deploy history is a Git log.** Every version that ever ran is a commit with an author and a time.
3. **Rollback is a revert.**

The one thing not in Git is the Kubernetes Secret, which I created by hand from a git-ignored env file.

## How CI bumps the image tag

The GitOps repo uses Kustomize. `kustomization.yaml` lists the manifests and, at the bottom, the image tags:

```yaml
resources:
- namespace.yaml
- configmap.yaml
- postgres.yaml
- redis.yaml
- backend.yaml
- frontend.yaml
images:
- name: joyantasarkerjoy/result-backend
  newTag: b32e97b
- name: joyantasarkerjoy/result-frontend
  newTag: b32e97b
```

The `update-gitops` job checks out that repo and lets Kustomize edit the file instead of using `sed`:

```bash
# in gitops/apps/result-app
kustomize edit set image "${DOCKERHUB_USERNAME}/result-backend:${TAG}"
kustomize edit set image "${DOCKERHUB_USERNAME}/result-frontend:${TAG}"

# in gitops/
if git diff --quiet; then
  echo "Image tags already set to ${TAG}; nothing to commit."
  exit 0
fi
git commit -am "ci: deploy result-app images ${TAG} (from ${GITHUB_REPOSITORY}@${GITHUB_SHA::7})"
git push
```

The `git diff --quiet` guard makes a re-run harmless. Kustomize also sets the tag on every container that uses the image, including the backend's `migrate` init container, so the `v1.0.0` written in `backend.yaml` is only a starting value.

Two small things bit me here. `kustomize edit` re-indents the YAML it rewrites, which gave me unexpected extra diff lines; once the file is in Kustomize's own format, a tag bump is a clean +2 −2 diff. And a DockerHub user name stored as a GitHub secret gets masked in the logs, image names included, so I moved the public user name into `env:` in `ci.yml`.

## How Argo CD applies it

The Argo CD Application is the last `kubectl apply` I ran by hand:

```yaml
spec:
  source:
    repoURL: https://github.com/JsJoyBitopibd/result-app-gitops.git
    targetRevision: main
    path: apps/result-app
  destination:
    server: https://kubernetes.default.svc
    namespace: result-app
  syncPolicy:
    automated:
      prune: true      # delete resources that were removed from Git
      selfHeal: true   # undo manual changes made directly in the cluster
    syncOptions:
      - CreateNamespace=true
```

![Argo CD loop: Git holds the desired state and the cluster holds the live state; Argo CD compares them every 60 seconds. If they match it reports Synced; if they differ it reports OutOfSync and applies what Git says. A new commit triggers auto-sync, a manual change is undone by self-heal, and a file removed from Git is deleted by prune.](../../assets/projects/gitops-kubernetes-cicd-capstone/argocd-loop.png)

I set `timeout.reconciliation: 60s` in `argocd-cm`, so Argo CD checks the repo every 60 seconds plus a small random delay. `automated` deploys a new commit without anyone clicking Sync, `selfHeal` undoes a manual `kubectl` change, and `prune` deletes a resource whose file was removed from Git.

Kubernetes then does a rolling update. The backend only gets traffic once its readiness check on `/api/health/` can reach both PostgreSQL and Redis, so old pods stop only after the new ones are ready.

## One real deploy, minute by minute

On 6 December 2026 I changed the page heading to "Result Portal v2" and pushed commit `0c47712`. All times are Dhaka time:

| Time | What happened |
|---|---|
| ~13:05:16 | Push of `0c47712` starts CI run #3 |
| 13:08:05 | Run #3 finishes in 2 min 49 s; the bot commits `87f3e42` to the GitOps repo |
| 13:10:18 | Argo CD syncs `87f3e42`; the new pods start |

About five minutes from push to running pods. Most of it was CI; the two minutes between the bot commit and the sync were the 60-second poll plus its random delay.

## The Quality Gate that passed twice

The gate had already proven itself once: run #1 on the original upstream code failed on two issues, `docker:S6470` (`COPY . .` in a Dockerfile) and `python:S2068` (a hard-coded default database password in `settings.py`). I fixed both before run #2 went green.

For the demo, I wanted to show the gate blocking a bad commit on purpose. It took three tries:

- **Run #4:** I added a new file with `db_password = "<literal>"`. The gate **passed**. Images were published, the bot bumped the GitOps repo, and Argo CD deployed it (harmless, since nothing imports that file). SonarQube showed 0 issues even though the file had been scanned.
- **Run #5:** I guessed the rule matched only the whole word `password`, so I used `password = "<literal>"` plus a `"PASSWORD": "<literal>"` dictionary entry. The gate **passed again**. My theory was wrong.
- **Run #6:** I put back the exact line that run #1 had flagged:

```python
# settings.py today: no default, the password must come from the environment
"PASSWORD": os.getenv("POSTGRES_PASSWORD"),

# the upstream line that run #1 flagged, re-added for run #6
"PASSWORD": os.getenv("POSTGRES_PASSWORD", "<default-password>"),
```

That one failed as intended, after 1 min 12 s. Tests passed, the scanner exited with code 3, the Security rating dropped to C with one issue, "Credentials should not be hard-coded", and both later jobs were skipped.

![Failed gate path for commit 9d69718: test-backend and test-frontend pass, sonarqube fails with Security rating C and scanner exit code 3, build-push and update-gitops are skipped, DockerHub has no 9d69718 tag, the GitOps repo is unchanged and the cluster keeps the last good image d548cca.](../../assets/projects/gitops-kubernetes-cicd-capstone/failed-gate.png)

DockerHub has no `9d69718` tag, and Argo CD's history has no entry for that run. I still don't have a confirmed reason why the rule ignored my first two attempts. What I do know: a green gate only means its rules found nothing, so test your gate with a change you already know it catches. Afterwards, one commit (`b32e97b`) reverted all three demo commits, and run #7 went green in 2 min 15 s.

## Rolling back with git revert

To roll back v2, I reverted the bot's commit in the GitOps repo:

```bash
cd result-app-gitops
git pull
git log --oneline -3          # find the commit that deployed the bad version
git revert --no-edit HEAD
git push
```

![Rollback by git revert: commit bd74763 had newTag e082712, bot commit 87f3e42 set newTag 0c47712 and Argo CD deployed v2 at 13:10:18; revert commit 4eb70cb set newTag back to e082712 and Argo CD synced it at 13:28:14, reusing the old ReplicaSets.](../../assets/projects/gitops-kubernetes-cicd-capstone/rollback.png)

Revert commit `4eb70cb` set `newTag` back to `e082712`. Argo CD synced it at 13:28:14, about a minute after the push, and scaled the v2 ReplicaSet to 0. PostgreSQL and Redis were not restarted, and nothing was rebuilt because the old images were still on DockerHub. The Rollback button in the Argo CD UI refuses to run while auto-sync is on, which is what you want: Git decides what runs.

## Takeaways

- Keep CI out of the cluster. CI writes to Git; Argo CD pulls from Git.
- `sonar.qualitygate.wait=true` is what makes a failed gate stop the pipeline.
- Test your Quality Gate with a change it must catch. A passing gate only means its rules found nothing.
- Roll back with `git revert` in the GitOps repo; the history keeps both the bad deploy and its undo.

The full project, with the repos and evidence, is at [/projects/gitops-kubernetes-cicd-capstone/](/projects/gitops-kubernetes-cicd-capstone/).

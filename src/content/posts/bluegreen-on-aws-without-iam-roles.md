---
title: "Blue/Green deployments on AWS Auto Scaling without IAM roles"
description: "No CodeDeploy, no SSM, no access keys: how GitHub Releases, a systemd timer and a second target group gave me Blue/Green deploys and a one-second rollback."
pubDate: 2026-09-28
tags: ["aws", "auto-scaling", "blue-green", "github-actions", "systemd", "ci-cd"]
cover: "../../assets/projects/aws-autoscaling-bluegreen-cicd/cicd-pipeline.png"
coverAlt: "Role-free CI/CD diagram: GitHub Actions tests, packages and publishes a GitHub Release; blue and green Auto Scaling Groups each pull their own release track over HTTPS; the ALB listener decides which target group gets traffic."
relatedProject: "aws-autoscaling-bluegreen-cicd"
draft: false
---

At Bitopi Group I needed to ship a small Node.js backend to an Auto Scaling fleet behind an Application Load Balancer, with automatic deploys and a Blue/Green release path. The usual AWS answer is CodePipeline, CodeBuild and CodeDeploy. The account I was working in could not create IAM roles, and all three need one.

This post shows how I built the same stages without a single IAM role, instance profile or access key. I also wrote it up as my Module 9 assignment for the Mastering DevOps course.

## The starting point

![Architecture of the three-tier Auto Scaling setup: internet users reach an internet-facing Application Load Balancer through the Internet Gateway; the ALB forwards HTTP 3000 to a target group with a GET /health check; an Auto Scaling Group (min 2, desired 2, max 4) runs Node.js backend instances in public subnets in two Availability Zones; the drawing shows the database tier as RDS MySQL with a Multi-AZ standby in private subnets.](../../assets/projects/aws-autoscaling-bluegreen-cicd/cover.png)

A request goes from the browser to the ALB `bitopi-alb` on port 80, then to the target group `bitopi-app-tg` (HTTP 3000, health check `GET /health`), then to an instance in the Auto Scaling Group `bitopi-app-asg`, and from there to MySQL on port 3306. The diagram shows the production target, RDS Multi-AZ; this account couldn't create RDS resources either, so the database ran as MariaDB on a small EC2 instance.

The `/health` route is shallow on purpose. It proves the process is alive and doesn't touch the database, so a short database problem can't make the ALB mark the whole fleet unhealthy.

## Why the usual tools were out

CodePipeline, CodeBuild and CodeDeploy each need an IAM service role. CodeDeploy also needs an instance profile on the launch template, which needs `iam:PassRole`. No existing roles were available to pick. SSM was not allowed either, so there was no Run Command or Session Manager.

Pushing a deploy into AWS from outside needs credentials, so I turned it around: every server pulls.

| Stage | AWS-native tool | What I used instead |
|---|---|---|
| Source | CodePipeline source | GitHub repo, branch `main` |
| Build and test | CodeBuild | GitHub Actions |
| Artifact | S3 bucket | GitHub Release asset `bitopi-app.zip` |
| Deploy | CodeDeploy agent | `deploy.sh` run by a systemd timer |
| Blue/Green | CodeDeploy Blue/Green | Second target group and ASG, ALB listener switch |

## The pipeline publishes a release

A push to `main` that touches `app/` runs one GitHub Actions job: check out, `npm install`, `npm test` (three tests against `/health`, `/version` and `/`), then zip `app.js`, `package.json`, a `VERSION` file and a `COMMIT` file into `bitopi-app.zip`. A failing test stops the run, so nothing is released. The last step publishes the zip as a GitHub Release tagged with the version from `package.json`:

```bash
PRE=""; [ "$TYPE" = "candidate" ] && PRE="--prerelease"
NOTES="Built from ${GITHUB_SHA} by GitHub Actions run #${GITHUB_RUN_NUMBER} (${TYPE})."
if gh release view "$TAG" >/dev/null 2>&1; then
  echo "Release $TAG exists - replacing its asset"
  gh release upload "$TAG" bitopi-app.zip --clobber
else
  gh release create "$TAG" bitopi-app.zip --title "$TAG" --notes "$NOTES" $PRE
fi
```

`release_type` is a manual input with two values. `stable` (the default, and what every push uses) becomes GitHub's "latest" release. `candidate` is published as a pre-release, which "latest" ignores. That one difference is what makes Blue/Green possible later.

## The deployer on every server

Version 2 of the launch template doesn't contain the app; its user data installs this deployer instead (core lines only):

```bash
if [ "$TRACK" = "latest" ]; then
  URL="https://github.com/$REPO/releases/latest/download/bitopi-app.zip"
else
  URL="https://github.com/$REPO/releases/download/$TRACK/bitopi-app.zip"
fi
TMP=$(mktemp -d)
if ! curl -fsSL --retry 3 -o "$TMP/app.zip" "$URL"; then
  echo "$(date -Is) [$TRACK] download failed: $URL"; rm -rf "$TMP"; exit 0
fi
unzip -q -o "$TMP/app.zip" -d "$TMP/app"
NEW=$(cat "$TMP/app/VERSION")
CUR=$(cat "$APP_DIR/VERSION" 2>/dev/null || echo "none")
if [ "$NEW" = "$CUR" ]; then rm -rf "$TMP"; exit 0; fi   # nothing to do
cp -r "$TMP/app/." "$APP_DIR/"            # .env is not in the zip, so it is preserved
cd "$APP_DIR" && npm install --omit=dev --no-audit --no-fund
systemctl restart bitopi-app
```

If GitHub can't be reached, it does nothing and tries again next time. If the zip's `VERSION` matches the running one, it exits. The `.env` file (instance ID, Availability Zone, environment color, database connection) is written by the user data and isn't part of the zip, so a deploy never overwrites configuration.

A systemd timer runs it:

```ini
[Unit]
Description=Check GitHub Releases for a new app version every 60 seconds
[Timer]
OnBootSec=45
OnUnitActiveSec=60
AccuracySec=5
[Install]
WantedBy=timers.target
```

The matching one-shot service reads `/opt/deploy/deploy.env`, which holds a single line: `DEPLOY_TRACK=latest`.

An instance refresh (rolling, 120 s warm-up) moved the running fleet onto the new template while the ALB kept serving. Then I tested a real release: I bumped `package.json` to 1.1.1 and pushed, with no action in the AWS console. One server's deploy log shows `[latest] deploying 1.1.0 -> 1.1.1` at 07:20:36 UTC and `deployed 1.1.1` with the commit hash one second later. The whole fleet was on 1.1.1 less than two minutes after `git push`.

## New instances deploy themselves at boot

The user data runs the deployer once before it enables the timer, so a new server has the app before the ALB's first health check.

To test it, I raised the ASG's desired capacity from 2 to 3. Within about three minutes the target group showed three healthy targets. A target can only be healthy if `GET /health` returns 200, so the app was installed and running, and nobody had deployed anything to it. It fetched v1.1.1 directly and skipped 1.1.0 entirely. Twelve requests in a row to `/version` through the ALB all returned 1.1.1.

The launch template only knows how to fetch the app, never which version. A scale-out at 3 a.m. and a self-healing replacement both come up on the right version.

## Blue/Green: a second target group and ASG

| | Blue | Green |
|---|---|---|
| Target group | `bitopi-app-tg` | `bitopi-app-tg-green` |
| Auto Scaling Group | `bitopi-app-asg` (min 2 / max 4) | `bitopi-app-asg-green` (min 1 / max 2) |
| Launch template | version 2 | version 3 |
| Release track | `DEPLOY_TRACK=latest` | `DEPLOY_TRACK=v1.2.0` (a pre-release) |

First, the blue ASG had to be **pinned to launch template version 2**, not *Latest*. Otherwise, creating version 3 for green would have made blue launch green servers. The template's default version also stayed at 2.

Second, **a new target group is not health-checked until a listener sends traffic to it**. Right after I created it, the green target showed as "Unused". To test green without exposing it to users, I added a test listener on HTTP 8080 that forwards to the green target group, plus an inbound TCP 8080 rule on the ALB's security group. Within a minute green was healthy, and port 8080 showed v1.2.0 GREEN with the database connected, while port 80 still served v1.1.1 BLUE.

The switch itself is one edit: the HTTP 80 listener's default action now forwards 100% to `bitopi-app-tg-green`. Production served v1.2.0 GREEN right away. Blue stayed running and untouched. A read-only Terraform audit of the stack confirmed `listener_forwards_to = "bitopi-app-tg-green"`.

## The mistake that proved the safeguard

Before the switch, I ran the candidate build on the `release/v1.2.0` branch but left `release_type` at its default, `stable`. GitHub published v1.2.0 as a normal release marked *Latest*. The blue fleet follows "latest", so every blue server quietly installed v1.2.0. The release page showed 2,710 downloads of the v1.2.0 zip, because every blue server downloads it once a minute.

The fix needed nothing in AWS. I edited v1.2.0 to be a pre-release, v1.1.1 became *Latest* again, and within a minute every blue deployer saw a different `VERSION` and rolled itself back to 1.1.1.

## Rollback in about one second

To measure the rollback, I ran a PowerShell loop that called `/version` through the ALB once a second and printed the time, version, color and instance ID, or `ERROR` if a request failed. Then I pointed the HTTP 80 listener back at `bitopi-app-tg`.

At 16:41:16 the last answer came from green (v1.2.0). At 16:41:17 the first answer came from blue (v1.1.1), and after that the responses alternated between the two blue instances. There was no `ERROR` line. Nothing was redeployed, because blue had never changed. That is the advantage over a rolling update, where a rollback means deploying the old version all over again.

## What this design costs you

It's not free of trade-offs:

- **The repo has to be public**, so servers can download releases without credentials.
- **Each server downloads the zip every minute**, even when nothing has changed. That is where the 2,710 downloads came from.
- **The database connection settings, including the password, sit in plain text in the launch template's user data.** That was acceptable only because the whole stack was short-lived and torn down afterwards. In production they belong in AWS Secrets Manager, and that needs an IAM role.
- **Blue and green share one database.** That works when a release has no schema change. A release with one needs a migration that both versions can live with.

The security side is the strong point. Every connection between AWS and the outside world in this pipeline is outbound from the servers over HTTPS on port 443, which the default security-group egress already allows. No IAM role, access key or extra inbound port is needed.

## Takeaways

- If you can't push into AWS, pull: a systemd timer and `curl` can do what a deploy agent does.
- Put the deployer in the launch template, so new instances fetch the current version at boot.
- Pin the blue ASG to a fixed launch template version, never *Latest*.
- Publish candidates as pre-releases. Otherwise "latest" ships them to production.
- Use a test listener to health-check and preview green before moving real traffic.
- Rolling back Blue/Green is a listener edit; it took effect between two one-second samples with zero failed requests.

The full project, with diagrams and evidence, is at [/projects/aws-autoscaling-bluegreen-cicd/](/projects/aws-autoscaling-bluegreen-cicd/).

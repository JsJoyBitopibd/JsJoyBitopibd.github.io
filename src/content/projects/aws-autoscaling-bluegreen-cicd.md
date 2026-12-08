---
title: "Auto Scaling 3-tier platform on AWS with pull-based CI/CD and Blue/Green releases"
summary: "An ALB and Auto Scaling fleet across two AZs, a CI/CD pipeline with no AWS credentials on the servers, and Blue/Green releases that roll back in about 1 s."
kind: work
origin: "Bitopi Group · documented as Ostad Module 9"
role: "Design, build, document"
period: "Sep 2026"
date: 2026-09-01
stack: [AWS EC2, Application Load Balancer, Auto Scaling, VPC, GitHub Actions, Node.js, MariaDB, systemd, Terraform]
highlights:
  - "Turned a single-server Node.js backend into an Application Load Balancer and an Auto Scaling Group (min 2, max 4) across two Availability Zones in ap-south-1 (Mumbai)."
  - "Tested self-healing: after I terminated a server, the Auto Scaling Group launched a replacement 2 seconds later while the other instance kept serving."
  - "CPU target tracking at 30% scaled the fleet from 2 to 4 instances under load and back to 2 afterwards."
  - "Built a CI/CD pipeline with no IAM roles or AWS credentials: GitHub Actions tests and publishes a release, and a systemd timer on every server pulls it within 60 seconds."
  - "New Auto Scaling instances install the current release on first boot, before their first health check."
  - "Ran a Blue/Green release with a second target group and Auto Scaling Group; switching the ALB listener back to blue took effect between two one-second samples with zero failed requests."
metrics:
  - { value: "< 2 min", label: "git push to the whole fleet" }
  - { value: "≈1 s", label: "Blue/Green rollback" }
  - { value: "2 → 4", label: "instances under CPU load" }
  - { value: "0", label: "failed requests in rollback" }
links:
  repo: https://github.com/JsJoyBitopibd/-AWS-Auto-Scaling-CI-CD-for-3-Tier-Application-Part-1-Auto-Scaling-for-3-Tier-Applications
cover: ../../assets/projects/aws-autoscaling-bluegreen-cicd/cover.png
coverAlt: "Architecture diagram: internet users reach an internet-facing Application Load Balancer, which forwards to backend EC2 instances in an Auto Scaling Group spread across two Availability Zones; the backends reach the MySQL tier on port 3306, drawn here as RDS with a Multi-AZ standby, the production design."
gallery:
  - { src: ../../assets/projects/aws-autoscaling-bluegreen-cicd/cicd-pipeline.png, alt: "CI/CD diagram in three columns: the developer pushes to GitHub; a GitHub Actions workflow checks out, installs, tests, packages and publishes a GitHub Release; blue and green Auto Scaling Groups each pull their own release track every 60 seconds, and the ALB listener decides which target group gets traffic.", caption: "Role-free pipeline, and Blue/Green by switching the ALB listener." }
featured: true
order: 2
draft: false
---

## The problem

A Node.js backend ran on one EC2 instance: one point of failure, and a manual step for every release. I made it highly available, self-healing and auto-scaling, then added a pipeline that ships each change to the whole fleet, including servers that do not exist yet. I also wrote it up as my Module 9 assignment for Ostad's Mastering DevOps program.

The AWS account had hard limits: no IAM role creation, no SSM, and no RDS. CodePipeline, CodeBuild and CodeDeploy all need service roles, so the design had to work without them.

## What I built

- **Edge:** an internet-facing Application Load Balancer with one node in each of two public subnets.
- **Application tier:** an Auto Scaling Group of t3.micro Amazon Linux 2023 servers running an Express app on port 3000, built from a Launch Template.
- **Data tier:** MySQL (MariaDB) on its own EC2 instance, set up entirely by user data, because RDS was not available. The diagram shows RDS Multi-AZ as the production target.
- **Firewalls chained by reference:** the ALB accepts port 80 from the internet, the backend accepts port 3000 only from the ALB's security group, and the database accepts port 3306 only from the backend's security group.
- **Two layers of health checks:** the target group calls `GET /health` every 15 seconds, and the Auto Scaling Group uses those ELB results with a 300-second grace period, so a hung app is replaced, not only a dead VM.

## How it works

A push to `main` that touches the app starts a GitHub Actions workflow: install, run the tests, zip the app with a `VERSION` and a `COMMIT` file, and publish a GitHub Release tagged with the version from `package.json`. A failing test stops the release.

The Launch Template's user data installs a deployer and a systemd timer that runs it every 60 seconds. The core of `deploy.sh`:

```bash
TRACK="${DEPLOY_TRACK:-latest}"                       # "latest" or a tag such as v1.2.0
URL=".../releases/latest/download/bitopi-app.zip"     # or .../releases/download/$TRACK/bitopi-app.zip
curl -fsSL -o app.zip "$URL" || exit 0                # can't reach GitHub? do nothing, try again in 60 s
unzip -q -o app.zip -d tmp
NEW=$(cat tmp/VERSION); CUR=$(cat /opt/app/VERSION || echo none)
[ "$NEW" = "$CUR" ] && exit 0                         # already running this version → nothing to do
cp -r tmp/. /opt/app/ && cd /opt/app && npm install --omit=dev
systemctl restart bitopi-app
```

Servers only reach out to GitHub over HTTPS, so no credentials are stored anywhere. The same script runs at first boot, so servers created by scale-out or self-healing come up on the current release.

For **Blue/Green**, stable releases are GitHub's "latest" and go to the blue fleet. A candidate is published as a pre-release, and only a green Auto Scaling Group pinned to that tag (Launch Template v3) installs it. I tested green on a separate listener, moved production to green, then switched back.

I also used **Terraform** twice: a read-only audit that reports every hand-built resource as PRESENT or MISSING, and a cleanup config that imports the stack and destroys it in a safe order.

## Results

- **Self-healing and scaling:** a replacement launched 2 seconds after a server was terminated, with no downtime, and CPU load took the group from 2 to 4 instances and back.
- **Deploys:** release v1.1.1 reached each server one second after its timer fired, and the whole fleet in under two minutes from `git push`.
- **New instances:** I raised desired capacity from 2 to 3. The new server installed v1.1.1 directly, and 12 requests in a row to `/version` returned 1.1.1.
- **Rollback:** green to blue between two one-second samples, zero failed requests, nothing redeployed.

## What I learned

- Pin the blue Auto Scaling Group to a fixed Launch Template version. On "Latest", creating green's v3 would have made blue launch green servers.
- Publish candidates as pre-releases. Once a candidate went out as a normal release by mistake, and the blue fleet installed it within a minute, exactly as the pipeline is designed to. Marking it as a pre-release made every blue server roll itself back.
- `terraform output` prints saved state without contacting AWS, so check that `apply` succeeded first.

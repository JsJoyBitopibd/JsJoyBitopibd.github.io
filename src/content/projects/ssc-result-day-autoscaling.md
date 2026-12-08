---
title: "SSC result day: auto scaling Nginx behind an ALB for a 10:00 AM traffic spike"
summary: "Private Nginx servers behind an ALB across 2 AZs, pre-warmed at 09:45 and scaled 2 → 10 on request count for the 10:00 AM SSC exam result rush."
kind: course-lab
origin: "Ostad Mastering DevOps · Module 7"
role: "Solo: design, build, document"
period: "Aug 2026"
date: 2026-08-01
stack: [AWS VPC, EC2, Application Load Balancer, Auto Scaling, CloudWatch, NAT Gateway, Nginx, Amazon Linux 2023]
highlights:
  - "Ran t3.micro Nginx servers in private subnets across 2 Availability Zones in ap-southeast-1 (Singapore), behind an internet-facing Application Load Balancer."
  - "No SSH and no key pair: every server configures itself through user data and reaches the internet only outbound, through a NAT Gateway."
  - "Target tracking on ALB request count per target (30 per instance) scales the group between 2 and 10 instances."
  - "A scheduled action raises desired capacity to 6 at 09:45, so the extra servers are in service before results go live at 10:00."
  - "A load test from three parallel curl loops scaled the group from 2 to 10 instances, and it returned to 2 after the load stopped."
  - "A stopped instance was marked unhealthy within about 30 seconds and replaced by the Auto Scaling Group without any manual step."
metrics:
  - { value: "2 → 10", label: "instances under load test" }
  - { value: "09:45", label: "scheduled pre-warm to 6" }
  - { value: "≈30 s", label: "to drop a failed instance" }
  - { value: "2 AZs", label: "private subnets, no public IPs" }
cover: ../../assets/projects/ssc-result-day-autoscaling/cover.png
coverAlt: "Architecture diagram for SSC Result 2026: students reach an internet-facing ALB in two public subnets; an Auto Scaling Group (min 2, desired 2, max 10) runs t3.micro Nginx servers in private subnets across two Availability Zones, with outbound access only through a NAT Gateway. Side panels list the scaling strategy, the layered security and the 10:00 AM spike plan."
featured: false
order: 9
draft: false
---

## The problem

The scenario: SSC exam results are published at exactly 10:00 AM, and in the minutes after that, millions of students, parents and schools open the result site at once. A few hours later, traffic falls back to almost nothing. A fixed-size setup loses either way: sized for the peak, it sits idle most of the year; sized for the average, it fails at the one moment everyone needs it.

Module 7 of Ostad's Mastering DevOps program (Batch 13) asked for infrastructure that handles this spike. I built it in my own AWS account with core services only, under two account limits: no IAM role creation and no SSM. With no way to log in to the servers, everything had to be automated at boot and debugged from the console.

## What I built

- **Network:** a VPC with two public and two private subnets across ap-southeast-1a and ap-southeast-1b, an Internet Gateway, and a NAT Gateway for outbound-only traffic from the private subnets.
- **Servers:** a launch template for t3.micro Amazon Linux 2023 instances with no key pair and no public IP. User data installs Nginx and writes a result page that shows the instance ID, Availability Zone and private address, so load balancing is visible in the browser.
- **Load balancer:** an internet-facing ALB with nodes in both public subnets. The target group checks `/` every 10 seconds, with healthy and unhealthy thresholds of 2.
- **Firewalls:** the ALB's security group accepts port 80 from the internet; the servers' security group accepts port 80 only from the ALB's security group.
- **Auto Scaling Group:** min 2, desired 2, max 10 across both private subnets, with ELB health checks and a 300-second grace period so a booting server is not judged too early.

## How it works

The scaling plan uses one mechanism for each kind of uncertainty:

- **The known spike** gets a scheduled action: desired capacity 6 at 09:45 Asia/Dhaka. New servers need about 3 to 4 minutes to boot and pass their health checks, so the capacity is in service before 10:00.
- **The unknown overshoot** gets target tracking on ALB request count per target at 30, with a 120-second instance warm-up. CloudWatch scales out when the rate stays above 30 for 3 minutes and scales in only after it stays below 21 for 15 minutes. Adding capacity fast and removing it slowly prevents flapping.
- **Failures** are handled by health checks: the ALB stops routing to a failed server, and the Auto Scaling Group replaces it.

I removed the scheduled action after testing so it could not fire against a running bill.

## What I proved

I ran six tests against the ALB's DNS name. The page loaded through the ALB, refreshes alternated between servers in both zones, and both targets were healthy. When I stopped one instance, the target group marked it unhealthy within about 30 seconds, the site kept answering, and the Auto Scaling Group launched a replacement. For the load test, I ran a request loop in three Command Prompt windows on a local Windows machine:

```bat
for /L %i in (1,1,1000000) do @curl -s -o NUL http://<alb-dns-name>/
```

The alarm fired within 3 minutes and the group scaled out to its maximum of 10 instances across both zones. After I stopped the loops and the quiet period passed, it stepped back down to 2, one per zone.

## What I learned

Two real failures taught me the most, and I diagnosed both without logging in:

- **Every target unhealthy.** The instance system log in the console showed that cloud-init had skipped the user data. The `#!/bin/bash` line had been lost in a copy-paste, and without it the script never ran. A new launch template version fixed it.
- **"Private" servers with public IPs.** Only the servers in one zone had public addresses. The launch template and the Auto Scaling Group settings were identical for both zones, which left the subnet: auto-assign public IP had been turned on for one private subnet by mistake. When two identical zones behave differently, the bug is in whatever differs between them.

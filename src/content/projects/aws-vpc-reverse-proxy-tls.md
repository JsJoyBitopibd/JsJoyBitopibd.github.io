---
title: "Private app server behind an Nginx reverse proxy with HTTPS in a custom AWS VPC"
summary: "A custom VPC where an Nginx reverse proxy serves HTTPS from the public subnet, and the app server has no public IP, no SSH and deploys itself at boot."
kind: work
origin: "Bitopi Group · documented as Ostad Module 4"
role: "Design, build, document"
period: "Aug 2026"
date: 2026-08-01
stack: [AWS VPC, EC2, NAT Gateway, Nginx, Let's Encrypt, Certbot, Node.js, systemd, Ubuntu]
highlights:
  - "Built a custom VPC by hand: a public and a private subnet, an Internet Gateway, a NAT Gateway and a route table for each subnet."
  - "The app server sits in the private subnet with no public IP and no key pair; it reaches the internet only outbound, through the NAT Gateway."
  - "EC2 user data installs Node.js, clones the app and runs it as a systemd service on first boot, so nobody ever logs in to the server."
  - "Nginx on the public server proxies every request to the private app, whose security group accepts port 5000 only from the proxy's security group."
  - "Added HTTPS with a Let's Encrypt certificate from Certbot, with HTTP redirected to HTTPS."
metrics:
  - { value: "0", label: "public IPs on the app server" }
  - { value: "No SSH", label: "app server deploys itself" }
  - { value: "1 rule", label: "port 5000, from Nginx only" }
  - { value: "HTTPS", label: "Let's Encrypt via Certbot" }
cover: ../../assets/projects/aws-vpc-reverse-proxy-tls/cover.png
coverAlt: "Architecture diagram: a browser reaches the Nginx reverse proxy in the public subnet through the Internet Gateway on ports 80 and 443; Nginx forwards to the Node.js app on port 5000 in the private subnet, which has no public IP and reaches the internet only outbound through the NAT Gateway."
featured: false
order: 8
draft: false
---

## The problem

An application server with a public IP is an open target: every port, every service and every login method on it is one mistake away from the internet. I wanted the app server unreachable from outside, with a single hardened entry point in front of it that terminates HTTPS. I also wrote it up as my Module 4 assignment for Ostad's Mastering DevOps program.

The AWS account could not create or attach IAM roles, so Session Manager (SSM) was not an option for reaching a private server. Instead of opening SSH, I made the app server deploy itself.

## What I built

- **Network:** a custom VPC with one public and one private subnet, an Internet Gateway, and a NAT Gateway in the public subnet. The public route table sends internet traffic to the Internet Gateway; the private route table sends it to the NAT Gateway.
- **Proxy server:** an Ubuntu EC2 instance in the public subnet running Nginx as a reverse proxy. Its security group allows HTTP and HTTPS from anywhere and SSH for administration.
- **App server:** an Ubuntu EC2 instance in the private subnet with auto-assign public IP turned off and no key pair. Its security group has one inbound rule: TCP 5000, with the proxy's security group as the source.
- **HTTPS:** a free dynamic DNS name pointing at the proxy, and a Let's Encrypt certificate installed with Certbot's Nginx plugin, which also redirects HTTP to HTTPS.

The app is a small Node.js/Express server by roy35-909 that listens on port 5000.

## How it works

The app server's user data runs once, at first boot. It downloads everything through the NAT Gateway and starts the app as a service:

```bash
#!/bin/bash
exec > /var/log/app-deploy.log 2>&1
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
apt-get install -y nodejs git
git clone https://github.com/roy35-909/Module-3-deployment.git /opt/node-app
cd /opt/node-app
npm install --omit=dev
# ...then writes /etc/systemd/system/node-app.service (Restart=always, User=ubuntu)
systemctl daemon-reload
systemctl enable --now node-app
```

On the proxy, an Nginx `server` block forwards every request to the app server's private address on port 5000 and passes on the original host, client address and protocol in the `Host`, `X-Real-IP`, `X-Forwarded-For` and `X-Forwarded-Proto` headers.

## What I proved

- **The app deployed itself.** From the proxy, a request to the app server's private address on port 5000 returned the page and the JSON API. The install had no way to download anything except through the NAT Gateway, so this also proves the NAT route.
- **The proxy works.** From a laptop, the proxy's public address served the app page and `/api`.
- **The app server is unreachable from outside.** A direct request to its private address failed: it has no public IP, its subnet is not routable from the internet, and its security group only admits the proxy.
- **HTTPS works,** with a valid Let's Encrypt certificate and a padlock in the browser.

## What I learned

- Security groups that reference other security groups, not addresses, keep working when instances are replaced.
- User data runs only on first boot. If the bootstrap fails, for example because the NAT route is missing, the fix is to correct the network and launch a new instance.
- A server that nobody can log in to has to be fully automated, and that is a good thing: the user data is the documentation of how it was built.

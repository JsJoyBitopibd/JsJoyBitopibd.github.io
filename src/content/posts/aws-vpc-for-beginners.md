---
title: "AWS VPC for beginners: subnets, route tables, Internet and NAT gateways explained"
description: "A plain-language tour of an AWS VPC: CIDR, public and private subnets, route tables, gateways, security groups vs NACLs, and an Nginx reverse proxy with HTTPS."
pubDate: 2026-08-20
tags: ["aws", "vpc", "networking", "nginx", "beginners"]
cover: "../../assets/projects/aws-vpc-reverse-proxy-tls/cover.png"
coverAlt: "Diagram of a VPC with CIDR 10.0.0.0/16: an Nginx reverse proxy and a NAT Gateway in the public subnet, a Node.js app with no public IP in the private subnet, and route tables sending 0.0.0.0/0 to the Internet Gateway and to the NAT Gateway."
relatedProject: "aws-vpc-reverse-proxy-tls"
draft: false
---

When I started with AWS, the VPC was the part I understood least. EC2 made sense: it's a computer. But why did my instance have no internet access? What made a subnet "public"? Why could my laptop reach one server and not the other?

I ended up writing an internal guide for my team, using a company ERP as the running example. Later I built a small project on the same ideas: an Nginx reverse proxy in a public subnet in front of a Node.js app in a private subnet, with HTTPS from Let's Encrypt. This post condenses both into the explanation I wish I'd had on day one.

## What a VPC is

A VPC (Virtual Private Cloud) is your own isolated network inside AWS. I think of it as an office building on AWS's land. You decide how big the building is (the IP address range), how many rooms it has (subnets), and where the doors are (gateways). Nothing inside is reachable until you deliberately open a door.

Every account has a default VPC, but don't build anything real in it. Create your own, so you know exactly what every route and rule does.

## CIDR in two minutes

When you create a VPC, you give it a CIDR block, the range of private addresses it can use. The usual choice is `10.0.0.0/16`. The `/16` means the first 16 bits (`10.0`) are fixed and the other 16 can vary, which gives 65,536 addresses, from `10.0.0.0` to `10.0.255.255`. A `/24` gives 256. A VPC is normally a `/16`, carved into `/24` subnets.

The layout from my guide:

| Subnet | CIDR | Availability Zone | Type |
|---|---|---|---|
| Public-A | `10.0.1.0/24` | a | Public |
| Public-B | `10.0.2.0/24` | b | Public |
| Private-A | `10.0.11.0/24` | a | Private |
| Private-B | `10.0.12.0/24` | b | Private |

Why two of each? An Availability Zone (AZ) is a separate physical data center. If one has a problem, the other keeps serving. An Application Load Balancer and RDS both require subnets in at least two AZs. For a small single-server project, one public and one private subnet is enough; my reverse proxy build used exactly that.

## Public vs private is a routing decision

This is the key idea. There is no "public" checkbox on a subnet. **A subnet is public because its route table has a route to an Internet Gateway.** If there's no such route, it's private.

For public subnets, also turn on "Enable auto-assign public IPv4 address" in the subnet settings, so instances launched there get a public IP.

## Route tables: the signboards

A route table tells traffic leaving a subnet where to go. Every route table has a `local` route for the VPC's own CIDR, so traffic between subnets always stays inside the VPC. On top of that you add a default route, `0.0.0.0/0`, meaning "everything else":

```powershell
# Public route table: internet-bound traffic goes to the Internet Gateway
aws ec2 create-route --route-table-id $PubRt `
    --destination-cidr-block 0.0.0.0/0 --gateway-id $IgwId
aws ec2 associate-route-table --route-table-id $PubRt --subnet-id $PubA

# Private route table: internet-bound traffic goes to the NAT Gateway
aws ec2 create-route --route-table-id $PrivRt `
    --destination-cidr-block 0.0.0.0/0 --nat-gateway-id $NatId
aws ec2 associate-route-table --route-table-id $PrivRt --subnet-id $PrivA
```

The `associate-route-table` lines matter as much as the routes. A subnet you don't associate falls back to the VPC's main route table, which by default has only the `local` route.

## Internet Gateway: the front door

A new VPC is sealed: a building with no door. An Internet Gateway (IGW) connects it to the internet. You create one, attach it to the VPC, and then point the public route table at it. Without that route, the IGW alone does nothing.

## NAT Gateway: the one-way window

Private servers should never be reachable from the internet, but they still need to reach out sometimes: security patches, packages, Docker images. A NAT Gateway allows connections that start inside and blocks connections that start outside.

It sits in a **public** subnet (it needs the IGW itself) and has an Elastic IP. When a private server sends a request out, the NAT replaces the server's private address with its own public one and passes the reply back. The internet only ever sees the NAT's address.

Watch the cost. A NAT Gateway costs about $0.045 an hour (around $32 a month) even when idle, plus a charge per GB processed. For a lab, create it, test, and delete it the same day, and then release its Elastic IP.

In my reverse proxy build, the private instance installed Node.js, cloned the app and ran `npm install` at first boot, all through the NAT. That install was my proof that the NAT worked: the instance had no other way out.

## Security groups vs network ACLs

Both are firewalls, but they work differently.

**Security groups** are attached to resources (instances, load balancers, databases), not to subnets. They are **stateful**: if a connection is allowed in, its reply is allowed out automatically. They only have *allow* rules; anything not allowed is blocked. And a rule can name another security group as its source instead of an IP address.

**Network ACLs** are attached to subnets. They are **stateless**, so return traffic must be allowed separately. They have numbered *allow* and *deny* rules, evaluated in order, and the default network ACL allows everything. They're useful for coarse, subnet-wide blocks. Neither of my builds changed them; all the filtering was done with security groups, which is the right place for a beginner to start.

My reverse proxy build used two security groups that form a chain:

| Security group | Inbound port | Source |
|---|---|---|
| `nginx-sg` | 80, 443 | `0.0.0.0/0` |
| `nginx-sg` | 22 | Admin only |
| `app-sg` | 5000 | `nginx-sg` (the group, not an IP) |

Because `app-sg` names `nginx-sg` as its source, any proxy server in `nginx-sg` can reach the app, with no rule change when servers come and go. `app-sg` has no SSH rule at all. The private instance was launched without a key pair and nobody ever logs in to it.

## Putting it together: a reverse proxy in front of a private app

The request path is: browser → Internet Gateway → Nginx on a public-subnet instance → the app on port 5000 in the private subnet. The app instance has auto-assign public IP disabled, uses `app-sg`, and deploys itself from its user data at first boot:

```bash
#!/bin/bash
exec > /var/log/app-deploy.log 2>&1
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
apt-get install -y nodejs git
git clone <APP_REPO_URL> /opt/node-app
cd /opt/node-app && npm install --omit=dev
# ...then a systemd unit runs the app with PORT=5000 and Restart=always
```

On the public instance, I removed Nginx's default site (`/etc/nginx/sites-enabled/default`) and added one server block:

```nginx
server {
    listen 80 default_server;
    server_name _;

    location / {
        proxy_pass http://<APP_PRIVATE_IP>:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Then `sudo nginx -t` to check the syntax and `sudo systemctl reload nginx`. From my laptop, the proxy's public IP served the app page and its `/api` JSON. The app's private address timed out in the browser, for three reasons: private ranges aren't routable on the internet, the instance has no public IP, and `app-sg` only lets in `nginx-sg`.

## HTTPS with Let's Encrypt

Let's Encrypt issues certificates for domain names, not IP addresses, so I pointed a free DuckDNS name at the proxy's public IP. Then, on the proxy:

```bash
sudo sed -i 's/server_name _;/server_name <YOUR_DOMAIN>;/' /etc/nginx/conf.d/reverse-proxy.conf
sudo nginx -t && sudo systemctl reload nginx
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d <YOUR_DOMAIN> --redirect -m <YOUR_EMAIL> --agree-tos --no-eff-email
```

Certbot edits the Nginx config to add the certificate, and `--redirect` sends plain HTTP to HTTPS. If it fails, check three things: the DNS name points at the instance's current public IP, ports 80 and 443 are open in `nginx-sg`, and `server_name` is set to the domain.

## Common mistakes

These are the problems my guide and my project notes warn about:

- **Creating a security group in the default VPC.** Check the VPC dropdown every time.
- **No NAT route, or the private route table isn't associated.** The user data install fails quietly. User data only runs at first boot, so fix the route, then terminate and relaunch the instance.
- **"Timed out" vs "refused".** A timeout usually means a security group is blocking you. "Connection refused" means you got through but nothing is listening yet.
- **Nginx shows its welcome page.** The default site is still enabled.
- **502 Bad Gateway.** Wrong private IP in `proxy_pass`, or the app is down.
- **Setting RDS "Public access" to Yes.** It gives the database a public endpoint and defeats the point of private subnets. My guide calls it the most common security mistake on AWS.
- **SSH suddenly times out.** Your ISP changed your public IP, so the "My IP" rule no longer matches.
- **A broken `.pem` key on Windows.** In Windows PowerShell, `Out-File` writes UTF-16 by default, which corrupts a key saved from the AWS CLI; use `-Encoding ascii`. If `ssh` says "UNPROTECTED PRIVATE KEY FILE", fix the file permissions with `icacls`.
- **Leaving the NAT Gateway running.** Delete it, then release its Elastic IP; an unattached Elastic IP keeps billing. Delete what's inside the VPC first and the VPC itself last.

## Takeaways

- A VPC is your own network; you choose its CIDR, subnets and doors.
- "Public" means the subnet's route table points `0.0.0.0/0` at an Internet Gateway. Nothing else.
- A NAT Gateway lets private servers go out without letting anyone in, and it bills by the hour.
- Security groups are stateful and attach to resources; NACLs are stateless and attach to subnets.
- Chain security groups by reference, not by IP address.
- Put only the reverse proxy in the public subnet; keep the app private, with no public IP and no SSH.

The full project, with the architecture and test evidence, is at [/projects/aws-vpc-reverse-proxy-tls/](/projects/aws-vpc-reverse-proxy-tls/).

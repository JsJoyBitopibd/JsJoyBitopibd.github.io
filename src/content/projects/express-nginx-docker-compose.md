---
title: "Express.js behind an Nginx reverse proxy with Docker Compose"
summary: "An Express.js app containerized, published to Docker Hub with a versioned tag, and served only through an Nginx reverse proxy container with Docker Compose."
kind: work
origin: "Bitopi Group · documented as Ostad Module 10"
role: "Design, build, document"
period: "Sep 2026"
date: 2026-09-01
stack: [Docker, Docker Compose, Nginx, Node.js, Express, Docker Hub]
highlights:
  - "Wrote a Dockerfile on node:22-alpine that installs only production dependencies with npm ci --omit=dev and caches the install layer."
  - "Published the image to Docker Hub as joyantasarkerjoy/express-nginx-app with the version tag v1."
  - "Docker Compose runs two containers on a private bridge network; only Nginx publishes a port, and Express is reachable only inside the network."
  - "Nginx finds Express by its service name through Docker's DNS and resolves it at request time, so start-up order cannot break the proxy."
metrics:
  - { value: "2", label: "containers on one network" }
  - { value: "1", label: "published port (Nginx only)" }
  - { value: "v1", label: "versioned image tag" }
links:
  repo: https://github.com/JsJoyBitopibd/express-nginx-docker-compose
  image: https://hub.docker.com/r/joyantasarkerjoy/express-nginx-app
cover: ../../assets/projects/express-nginx-docker-compose/cover.png
coverAlt: "Diagram: the developer builds and pushes image v1 to Docker Hub; inside the Compose network app-network, the browser reaches the nginx-proxy container on localhost port 8088, which forwards to the express-app container on port 5000. Only the Nginx port is published."
featured: false
order: 10
draft: false
---

## The problem

Running an Express app directly on a public port exposes the app process itself to every request. I wanted the app container hidden behind an Nginx reverse proxy, with the whole stack started by one command. I also wrote it up as my Module 10 assignment for Ostad's Mastering DevOps program.

The app is a small Express.js server by roy35-909 with an HTML page at `/` and a JSON response at `/api`.

## What I built

- **Dockerfile:** `node:22-alpine`, dependency files copied first so the `npm ci --omit=dev` layer is cached, then the source.
- **Image:** published to Docker Hub as `joyantasarkerjoy/express-nginx-app:v1`.
- **Compose stack:** an `nginx:alpine` container with my config mounted read-only, and the app container, both on a bridge network called `app-network`. Express only `expose`s port 5000 inside the network; Nginx is the only container that publishes a port. Both restart unless stopped.

## How it works

Nginx reaches Express by its Compose service name, `app`. Because the target is set in a variable, Nginx looks the name up at request time instead of at start-up, which matters because Nginx starts before the app:

```nginx
location / {
    set $express_upstream http://app:5000;
    proxy_pass $express_upstream;
    proxy_set_header Host              $host;
    proxy_set_header X-Real-IP         $remote_addr;
    proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

The brief asked for port 8080. That port was already in use on the build machine, so the Compose file publishes 8088 instead, and moving back to 8080 is a one-line change in `docker-compose.yml`.

## What I learned

- Publishing only the proxy's port is the simplest network boundary in Compose: the app cannot be reached except through Nginx.
- Nginx resolves a fixed `proxy_pass` host once, at start-up. Using a variable with Docker's resolver makes it look the name up per request, so the proxy does not depend on start-up order.

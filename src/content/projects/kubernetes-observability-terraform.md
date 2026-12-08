---
title: "One-command Kubernetes cluster with metrics and logs, built with Terraform"
summary: "One terraform apply builds a 3-node kubeadm cluster on EC2 and installs Prometheus, Grafana, Loki and Alloy, with dashboards as code and test apps."
kind: course-lab
origin: "Ostad Mastering DevOps · Module 13"
role: "Solo: design, build, document"
period: "Oct 2026"
date: 2026-10-01
stack: [Terraform, AWS EC2, Kubernetes, kubeadm, Flannel, Helm, Prometheus, Alertmanager, Grafana, Loki, Grafana Alloy]
highlights:
  - "One terraform apply creates a security group and 3 EC2 instances and turns them into a kubeadm cluster with 1 control plane and 2 workers."
  - "Workers join with no copy-paste: the control plane publishes its join command on its private IP only, and each worker's user data fetches it and runs kubeadm join."
  - "Helm installs kube-prometheus-stack (Prometheus, Alertmanager, Grafana, node-exporter, kube-state-metrics), Loki and Grafana Alloy at pinned chart versions."
  - "Grafana Alloy runs on every node and ships container logs to Loki with namespace, pod, container and deployment labels."
  - "Three Grafana dashboards load from a ConfigMap and the Loki data source comes from Helm values, so a rebuilt cluster needs no clicking."
  - "Test apps in three namespaces, plus a pod that crashes on purpose, check that metrics and logs show what is really happening."
metrics:
  - { value: "1", label: "command for cluster + monitoring" }
  - { value: "3", label: "nodes Ready on the dashboard" }
  - { value: "20", label: "pods running, 0 failed" }
  - { value: "≈25 min", label: "full apply, monitoring included" }
cover: ../../assets/projects/kubernetes-observability-terraform/cover.png
coverAlt: "Grafana dashboard 'K8s System Metrics - Module 13' for cluster bitopi-k8s-lab: 3 nodes Ready, 6 namespaces, 20 running pods, 0 pending, 0 failed, 0 restarts in the last hour, and k8s-master, k8s-worker1 and k8s-worker2 all Ready."
featured: true
order: 3
draft: false
---

## The problem

Module 13 of Ostad's Mastering DevOps program (Batch 13) asked for a multi-node Kubernetes cluster with metrics and centralized logs, which I built in my own AWS account. By hand, that means SSH into three machines, copying a join token, installing several Helm charts, and clicking through data sources and dashboards. I wanted the whole lab to come up from one command and go away with another.

## What I built

A Terraform configuration (AWS provider 6.x) that creates:

- **A security group** that allows SSH and the NodePort range from a configurable list of addresses, and all traffic between members of the group for the API server, kubelet, etcd and Flannel.
- **Three t3.medium Ubuntu 24.04 instances** with 20 GiB gp3 disks and IMDSv2 required. Their user data has three parts: a header with values from Terraform, shared prerequisites (containerd, kubeadm, kubelet, kubectl), and a role script. The control plane runs `kubeadm init`, installs Flannel and Helm, and starts the join server. The workers wait for it and join.
- **A final step** that connects to the control plane over SSH, copies the monitoring folder, and runs one script that installs the whole stack.

## How it works

**The join handoff.** The control plane writes the output of `kubeadm token create --print-join-command` to a file and serves it with a small Python web server bound to its private IP only. That server stops by itself after 2 hours, and its port is not open to the internet. Each worker's user data does this:

```bash
for i in $(seq 1 120); do
  if curl -sf --max-time 5 "http://${MASTER_IP}:${JOIN_PORT}/join.sh" -o /root/join.sh; then
    echo "Got the join command from the master (attempt ${i})"
    break
  fi
  echo "Master not ready yet (attempt ${i}/120) - waiting 10 s"
  sleep 10
done
bash /root/join.sh
```

Terraform passes the control plane's private IP into each worker's user data, so the workers are created after it. The join keeps kubeadm's CA certificate hash check, and the token never goes into the Terraform state.

**The monitoring stack.** The install script sets up local-path storage, then:

- **kube-prometheus-stack** with 3 days of retention, a `cluster` label on every metric, and the control-plane targets (controller manager, scheduler, etcd, kube-proxy) turned on. I changed the kubeadm configuration so those components expose their metrics, otherwise Prometheus cannot scrape them.
- **Loki** in monolithic mode on a 5 GiB volume with 72 hours of log retention.
- **Grafana Alloy** as a DaemonSet, the supported replacement for Promtail. Each pod reads its own node's container logs and turns Kubernetes metadata into Loki labels.
- **Dashboards as code:** three JSON dashboards in a labelled ConfigMap that Grafana's sidecar loads, and the Loki data source defined in Helm values.
- **Test apps:** an order service with 2 pods, a notification service with two containers (to test the container filter), a payment service in a second namespace, a report service in a third namespace to show that new namespaces are picked up with no config change, and a crash-demo pod that logs an error and exits, so it lands in CrashLoopBackOff.

## Results

The dashboard in the cover shows the finished cluster: 3 of 3 nodes Ready, 6 namespaces, 20 running pods, 0 pending, 0 failed and 0 restarts in the last hour. The three dashboards cover system metrics (cluster, nodes, pods, namespaces, containers), application logs (log lines and errors per deployment, plus a filtered log view), and a combined metrics-and-logs view. A full apply takes about 25 minutes. If the monitoring step fails, the instances stay up, and running `terraform apply` again repeats only that step.

## What I learned

- Let Terraform carry values between machines, like the control plane's private IP, and keep secrets such as the join token out of its state.
- On kubeadm, the control-plane metrics are not reachable by default. The Prometheus targets stay down until the kubeadm configuration exposes them.
- Logs are only useful if you can filter them. Most of the Alloy configuration is relabeling: namespace, pod, container, node, deployment and app.

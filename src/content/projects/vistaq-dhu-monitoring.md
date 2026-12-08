---
title: "VistaQ: daily DHU quality monitoring for 120 garment production lines"
summary: "A quality system for 120 production lines in 3 factories: tablets record inspections, a web portal sets targets, and TV dashboards show live DHU."
kind: work
origin: "Bitopi Group"
role: "Build and deploy"
period: "2025 – 2026"
date: 2026-01-01
stack: [.NET Core Web API, SQL Server, Next.js, Flutter, Kotlin, Android TV]
highlights:
  - "Tracks daily DHU (defects per hundred units) for 120 production lines across 3 factories."
  - "Line staff record inspections (defects, rejects, rework and WIP) on a Flutter Android tablet app."
  - "Admins enter data and assign targets and tasks on a Next.js web portal."
  - "Kotlin Android TV dashboards on the factory floor show live line-wise DHU and production data."
  - "A .NET Core Web API serves all three clients from a 30-table SQL Server database covering styles, QC inspections, defect types, cutting output, production plans, lines and buyers."
metrics:
  - { value: "120", label: "production lines" }
  - { value: "3", label: "factories" }
  - { value: "30", label: "SQL Server tables" }
  - { value: "3", label: "clients: web, tablet, TV" }
cover: ../../assets/projects/vistaq-dhu-monitoring/cover.png
coverAlt: "Architecture diagram: the Next.js admin portal talks to the .NET Core Web API over REST, the API uses a 30-table SQL Server database, Flutter line tablets send inspections, and Kotlin Android TV floor dashboards show live DHU, across 120 production lines in 3 factories."
featured: false
order: 5
draft: false
---

## The problem

In garment manufacturing, production quality is tracked as DHU, defects per hundred units: the number of defects found, divided by the units inspected, times 100. A line with a rising DHU is producing more rework and rejects. For the number to be useful, it has to be recorded at the line during the day and be visible to the people who can act on it, not compiled into a report afterwards.

Bitopi Group runs 120 production lines across 3 factories. I built and deployed VistaQ, a daily DHU monitoring system that covers all of them. The code is private to the company, so this page describes what the system does and how it is put together.

## What I built

VistaQ has three clients, each for a different group of people, and one back end:

- **Admin web portal (Next.js).** Admins enter data and assign targets and tasks to the lines.
- **Inspection app (Flutter, Android tablets).** Line staff record their inspections where the work happens: defects, rejects, rework and work in progress (WIP).
- **Floor dashboards (Kotlin, Android TV).** Screens on the factory floor show live line-wise DHU and production data, so everyone on the floor sees the same numbers at the same time.
- **Back end (.NET Core Web API).** One API serves all three clients.
- **Database (SQL Server).** 30 tables covering styles, QC inspections, defect types, cutting output, production plans, lines and buyers.

## How it works

The data flows in one direction around the factory:

1. An admin enters data and assigns each line its targets and tasks on the web portal.
2. During the day, line staff record each inspection on a tablet: the defects found, rejects, rework and WIP. The app sends each record to the Web API, which writes it to SQL Server.
3. The TV dashboards read line-wise DHU and production data from the same API and show it on the floor.

Because all three clients use one API and one database, a defect recorded on a tablet is the same record that feeds the dashboard and the portal. There is no second copy to reconcile.

I built the system, the API, the database and the three client apps, and deployed it.

## What I learned

- One API for three very different clients (a browser, a tablet on the line, a TV on the wall) keeps the rules in one place, and each client only has to show what its users need.
- The numbers on the dashboard are only as good as what is entered at the line, so the inspection screen matters as much as the reports.
- A quality metric is most useful where the work happens. That is the reason for the TV dashboards on the floor.

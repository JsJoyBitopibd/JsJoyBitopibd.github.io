---
title: "BIS: a custom ERP for Bitopi Group, built and rolled out as team lead"
summary: "Led BIS, Bitopi's custom ERP (Next.js, .NET Core Web API, SQL Server), from requirements gathering to live deployment on the company's own servers."
kind: work
origin: "Bitopi Group"
role: "Team lead"
period: "Sep 2025 – Aug 2026"
date: 2026-08-01
stack: [Next.js, React, .NET Core Web API, SQL Server, Python, Flutter, REST APIs]
highlights:
  - "Led the full development cycle of BIS (Bitopi Information System), from requirements gathering to live deployment on private on-premise servers."
  - "Designed the SQL Server schemas and reporting queries for the ERP modules."
  - "Automated recurring data processing and data migration with Python."
  - "Two Flutter Android apps, Bimob and PPC, feed the ERP through REST APIs for factory operations and pre-production warehouse workflows across 3 warehouses."
  - "Coordinated the ERP rollout at Tarasima Apparels Ltd: stakeholder engagement, site visits and progress tracking."
metrics:
  - { value: "2", label: "Flutter apps feeding the ERP" }
  - { value: "3", label: "warehouses in the app workflows" }
cover: ../../assets/projects/bis-erp/cover.png
coverAlt: "Architecture diagram: staff use the Next.js/React BIS web app, which calls the .NET Core Web API over REST; the API uses SQL Server, Python jobs handle data processing and migration, and the Bimob and PPC Flutter apps at 3 warehouse sites connect through REST APIs, all on Bitopi's on-premise servers."
featured: false
order: 6
draft: false
---

## The problem

Bitopi Group, a ready-made garment group with more than 10,000 employees, wanted a custom ERP built for its own operations and hosted on its own servers. That meant a system the company owns end to end: requirements, data model, applications and deployment.

## What I built

I led BIS (Bitopi Information System) as team lead, from requirements gathering through to live deployment on private on-premise servers.

- **Stack:** a Next.js/React web front end, a .NET Core Web API, and SQL Server.
- **Data:** I designed the SQL Server schemas and the reporting queries for the ERP modules.
- **Automation:** I automated recurring data processing and data migration with Python.
- **Mobile:** two Flutter Android apps feed the ERP through REST APIs. Bimob and PPC cover factory operations and pre-production warehouse workflows across 3 warehouses.

The code is private to the company.

## The rollout

A working system is only half of an ERP project. I coordinated the BIS rollout at Tarasima Apparels Ltd: engaging the stakeholders, visiting the site, and tracking progress.

## What I learned

- Reporting queries are only as good as the data model under them, so the SQL Server schema design is the foundation of the ERP.
- Recurring data processing and migration should be scripts, not manual work. Automating them in Python made them repeatable.
- Leading the project meant owning both sides: the technical work with the team, and the stakeholder conversations, site visits and progress tracking with the people who would use the system.

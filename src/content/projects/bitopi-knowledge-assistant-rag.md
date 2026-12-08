---
title: "Bitopi Knowledge Assistant: a RAG chatbot over company PDFs and 17 databases"
summary: "A RAG assistant that answers staff questions from company PDFs and 17 SQL Server databases, cites a source for every answer, and ships behind a quality gate."
kind: work
origin: "Bitopi Group"
role: "Design, build, deploy"
period: "Sep 2026 – present"
date: 2026-12-01
stack: [Python, Streamlit, Google Gemini API, ChromaDB, BM25, bge-m3, ONNX, PyMuPDF, Tesseract OCR, SQL Server, LDAP, Docker Compose, pytest]
highlights:
  - "Answers questions from company PDFs and 17 SQL Server databases through guarded, read-only text-to-SQL, and cites the PDF and page, or the database, view and SQL, behind every answer."
  - "Hybrid search with ChromaDB vectors, BM25 keywords and bge-m3 embeddings; an int8 ONNX reranker is 2.7× faster (12.5 s → 4.6 s) with the same top result."
  - "475 automated pytest tests and a 62-case golden set scoring 90% correctness, 98% faithfulness and a 96% retrieval hit rate; an evaluation gate blocks any release that drops more than 5 points."
  - "14 releases in two weeks, from v1.0.0 on 22 Sep to v1.12.0 on 6 Oct 2026, with git tags, semantic versioning and a changelog."
  - "Active Directory (LDAPS) sign-in with a per-user data scope, a read-only database login, and a 34-case leak test with 0 leaks."
  - "Runs on the company's server as one Docker image driving a 4-service Docker Compose stack with memory limits, shared volumes and auto-restart."
metrics:
  - { value: "475", label: "automated pytest tests" }
  - { value: "90% / 98%", label: "correctness / faithfulness" }
  - { value: "0 of 34", label: "leak-test cases leaked" }
  - { value: "32 s → 0.1 s", label: "repeat answers with caching" }
cover: ../../assets/projects/bitopi-knowledge-assistant-rag/cover.png
coverAlt: "Architecture diagram: company PDFs (PyMuPDF, Tesseract OCR in English and Bangla) go through an ingest worker into ChromaDB and BM25; staff sign in with Active Directory and ask the Streamlit app, which retrieves chunks, runs read-only SQL on 17 SQL Server databases and calls the Google Gemini API; a nightly aggregates refresh and an hourly watcher complete the 4-service Docker Compose stack, above a release-gate summary."
featured: false
order: 4
draft: false
---

## The problem

At Bitopi Group, the answers staff need live in two places: company PDFs and 17 SQL Server databases. Without one place to ask, an answer depends on knowing which document or database holds it, and on writing the right query. I built an assistant that takes a question in plain language, answers from those sources, shows exactly where each answer came from, and says so when it does not know.

The code is private to the company, so this page covers the design and the measured results, not the source.

## What I built

- **Document search.** PyMuPDF extracts the text of the PDFs, and Tesseract OCR reads scanned pages in English and Bangla. Chunks are embedded with bge-m3 into ChromaDB, with a BM25 keyword index next to it. The two result lists are combined and reranked.
- **Database answers.** For questions about the databases, the model writes SQL that runs through a guarded, read-only path into the 17 databases. The database login is read-only, created from generated grant scripts that each have a matching rollback script. Heavy questions over a 4.2-million-row table read from copies that are pre-computed every night.
- **Answers with sources.** Every answer carries its source: the PDF and page, or the database, view and SQL statement. When nothing relevant is found, the assistant replies "System doesn't have the data." instead of guessing. The model is Google Gemini through its API, behind an interface that lets me swap the provider.
- **Access control.** Staff sign in with their Active Directory account over LDAPS, and each user only sees the data in their own scope.

## How it works

The assistant ships as one Docker image that runs a 4-service Docker Compose stack on the company's server:

- the Streamlit chat app,
- an ingest worker,
- a nightly refresh of the pre-computed aggregates,
- an hourly watcher.

Each service has a memory limit and restarts automatically, and the services share volumes. Ingest is idempotent: SHA-256 hashes detect which files changed, so only those are processed again. Safety stops refuse to run a mass deletion, and the scheduled tasks return exit codes that the scheduler can act on. Every LLM call, SQL statement and chat turn is logged. Secrets live only in a git-ignored `.env` file.

## Quality and releases

- **Tests:** 475 automated pytest tests.
- **Golden set:** 62 cases, scored at 90% correctness, 98% faithfulness and a 96% retrieval hit rate.
- **Release gate:** an evaluation run blocks any release whose quality drops by more than 5 points.
- **Leak test:** 34 cases, 0 leaks.
- **Release history:** 14 releases in two weeks, from v1.0.0 on 22 September to v1.12.0 on 6 October 2026, each with a git tag, a semantic version and a changelog entry.

## Results

- An int8 ONNX version of the reranker ran 2.7× faster, from 12.5 s to 4.6 s, and returned the same top result.
- Caching cut repeat answers from 32 s to 0.1 s.

## What I learned

- An answer that cites its source can be checked by the person reading it. That is why every answer carries one, and why "no data" is a valid reply.
- A golden set and an evaluation gate turn "the new version feels better" into a number that can stop a release.
- A chatbot with database access is a security boundary. I treated it like one: a read-only login, a data scope for each user, and a leak test.

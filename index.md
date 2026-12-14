---
layout: default
title: Michael Black - Computer Science ePortfolio
---

# Michael Black - Computer Science ePortfolio

* [Professional Self-Assessment](#professional-self-assessment)
* [Portfolio Overview](#portfolio-overview)
* [Code Review](code-review.md)
* [Software Design and Engineering](narratives/sde.md)
* [Algorithms and Data Structures](narratives/dsa.md)
* [Databases](narratives/databases.md)

---

## Professional Self-Assessment

Completing my computer science degree and building this ePortfolio has brought together practical software engineering habits, backend development, and cloud deployment into a clear view of how I want to grow in the field. Rather than treating coding as isolated exercises, I have focused on building working software from the ground up, checking my mental models along the way, and keeping code organized so it can be maintained and expanded. My goal is to position myself for software engineering and backend/full-stack roles where reliability, clear structure, and careful problem-solving matter.

In team and collaborative environments, I value clear communication, self-documenting, readable code structure, and structured feedback loops that surface design issues early. Throughout my capstone and coursework, I incorporated instructor code reviews and milestone feedback directly into my technical roadmap—such as securing instructor approval to execute the Databases enhancement first before building Algorithms and Data Structures and Software Design and Engineering on top of that foundation, tightening AWS security group scoping, and expanding automated test verification after milestone reviews. Maintaining modular Flask Blueprints, granular commit histories across dedicated milestone repositories, and clear setup and architectural documentation allows teammates, reviewers, and stakeholders to inspect design trade-offs, trace changes, and contribute without guesswork.

My approach to data structures and algorithms centers on picking structures that match how data is actually accessed and updated, while weighing trade-offs like memory use against speed or database load. Through my coursework and hands-on development on projects like Mall Escape, I have applied algorithmic thinking to game loops, state transitions, lookups by key or ID, and automated tests that verify expected behavior and edge cases.

In software design and engineering and databases, I focus on separating responsibilities cleanly, keeping state predictable, and storing persistent data reliably. Across my studies and projects, I have worked with modular application layout, relational models, schema updates, data seeding, and environment-driven configuration, while learning how application code, sessions, and database storage work together in deployed environments.

Security is part of every layer of an application rather than an afterthought. Through my coursework and hands-on builds, I have practiced thinking about how inputs, authentication flows, session state, configuration secrets, and network boundaries can be exposed or misused, and applying defensive checks and proper configuration to protect user data and system resources.

---

## Portfolio Overview

- **Live Deployed Application:** [Play Mall Escape Live](http://18.224.108.0:8000/) *(hosted on AWS ECS Fargate + RDS PostgreSQL)*

This ePortfolio centers on **Mall Escape**, a text-based adventure game I originally created in December 2024 for IT 140 where players explore mall rooms, gather items, and face a villain at the "Candy Stand." Over CS 499, I expanded that original terminal game into a full-stack Flask web application backed by SQLAlchemy and PostgreSQL on AWS RDS, containerized with Docker, and deployed on AWS ECS Fargate. With instructor permission, I completed the enhancements in the following sequence: Databases first, followed by Algorithms and Data Structures, and concluding with Software Design and Engineering.

### Artifact & Milestone Repositories
- **[Original Artifact (`mall-escape-original`)](https://github.com/michaeldblack/mall-escape-original):** Baseline IT 140 command-line Python prototype (`textbasedgame.py`, `mall.py`, `player.py`, `room.py`).
- **[Enhancement 1 — Databases (`MallEscape-Databases-Enhancement`)](https://github.com/michaeldblack/MallEscape-Databases-Enhancement):** SQLAlchemy relational models, JSON data seeding, template-and-instance world scoping (`world_player_id`), and persistent state storage.
- **[Enhancement 2 — Algorithms & Data Structures (`MallEscape-Algorithms-and-Data-Structure-Enhancement`)](https://github.com/michaeldblack/MallEscape-Algorithms-and-Data-Structure-Enhancement):** Dictionary-based lookups, server-side session state with batched saves, combat and leveling logic, and automated test coverage (`test_game.py`).
- **[Enhancement 3 — Software Design & Engineering (`mall-escape-text-based-game`)](https://github.com/michaeldblack/mall-escape-text-based-game) *(Current Repository)*:** Final full-stack repository featuring modular Flask Blueprints, multi-character email-verified accounts, browser interface, Docker packaging, and AWS ECS/ECR deployment.

### Code Review & Milestone Narratives
- **[Code Review](code-review.md):** Walkthrough of the original artifact, code analysis, planned enhancements, and links to my code review videos.
- **[Software Design and Engineering](narratives/sde.md):** Modular Flask Blueprints and controllers, browser interface, security hardening, and AWS container deployment.
- **[Algorithms and Data Structures](narratives/dsa.md):** Dictionary-based lookups, server-side session state with batched saves, combat and leveling logic, and automated test coverage.
- **[Databases](narratives/databases.md):** SQLAlchemy models, JSON data seeding, template-and-instance world scoping (`world_player_id`), and AWS RDS PostgreSQL persistence.

### Submitted Word Documents (.docx)
- [Software Design and Engineering Narrative (.docx)](narratives/Software-Design-and-Engineering-Narrative.docx)
- [Algorithms and Data Structures Narrative (.docx)](narratives/Algorithms-and-Data-Structures-Narrative.docx)
- [Databases Enhancement Narrative (.docx)](narratives/Databases-Enhancement-Narrative.docx)
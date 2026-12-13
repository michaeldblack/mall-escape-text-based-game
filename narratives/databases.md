# Databases Narrative — Mall Escape

- [Download Submitted Word Document (.docx)](Databases-Enhancement-Narrative.docx)

* [Back to ePortfolio Home](../)
* [Code Review](../code-review.md)
* [Software Design and Engineering](sde.md)
* [Algorithms and Data Structures](dsa.md)

## Artifact Description
The original Mall Escape artifact is a terminal-based text adventure game I created in December 2024 for IT 140, where rooms, exits, items, and player state lived only in memory and were lost when the program ended. For the Databases enhancement, I introduced SQLAlchemy ORM models, JSON data seeding via `seed.py` (`data/old_game_data.json` and `data/rpg_expansion_data.json`), updated player stat and spell columns, and PostgreSQL persistence hosted on AWS RDS.

## Justification & Improvements
I chose Mall Escape because my programming journey started with text-based games and improving this game would be personally satisfing. Additionally, moving from hard-coded in-memory data and zero persistence to a relational database directly solves the biggest limitation of the original game: losing accounts, stats, inventories, and progress between sessions.

Key improvements in this enhancement include:
* **Relational Schema & ORM Modeling:** Modeled users, characters/players, inventories, items, rooms, exits, mobs, and spells using SQLAlchemy, including updated player stat and spell fields.
* **Master Template vs. Dynamic Instance Scoping:** Used master template definitions alongside dynamic instances with nullable `world_player_id` scoping so the game can support both private single-player worlds and shared multiplayer world state cleanly.
* **JSON Seeding & AWS RDS PostgreSQL:** Populated database content from structured JSON files (`old_game_data.json` and `rpg_expansion_data.json`) and hosted PostgreSQL on AWS RDS (`mall-escape-db` on port 5432), keeping credentials in environment variables (`DATABASE_URL`) rather than source code.
* **Verified Persistence & Ownership:** Validated saving, loading, item ownership after pickup, and transaction rollbacks through automated tests in `test_game.py`.

## Course Outcomes
Through my databases enhancement, I achieved parts of **Course Outcome 3**, "Design and evaluate computing solutions that solve a given problem using algorithmic principles and computer science practices and standards appropriate to its solution, while managing the trade-offs involved in design choices," and **Course Outcome 4**, "Demonstrate an ability to use well-founded and innovative techniques, skills, and tools in computing practices for the purpose of implementing computer solutions that deliver value and accomplish industry-specific goals," while supporting **Course Outcome 5**, "Develop a security mindset that anticipates adversarial exploits in software architecture and designs to expose potential vulnerabilities, mitigate design flaws, and ensure privacy and enhanced security of data and resources." Designing the master template and dynamic instance structure with `world_player_id` scoping balances private and shared world state, using SQLAlchemy and PostgreSQL on AWS RDS with JSON seeding implements persistent storage with parameterized ORM queries, and keeping database credentials in environment variables helps protect data and access.

## Reflection & Challenges
Building the database layer taught me how carefully schema design, foreign keys, and world ownership rules have to fit together before adding full gameplay on top. One challenge was making sure item ownership, world instances, and schema updates stayed consistent as stats and spells evolved—and remembering that running `seed.py` wipes and rebuilds tables, so I treated database seeding and schema changes with care and verified persistence with automated tests.
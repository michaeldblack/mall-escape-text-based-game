# Code Review — Mall Escape

* [Back to ePortfolio Home](./)

## Code Review Videos

### Software Design and Engineering
* [Software Design and Engineering Section A](https://youtu.be/k6oKRrt4_EE)
* [Software Design and Engineering Section B](https://youtu.be/dkn7LJj_I8Y)
* [Software Design and Engineering Section C](https://youtu.be/psHWniA8o9E)

### Algorithms and Data Structures
* [Algorithms and Data Structures Section A](https://youtu.be/4AH63NyBfrM)
* [Algorithms and Data Structures Section B](https://youtu.be/2-hkLp_EVMY)
* [Algorithms and Data Structures Section C](https://youtu.be/-q8qopWlNok)

### Databases
* [Databases Code Review](https://youtu.be/QSc6D0CT1jA)

---

## Existing Functionality
The original Mall Escape artifact (created in December 2024 for IT 140) is a terminal-based text adventure game in Python. Players start at their Pretzel Stand, move between mall rooms (such as Bargain Books, Gaming Stop, and the Hallway) by typing directions, pick up items with the `get` command, and face a villain at the Candy Stand once they collect the required items. It uses `Player`, `Room`, and `Mall` classes with room exits mapped in a dictionary and a list tracking collected items.

## Code Analysis
* **Structure & I/O Coupling:** Gameplay relies on `print()` and `input()` loops inside the console script, mixing user interaction with game state instead of separating routing, game logic, and presentation.
* **Logic & Data Bugs:** Several room exit lists have syntax/comma issues, game state only lives in memory during a session, and there is no save/load or user account system.
* **Efficiency & Data Structures:** Searching lists or repeating work instead of using key-based lookups and in-memory catalogs limits scalability as items, rooms, spells, and combat rules grow.
* **Security:** No authentication, password hashing, session isolation, or environment-based secret management exists in the original terminal script.
* **Testing & Documentation:** The original version lacks automated tests and thorough inline/project documentation for future contributors.

## Planned Enhancements & Outcome Alignment
* **Software Design and Engineering:** Refactor into modular Flask Blueprints and controllers with a browser UI, account/password handling, CSRF and session protections, and container deployment on AWS ECS Fargate.
* **Algorithms and Data Structures:** Use dictionaries for lookups by name or ID, manage live game state in server-side sessions with batched saves at save points, build turn-based combat, leveling, and spell/mob logic, and verify behavior with automated tests.
* **Databases:** Move game data and player state into SQLAlchemy models backed by PostgreSQL on AWS RDS, seeded from JSON files, using template-and-instance scoping (`world_player_id`) for single-player and shared worlds.
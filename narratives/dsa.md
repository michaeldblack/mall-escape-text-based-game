# Algorithms and Data Structures Narrative — Mall Escape

- [Download Submitted Word Document (.docx)](Algorithms-and-Data-Structures-Narrative.docx)

* [Back to ePortfolio Home](../)
* [Code Review](../code-review.md)
* [Software Design and Engineering](sde.md)
* [Databases](databases.md)

## Artifact Description
The original Mall Escape artifact is a terminal-based text adventure game I created in December 2024 for IT 140, where players explore mall rooms, collect items, and face a villain at the Candy Stand. For the Algorithms and Data Structures enhancement, I expanded the gameplay logic and data handling across `app.py`, `models.py`, `seed.py`, `data/old_game_data.json`, `data/rpg_expansion_data.json`, and `test_game.py` (alongside the passing-test screenshot).

## Justification & Improvements
I chose Mall Escape because my programming journey started with text-based games and improving this game would be personally satisfing. Also, the original game used simple room exit maps and a basic inventory list with limited combat or progression depth -- so there was room for improvement. These improvements came in the form of structured lookups, combat/leveling rules, session state management, and automated backend testing.

Key improvements in this enhancement include:
* **Dictionary-Based Lookups & In-Memory Catalogs:** Stored items, rooms, and spells in dictionaries keyed by name or ID so the game can find an item, room, or spell directly by name or ID instead of searching through a list one by one, loading catalogs at startup while keeping memory usage reasonable for the game's data size.
* **Server-Side Session Gameplay & Batched Saves:** Kept active game state in the server-side session and wrote database updates in a single transaction at save points (save, logout, and 30-minute autosave) with rollback on error, trading away per-action database writes and potential unsaved progress on unexpected exits for lower database traffic and atomic updates.
* **Combat, Spells, Leveling & Mob Logic:** Built turn-based combat with shared damage calculation, MP-cost spell casting and spellbook learning, leveling checks, and mob decision logic, while handling single-player session state and shared-world item/mob rules cleanly.
* **Automated Backend Testing:** Added automated tests in `test_game.py` using Flask's test client to verify core game rules, invalid inputs, MP/stat limits, save/retrieve flows, item ownership, and rollback behavior.

## Course Outcomes
Through my algorithms and data structures enhancement, I strengthened **Course Outcome 3**, "Design and evaluate computing solutions that solve a given problem using algorithmic principles and computer science practices and standards appropriate to its solution, while managing the trade-offs involved in design choices," **Course Outcome 4**, "Demonstrate an ability to use well-founded and innovative techniques, skills, and tools in computing practices for the purpose of implementing computer solutions that deliver value and accomplish industry-specific goals," and began **Course Outcome 5**, "Develop a security mindset that anticipates adversarial exploits in software architecture and designs to expose potential vulnerabilities, mitigate design flaws, and ensure privacy and enhanced security of data and resources." Using dictionaries for lookups by name or ID and batching session saves to the database illustrates explicit trade-offs around memory, database traffic, and rollback safety, while Flask, Flask-Session, SQLAlchemy, and automated tests support implementation and server-side state validation.

## Reflection & Challenges
Working through this enhancement taught me how important it is to match data structures to how data is accessed and to keep the distinction between the Flask session and the SQLAlchemy database session clear. Early versions that committed on every action created unnecessary database writes, and moving to session-backed gameplay with transactional saves and rollbacks solved that—though it also meant carefully handling single-player vs. shared-world state and catching bugs like duplicate routes or stale stat references through automated tests.
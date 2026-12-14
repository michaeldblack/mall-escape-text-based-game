# Software Design and Engineering Narrative — Mall Escape

- [Download Submitted Word Document (.docx)](Software-Design-and-Engineering-Narrative.docx)

* [Back to ePortfolio Home](../)
* [Code Review](../code-review.md)
* [Algorithms and Data Structures](dsa.md)
* [Databases](databases.md)

## Artifact Description
The original Mall Escape artifact is a terminal-based text adventure game I created in December 2024 for IT 140, where players explore mall rooms, collect items, and face a villain at the Candy Stand. For the Software Design and Engineering enhancement, I expanded Mall Escape into a full-stack Flask web application using `app.py`, modular route Blueprints under `routes/` (`auth.py`, `movement.py`, `items.py`, `combat.py`, and `stats.py`), controller modules under `controllers/`, the browser frontend in `templates/index.html`, container files (`Dockerfile` and `requirements.txt`), and `test_game.py`.

## Justification & Improvements
I chose Mall Escape because my programming journey started with text-based games and improving this game would be personally satisfing. Also, growing a single-user terminal script into a web-accessible application lets me show practical architectural structure, security awareness, and cloud deployment skills on one cohesive project. Moving away from a single console loop and monolithic script made the codebase easier to maintain and extend.

Key improvements in this enhancement include:
* **Modular Architecture:** Split routing, game actions, and backend state handling into focused Flask Blueprints and controller modules so each responsibility has a clear home.
* **Browser Interface & Gameplay Features:** Added `templates/index.html` with command input, status/room/inventory sidebars, corpse inspection and looting, potion healing, spellbook learning, and Candy Stand win/loss handling.
* **Security Hardening:** Added password length and confirmation checks, multi-character support per account, CSRF token validation on state-changing requests, secure session cookie flags (`HttpOnly`, `SameSite=Lax`, and `Secure` in production), security headers, and environment-based `SECRET_KEY` and `DATABASE_URL` configuration.
* **Container & Cloud Deployment:** Packaged the app with Docker and Gunicorn, pushed images to Amazon ECR, and ran the service on AWS ECS Fargate connected to PostgreSQL on AWS RDS (with the ECS task and database security groups configured for application traffic on port 8000 and database traffic on port 5432).
* **Live Deployed Application:** [Play Mall Escape Live](http://18.224.108.0:8000/) *(hosted on AWS ECS Fargate + RDS PostgreSQL)*

## Cloud Security Configuration, Verification, and Collaborative Workflow

### AWS Security Group Configuration
To expose only the web application interface while keeping database traffic isolated, I configured separate security groups for the **ECS Fargate task/service** (`ecs-zxav6bc9`) and the **Amazon RDS PostgreSQL instance** (the VPC `default` security group). Specifically, the ECS task security group allows inbound Custom TCP traffic on port `8000` (IPv4 `0.0.0.0/0` and IPv6 `::/0`) for the Gunicorn web server, while the RDS security group was updated to restrict inbound PostgreSQL access to the ECS task security group ID (`sg-0a2df859144318a2b`), internal VPC group members, and a single administrative `/32` IP address rather than broad public CIDR ranges.

### Automated Test Verification (`test_game.py`)
To verify that refactoring routes into modular Flask Blueprints (`auth`, `combat`, `items`, `movement`, and `player`) and updating authentication, spellbook progression, and single-player world isolation did not introduce regressions, I executed `python test_game.py` against a freshly seeded single-player character (`solo_hero2`). All **10 automated test scenarios** passed:

- **`test_login` — Passed:** Verifies user authentication, single-player mode detection, and isolated per-character world initialization (`world_player_id`).
- **`test_move` — Passed:** Verifies directional navigation between rooms, exit validation, and updated room state payloads.
- **`test_attack` — Passed:** Verifies turn-based combat damage calculation, enemy HP reduction, and combat state transitions.
- **`test_save` — Passed:** Verifies transactional persistence of in-memory session changes back to the database.
- **`test_level_up` — Passed:** Verifies experience accumulation, level threshold scaling, and stat point awards upon leveling up.
- **`test_spend_stat_points` — Passed:** Verifies stat point allocation across character attributes and derived HP/MP recalculation.
- **`test_cast_spell` — Passed:** Verifies spell execution (`heal`, `blast`), mana deduction, and minimum level enforcement on spellbooks (such as requiring level 4 before learning `blast`).
- **`test_bad_inputs` — Passed:** Verifies defensive error handling, rejecting unauthenticated requests (`401`), missing combat targets (`400`), and invalid movement directions (`400`).
- **`test_pickup` — Passed:** Verifies picking up floor items in the current room and transferring them into the player's inventory.
- **`test_potions_and_spellbooks` — Passed:** Verifies consuming healing potions to restore HP and using spellbooks to learn new spells.

## Course Outcomes

Through my software design and engineering enhancement, I strengthened my work across the following course outcomes:

- **Course Outcome 1 — Collaborative Environments & Decision Making:** *"Employ strategies for building collaborative environments that enable diverse audiences to support organizational decision making in the field of computer science."* Beyond publishing milestone repositories and a live GitHub Pages ePortfolio, my workflow relied on structured feedback loops and review-ready engineering practices. Milestone reviews from my instructor directly shaped subsequent sprints—driving the addition of CSRF protection, email confirmation and time-limited password reset tokens, explicit security group isolation between ECS tasks and RDS, and full test-result documentation. Splitting routes into dedicated Flask Blueprints (`auth`, `game`, `items`, `player`) and controllers alongside descriptive commit histories across four milestone repositories allows peer developers and reviewers to isolate changes, audit security controls, and collaborate on individual modules without guesswork.
- **Course Outcome 2 — Professional-Quality Technical Communication:** *"Design, develop, and deliver professional-quality oral, written, and visual communications that are coherent, technically sound, and appropriately adapted to specific audiences and contexts."* Documenting setup procedures, deployment steps, architectural trade-offs, and milestone narratives—paired with code review walkthroughs and an accessible browser interface—presents technical decisions clearly for both engineering reviewers and end users.
- **Course Outcome 4 — Computing Techniques, Skills, and Tools:** *"Demonstrate an ability to use well-founded and innovative techniques, skills, and tools in computing practices for the purpose of implementing computer solutions that deliver value and accomplish industry-specific goals."* Refactoring the application into modular Flask Blueprints, containerizing with Docker, deploying on Amazon ECS Fargate with Gunicorn and RDS PostgreSQL, and verifying behavior with automated `unittest` coverage applies industry-standard full-stack and cloud practices.
- **Course Outcome 5 — Security Mindset & Data Protection:** *"Develop a security mindset that anticipates adversarial exploits in software architecture and designs to expose potential vulnerabilities, mitigate design flaws, and ensure privacy and enhanced security of data and resources."* Implementing Werkzeug password hashing, email verification, time-limited password reset tokens, CSRF validation, hardened session cookies, security headers, environment-based secrets management, and scoped AWS security groups mitigates common web and infrastructure attack surfaces.

## Reflection & Challenges
Building and deploying the web version taught me how much cleaner a feature is when routing, game rules, and rendering are separated instead of tangled inside one loop. One of the main challenges was keeping existing routes and automated tests working while refactoring modules and adding features like spellbook learning and password reset flows, alongside getting container updates and security group rules lined up on AWS ECS Fargate and RDS. Testing changes incrementally and keeping secrets out of code and version control helped me catch issues early and ship a much more reliable application.
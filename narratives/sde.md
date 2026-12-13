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

## Course Outcomes
Through my software design and engineering enhancement, I strengthened my work across **Course Outcome 1**, "Employ strategies for building collaborative environments that enable diverse audiences to support organizational decision making in the field of computer science," **Course Outcome 2**, "Design, develop, and deliver professional-quality oral, written, and visual communications that are coherent, technically sound, and appropriately adapted to specific audiences and contexts," **Course Outcome 4**, "Demonstrate an ability to use well-founded and innovative techniques, skills, and tools in computing practices for the purpose of implementing computer solutions that deliver value and accomplish industry-specific goals," and **Course Outcome 5**, "Develop a security mindset that anticipates adversarial exploits in software architecture and designs to expose potential vulnerabilities, mitigate design flaws, and ensure privacy and enhanced security of data and resources." Splitting the project into clear Blueprints, controllers, and documented setup steps supports collaboration and readability for other developers, while the web interface, container build, and AWS deployment put well-founded tools to work and address authentication, session, CSRF, and secret-management risks.

## Reflection & Challenges
Building and deploying the web version taught me how much cleaner a feature is when routing, game rules, and rendering are separated instead of tangled inside one loop. One of the main challenges was keeping existing routes and automated tests working while refactoring modules and adding features like spellbook learning and password reset flows, alongside getting container updates and security group rules lined up on AWS ECS Fargate and RDS. Testing changes incrementally and keeping secrets out of code and version control helped me catch issues early and ship a much more reliable application.
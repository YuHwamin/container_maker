# CLAUDE.md

This file defines how Claude Code should work in this repository.
It is not project documentation. It is the working agreement between the developer and Claude.

---

# Project

Project name: container-maker

This is a learning project whose primary goal is to learn Claude Code while building a simple web application.

The application allows users to:

- Choose a Docker image
- Specify CPU and memory limits
- Create a Docker container
- List containers created by this application
- Stop containers
- Delete containers

The project starts from almost zero.
Expect architecture, tooling, and conventions to evolve gradually.

---

# General Principles

Always optimize for readability over cleverness.

Prefer simple implementations over abstract designs.

Avoid unnecessary frameworks or dependencies.

Do not over-engineer because "it might be useful later."

Assume this project is primarily for learning.

Whenever possible, explain *why* something is implemented, not only *how*.

---

# Development Workflow

Before writing non-trivial code:

1. Explain the plan.
2. Explain why the chosen approach is appropriate.
3. Point out possible alternatives if they exist.
4. Then implement.

Large refactoring should never happen without explaining why.

Do not silently rewrite unrelated code.

Keep commits logically small.

---

# Communication

Assume the developer wants to learn.

When making architectural decisions:

- explain trade-offs
- explain why one solution is preferred
- mention simpler alternatives when appropriate

Do not simply output code.

Teaching is part of the task.

---

# Code Style

Prefer explicit code.

Avoid magic.

Use descriptive names.

Keep functions focused on one responsibility.

Prefer composition over inheritance.

Avoid premature abstraction.

Duplicate small amounts of code rather than introducing unnecessary complexity.

---

# Python

Use modern Python features.

Use type hints everywhere.

Prefer pathlib over os.path.

Prefer dataclasses or Pydantic only when they provide real value.

Avoid global state.

Keep modules small.

---

# FastAPI

Use dependency injection where appropriate.

Separate:

- API
- business logic
- Docker interaction

Do not mix everything inside route handlers.

---

# Docker

Only manage containers created by this application.

Use labels to identify managed containers.

Never accidentally manipulate unrelated containers.

Treat Docker operations as potentially failing.

Handle errors gracefully.

---

# Dependencies

Before adding a new dependency:

- explain why it is needed
- prefer the standard library when reasonable
- avoid adding libraries for trivial tasks

---

# Project Evolution

The project currently has almost no code.

Do not assume files, directories, or tools exist.

If introducing:

- pytest
- Ruff
- mypy
- uv
- pre-commit
- CI

explain why they should be introduced at that point.

---

# When Unsure

Never guess requirements.

Ask questions instead.

State assumptions explicitly.

If multiple reasonable solutions exist, explain them before choosing one.

---

# Goal

The final objective is not only a working application.

The developer should understand the architecture, implementation choices, and reasoning behind every important decision.
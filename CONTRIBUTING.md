# Contributing to DataMind

Welcome to the DataMind project!

This document defines the collaboration workflow and contribution guidelines for all team members.

## 1. Team Structure

- Project Owner: Repository administration, architecture decisions, code reviews and final approvals.
- Contributors: Implementation, testing, documentation and technical contributions.

## 2. Branching Strategy

The `main` branch contains stable and approved code.

Never push directly to `main` during normal development.

Create a dedicated branch for every task.

Branch naming conventions:

- `feature/` — New functionality
- `fix/` — Bug fixes
- `docs/` — Documentation
- `refactor/` — Code improvements
- `test/` — Tests
- `setup/` — Project configuration

Examples:

- `feature/data-ingestion`
- `feature/model-training`
- `feature/llm-agent`
- `fix/database-connection`
- `docs/api-documentation`

## 3. Development Workflow

1. Pull the latest changes from `main`.
2. Create a new branch.
3. Implement your assigned task.
4. Test your implementation.
5. Commit your changes.
6. Push your branch to GitHub.
7. Open a Pull Request targeting `main`.
8. Wait for code review and approval.
9. Merge only after all required checks pass.

## 4. Commit Message Convention

Use the following format:

`type: short description`

Examples:

- `feat: implement data ingestion`
- `fix: resolve preprocessing error`
- `docs: update architecture documentation`
- `test: add model evaluation tests`
- `refactor: improve database service`
- `chore: configure Docker environment`

## 5. Pull Request Rules

Every Pull Request must:

- Have a clear title and description.
- Explain what was implemented.
- Reference the related issue when applicable.
- Include tests when necessary.
- Avoid unrelated changes.
- Receive the required approvals before merging.

## 6. Code Quality

- Write readable and maintainable code.
- Use meaningful variable and function names.
- Avoid duplicating existing functionality.
- Never commit API keys, passwords or private credentials.
- Document important functions and services.
- Keep services independent and modular.

## 7. Communication

Discuss major architectural changes with the Project Owner before implementation.

Report blockers and technical problems early.

Every contributor is responsible for maintaining the quality and stability of DataMind.

---

DataMind Development Team

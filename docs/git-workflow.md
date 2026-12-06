# Git Workflow

## Branches

- main: Reviewed, validated and publishable work.
- dev: Local experimental and unfinished work.

Use main directly for small, well-defined changes.
Use dev for substantial changes requiring iteration or testing.

Do not push dev to the public repository.

## Commits

Follow Conventional Commits:

- feat: Introduce functionality or workplace assignments.
- fix: Correct errors.
- docs: Update documentation.
- data: Introduce or update datasets.
- analysis: Conduct analytical investigations.
- report: Publish findings and recommendations.
- test: Introduce or update validation checks.
- refactor: Improve existing implementations.
- chore: Maintain repository infrastructure.

Use concise, meaningful commit messages.
Use scopes where they improve clarity.

## Publication

- Review and validate changes before publication.
- Squash development commits into meaningful main commits.
- After verifying the squash commit, realign dev with main before further development.
- Maintain a readable and meaningful public commit history.
- Preserve legitimate corrections to published work.
- Never publish credentials, confidential information or personal data.
- Clearly identify synthetic data and simulated assignments.
- Avoid committing unnecessary generated or temporary files.
- Do not rewrite published history unnecessarily.

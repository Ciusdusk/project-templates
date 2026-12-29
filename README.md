# Project Templates

A language-independent starter repository for personal projects. It includes common engineering conventions, not a runtime or application framework.

## Start a new project

On GitHub, select **Use this template** > **Create a new repository**, choose a name and visibility, and optionally enter a description. Leave **Include all branches** disabled. Alternatively, use the GitHub CLI:

```sh
gh repo create my-project --template Ciusdusk/project-templates --private
```

The Initialize template workflow runs on the initial default-branch creation event. Wait for it to finish in the new repository's Actions tab before cloning:

```sh
gh repo clone my-project
```

It derives the project name, repository identity, default branch, and optional description from GitHub. It leaves unknown project details (including Linear configuration) for later, updates README and project configuration, and removes the initialization workflow and its helper script. It replaces the single generated initial commit with `chore: initialize <name>` only after checking the template origin, exact triggering SHA, single-commit history, original placeholders, and unchanged remote refs. It uses an explicit force-with-lease, not an unrestricted force push.

Do not push new commits or enable main branch restrictions before initialization finishes. If the workflow fails or is skipped, inspect its result; do not force-push manually. Keep the source template public: a generated repository's scoped token cannot verify the provenance of a private template, so initialization intentionally stops in that case. No PAT or additional project runtime is required. The workflow uses the repository's temporary token with contents write access and does not change repository settings.

For this template's short-lived issue branches, enable [automatic branch deletion](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-the-automatic-deletion-of-branches) after merge. If your project reuses branches such as `develop` or `release/*` across PRs, protect them from deletion first or leave this setting off.

1. In the **new repository** on GitHub, open **Settings → General** as a repository admin.
2. Under **Pull Requests**, select **Automatically delete head branches**. This affects remote branches only.

Expand the generated README with the new project's purpose and usage, fill in [project configuration](docs/project.md), and create or select that project's own Linear project before starting issue-based work. Do not copy the template's Linear identity into a derived project. The template does not grant permissions to push, create pull requests, or merge.

## Included files

- [AGENTS.md](AGENTS.md): entry point for coding agents.
- [Project configuration](docs/project.md): replace the placeholders for each derived project.
- [Issue conventions](docs/agents/issue-tracker.md): common Linear workflow.
- [Development workflow](docs/agents/development-workflow.md): Git, verification, and review.
- [Domain docs](docs/agents/domain.md): shared terminology and architecture decisions.
- [PR template](.github/pull_request_template.md): standard PR sections.
- [Git ignore rules](.gitignore): common local artifacts and environment files; already-tracked secrets are not protected by ignore rules.

## Template maintenance

Only when maintaining the actual `Ciusdusk/project-templates` source repository, use [P-LNR-5](https://linear.app/xciusdusk/project/project-templates-a7a3f9149396) in Linear Team LNR. Derived repositories have their own Linear project and must not use P-LNR-5.

This base has no language dependencies. Add a complete language-specific template only when a real project requires it.

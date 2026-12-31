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

It derives the project name, repository identity, default branch, and optional description from GitHub. It leaves unknown project details (including Linear configuration) for later, updates README and project configuration, and removes initialization and source-only synchronization tooling. It replaces the single generated initial commit with `chore: initialize <name>` only after checking the template origin, exact triggering SHA, single-commit history, original placeholders, and unchanged remote refs. It uses an explicit force-with-lease, not an unrestricted force push.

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

### Shared template synchronization

Edit [the central configuration](.github/template-sync.yml) in this repository.
Each target receives the union of `shared_files` and its `additional_files`
at the same paths. Use explicit regular files. Removing a path ends management
and leaves the target copy intact. Keep project guidance in the target's
`AGENTS.md`, `docs/project.md`, `.agents/agent-permissions.yml` and optional
`docs/agents/project-workflow.md`.
Link both workflows from the target's agent instructions when applicable.

Use Python 3 with PyYAML, Git and authenticated GitHub CLI. Local previews
compare the source **HEAD** with each remote default branch in a temporary
bare clone. Review Markdown diffs locally. Actions logs omit their contents.

`.agents/agent-permissions.yml` is project-specific and is not synchronized.
It covers the complete set of operations in the shared workflow. Keep the
safe defaults unless the project has a documented reason to enable a setting.

```sh
python3 .github/scripts/test_sync.py
python3 .github/scripts/sync-template.py --target Ciusdusk/skills
python3 .github/scripts/sync-template.py --target Ciusdusk/lunaris
```

1. Start with automatic writes disabled. Move project rules to the target's
   own documents. Report shared rule defects in the template project.
   Set `local.auto_commit: true` in the target's
   `.agents/agent-permissions.yml` only to allow automatic local commits after
   verification. Set `local.auto_stage: true` separately to allow staging.
   Both default to false. Push, PR and merge approvals stay separate.
   For each target set `bootstrap` to the full source commit SHA that its
   shared files were based on. Verify that revision before enabling sync.
   Without a known base, differing files block synchronization.
2. Run both previews again. Verify the proposed tree and all changes.
   Matching files are skipped. An identical target produces no commit or PR.
3. Install a dedicated GitHub App on the targets with write access to
   contents and pull requests and read access to checks and commit statuses.
   Grant no branch protection bypass. Enable squash merging and automatic
   branch deletion. Configure required checks in branch rules and list their
   exact check run names under `required_checks` (empty for Skills without CI).
   Set source Actions variable `TEMPLATE_SYNC_APP_ID` and secret
   `TEMPLATE_SYNC_PRIVATE_KEY`. Run **Sync shared templates** manually on
   main for a read-only preview before enabling writes.
4. Set source variable `TEMPLATE_SYNC_ENABLED` to `true` only after verification.
   Subsequent main pushes compare all targets independently. The App creates
   a PR on `sync/project-templates`, checks its author, branch, parent, exact
   tree and head, waits for successful checks and a clean merge state, then
   squash merges that SHA. Ordinary PRs follow the manual approval workflow.
   A failed check, timeout or unexpected PR leaves the PR for review.
   Rerun the same revision after resolving checks. If the base or proposed
   content changed, review and retire the stale PR and branch before retrying.
5. After the first successful sync remove the target's `bootstrap` value.
   Keep it if there was no change. Later runs use the latest first-parent
   sync commit's `Source-Commit` trailer. Preserve source history.

Git merges each changed text file against that source revision. Overlapping
hunks take the template version. Non-overlapping local edits survive. A new
file absent from both base and target is created. Missing source files,
local deletions, independent additions at the same path and unmergeable
files stop that target. Review the preview before onboarding a repository.

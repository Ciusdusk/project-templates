# Development workflow

One independent deliverable = one Linear issue = one short-lived branch = one PR. Keep main stable. An issue may contain multiple focused commits.

## Start
1. Read the issue, dependencies and acceptance criteria. Clarify material ambiguity before implementation; move ready work to In Progress.
2. Inspect staged, unstaged and untracked changes. Preserve unrelated work; use a separate worktree for parallel independent tasks. Never stash, reset, force-switch or discard user changes without approval.
3. Reuse an existing issue branch. Otherwise fetch origin and branch from updated origin/main using `<type>/<issue-id>-<short-description>` (lowercase kebab-case). If no remote default branch exists, use local main and report the pending initial push.

## Verify and commit
- Make the smallest coherent change satisfying the issue. Use project-specific verification commands; test relevant behavior, realistic failures and regressions. Broad or risky changes require full relevant checks; documentation and research require accuracy, links, reproducibility where applicable, and diff review.
- Before staging, review git status, git diff and git diff --staged. Stage only intended files. Review staged content for unrelated changes, credentials and private data; run git diff --staged --check.
- Local commits are allowed once applicable checks pass. If verification fails, report and stop before commit unless explicitly authorized.
- Conventional Commits: `<type>(<scope>): <imperative description> (<ISSUE-ID>)`. Keep commits focused; optional body/footer for context or breaking changes. Initial bootstrap can omit an issue ID before issue-based work starts.
- Do not amend, rebase, reset or rewrite history without explicit approval. Report commit ID, subject, checks and uncommitted changes.

## Publish and review
1. Push: separately obtain approval. Verify remote, target branch, outgoing commits and local state. First push sets upstream; never force-push without explicit authorization. User may explicitly authorize subsequent pushes only for the current issue branch, not PR creation or merge.
2. PR: confirm branch is pushed, target is correct, no duplicate open PR, full diff reviewed and checks passed. Follow repository template, draft title and body, get separate approval, create ready-for-review PR, move issue to In Review. Draft PR only when early review is useful and requested.
3. Review: compare the diff with issue acceptance criteria, project standards, correctness, security, test coverage and scope. Revalidate review fixes and follow push approval rules. Configured CI must pass for the latest head; if no CI is configured, record the applicable local checks and do not claim CI passed.
4. Merge: require acceptance criteria met, passing latest configured CI, no unresolved blocking review findings or conflicts, and separate explicit approval. Default squash merge; other merge methods only when appropriate and confirmed. Verify merged PR and final main commit.

## After merge
- Record PR URL, final head SHA, merge SHA and verification evidence in Linear; mark Done only once merged and criteria are met.
- Fetch/prune remote tracking refs. In a clean, available worktree, switch to main and fast-forward only. Preserve other worktrees and unrelated changes.
- Confirm issue branch tip equals the final PR head, no uncommitted or untracked work would be lost, and no worktree uses it. Preserve ignored files (especially local config and environments). Delete only the merged local issue branch with git branch -d. If squash merge prevents -d, force deletion is allowed only after confirmed merge and all cleanup safeguards pass. Leave remote deletion to GitHub's setting. If a check fails, preserve the branch/worktree and report it.

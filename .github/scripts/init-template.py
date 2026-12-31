import json
import os
import subprocess
from pathlib import Path

template = "Ciusdusk/project-templates"
repository = os.environ["GITHUB_REPOSITORY"]
ref = os.environ["GITHUB_REF"]
sha = os.environ["GITHUB_SHA"]
event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

require(repository.lower() != template.lower(), "Source template is protected.")
require(
    event.get("created") is True
    and event.get("before") == "0" * 40
    and event.get("after") == sha
    and event.get("ref") == ref,
    "Not the original branch creation event.",
)

repo = json.loads(subprocess.check_output(["gh", "api", f"repos/{repository}"], text=True))
source = repo.get("template_repository") or {}
require(
    repo.get("full_name", "").lower() == repository.lower()
    and repo.get("id") == event.get("repository", {}).get("id")
    and repo.get("is_template") is False
    and source.get("full_name", "").lower() == template.lower()
    and ref == f"refs/heads/{repo['default_branch']}",
    "Repository provenance or default branch does not match.",
)
require(
    git("rev-parse", "HEAD") == sha
    and git("rev-list", "--count", "HEAD") == "1"
    and git("log", "-1", "--format=%s") == "Initial commit"
    and not git("status", "--porcelain"),
    "Expected the original single initial commit and a clean checkout.",
)
require(
    git("ls-remote", "--heads", "--tags", "origin") == f"{sha}\t{ref}",
    "Remote changed or contains additional branches or tags.",
)

name = repo["name"]
description = " ".join((repo.get("description") or "").split())
readme = Path("README.md")
config = Path("docs/project.md")
workflow = Path(".github/workflows/use-template.yml")
script = Path(".github/scripts/init-template.py")
text = config.read_text(encoding="utf-8")
readme_text = readme.read_text(encoding="utf-8")
replacements = {
    "- Project name: `<name>`": f"- Project name: `{name}`",
    "- GitHub repository: `<owner/repository>`": f"- GitHub repository: `{repository}`",
    "- Default branch: main": f"- Default branch: {repo['default_branch']}",
    "When maintaining the source template itself, see the Template maintenance section in README.md. For derived projects, replace every placeholder with the new project's values before beginning issue-based work. Do not reuse the source template's Linear identity.": "Complete the remaining project-specific values before beginning issue-based work. Do not reuse the source template's Linear identity.",
}
if description:
    replacements["- Purpose: `<problem, intended users, deliverable>`"] = f"- Purpose: {description}"
require(
    readme_text.startswith("# Project Templates\n")
    and "## Template maintenance" in readme_text
    and all(text.count(old) == 1 for old in replacements),
    "Template placeholders are missing or have already been initialized.",
)
for old, new in replacements.items():
    text = text.replace(old, new)
config.write_text(text, encoding="utf-8")
purpose = description or "Project description to be defined."
readme.write_text(
    f"# {name}\n\n{purpose}\n\n"
    "## Project development\n\n"
    "Complete the [project configuration](docs/project.md) before starting issue-based development.\n"
    "Follow the [development workflow](docs/agents/development-workflow.md) and "
    "[issue conventions](docs/agents/issue-tracker.md).\n",
    encoding="utf-8",
)
git("add", "--", str(readme), str(config))
source_only = [
    str(workflow), str(script), ".github/workflows/sync-template.yml",
    ".github/scripts/sync-template.py", ".github/scripts/test_sync.py",
    ".github/template-sync.yml", ".agents/agent-permissions.yml",
]
git("rm", "--", *source_only)
git("diff", "--cached", "--check")
git(
    "-c", "user.name=github-actions[bot]",
    "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
    "commit", "--amend", "-m", f"chore: initialize {name}",
)
require(
    set(git("diff", "--name-only", sha, "HEAD").splitlines())
    == {str(readme), str(config), *source_only},
    "Unexpected changes in initialization commit.",
)
# Explicit lease prevents any concurrent changes from being overwritten.
git("push", f"--force-with-lease={ref}:{sha}", "origin", f"HEAD:{ref}")
print("Initialization completed:", git("rev-parse", "HEAD"))

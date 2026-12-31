"""Run from the source checkout. Only --apply can change a target."""
import argparse
import difflib
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import yaml

SOURCE = "Ciusdusk/project-templates"
BRANCH = "sync/project-templates"


def run(*args, cwd=None, data=None):
    return subprocess.check_output(args, cwd=cwd, input=data)


def git(*args, cwd=None):
    return run("git", *args, cwd=cwd).decode().strip()


def config():
    settings = yaml.safe_load(Path(".github/template-sync.yml").read_text())
    targets = settings["targets"]
    for repo, target in targets.items():
        if not re.fullmatch(r"Ciusdusk/[a-zA-Z0-9_.-]+", repo) or repo.lower() == SOURCE.lower():
            raise ValueError(repo)
        files = settings["shared_files"] + target["additional_files"]
        for path in files:
            if (not re.fullmatch(r"[\w./-]+", path)
                    or any(p in ("", ".", "..", ".git") for p in path.split("/"))
                    or path.startswith(".github/workflows/")):
                raise ValueError(path)
        target["files"] = sorted(set(files))
    return targets


def blob(root, ref, path):
    entry = git("ls-tree", ref, "--", path, cwd=root)
    if not entry:
        return None
    if not entry.startswith("100644 blob "):
        raise ValueError(f"Expected regular file: {path}")
    return entry.split()[2]


def merge_text(local, original, upstream):
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in (("local", local), ("base", original), ("source", upstream)):
            Path(tmp, name).write_bytes(data)
        return run("git", "merge-file", "-p", "--theirs", "local", "base", "source",
                   cwd=tmp)


def plan(root, base, source, target):
    changes, blocked = {}, []
    for path in target["files"]:
        new = blob(".", source, path)
        if not new:
            raise ValueError(f"Missing source: {path}")
        old = blob(root, "HEAD", path)
        if old == new:
            continue
        expected = blob(".", base, path) if base else None
        if not base or (old != expected and (not old or not expected)):
            blocked.append(path)
            print("BLOCKED", path, old, "->", new)
            continue
        if expected == new:
            continue
        before = run("git", "cat-file", "blob", old, cwd=root) if old else b""
        after = run("git", "cat-file", "blob", new)
        if old != expected:
            original = run("git", "cat-file", "blob", expected)
            after = merge_text(before, original, after)
        if after == before:
            continue
        changes[path] = after
        print("MERGE" if old != expected else "UPDATE", path)
        if path.endswith(".md") and not os.getenv("GITHUB_ACTIONS"):
            print("".join(difflib.unified_diff(
                before.decode().splitlines(True), after.decode().splitlines(True),
                "target/" + path, "source/" + path)), end="")
    if blocked:
        raise ValueError("Review target changes: " + ", ".join(blocked))
    return changes


def baseline(root, source, bootstrap=None):
    message = git("log", "--first-parent", "-1", "--format=%B",
                  "--grep=^Sync: shared templates from " + SOURCE + "@", cwd=root)
    sha = message.split("Source-Commit: ")[-1] if message else bootstrap
    if sha is None:
        return None
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid source baseline")
    git("merge-base", "--is-ancestor", sha, source)
    return sha


def build_tree(root, changes):
    git("read-tree", "HEAD", cwd=root)
    for path, content in changes.items():
        sha = run("git", "hash-object", "-w", "--stdin", cwd=root,
                  data=content).decode().strip()
        git("update-index", "--add", "--cacheinfo", "100644", sha, path, cwd=root)
    return git("write-tree", cwd=root)


def api(repo, endpoint, **fields):
    args = [item for key, value in fields.items() for item in ("-f", f"{key}={value}")]
    return json.loads(run("gh", "api", f"repos/{repo}/{endpoint}", *args))


def ready(checks, status, required):
    if checks["total_count"] != len(checks["check_runs"]):
        raise ValueError("Incomplete check list")
    names = set()
    for check in checks["check_runs"]:
        if check["status"] != "completed":
            return False
        if check["conclusion"] != "success":
            raise ValueError("Check failed: " + check["name"])
        names.add(check["name"])
    if status["total_count"] and status["state"] != "success":
        if status["state"] != "pending":
            raise ValueError("Commit status failed")
        return False
    return set(required) <= names


def publish(repo, root, branch, tree, source, required):
    bot = os.environ["APP_SLUG"] + "[bot]"
    title = f"Sync: shared templates from {SOURCE}@{source[:12]}"
    trailer = f"Source-Commit: {source}"
    parent = git("rev-parse", "HEAD", cwd=root)
    prs = api(repo, f"pulls?head=Ciusdusk:{BRANCH}&state=open")
    if not prs:
        head = git("-c", f"user.name={bot}", "-c", "user.email=bot@users.noreply.github.com",
                   "commit-tree", tree, "-p", parent, "-m", title, "-m", trailer, cwd=root)
        git("push", "origin", f"{head}:refs/heads/{BRANCH}", cwd=root)
        pr = api(repo, "pulls", title=title, head=BRANCH, base=branch,
                 body=f"Sync managed files from {SOURCE}/commit/{source}.\n\n{trailer}")
    else:
        pr = prs[0]
        head = pr["head"]["sha"]
        git("fetch", "origin", f"refs/heads/{BRANCH}", cwd=root)
    if (git("show", "-s", "--format=%T %P", head, cwd=root) != f"{tree} {parent}"
            or git("log", "-1", "--format=%B", head, cwd=root) != f"{title}\n\n{trailer}"):
        raise ValueError("Existing PR differs from the expected sync. Review before retrying.")
    endpoint = f"pulls/{pr['number']}"
    print(pr["html_url"], flush=True)
    for _ in range(40):
        time.sleep(15)
        pr = api(repo, endpoint)
        if (pr["user"]["login"] != bot or pr["head"]["repo"]["full_name"] != repo
                or pr["head"]["ref"] != BRANCH or pr["head"]["sha"] != head
                or pr["base"]["ref"] != branch or pr["base"]["sha"] != parent
                or pr["draft"] or pr["state"] != "open"):
            raise ValueError("PR identity or base changed")
        if not ready(api(repo, f"commits/{head}/check-runs?per_page=100"),
                     api(repo, f"commits/{head}/status"), required):
            continue
        if pr["mergeable_state"] != "clean":
            continue
        result = json.loads(run("gh", "api", "-X", "PUT", f"repos/{repo}/{endpoint}/merge",
                                "-f", "merge_method=squash", "-f", f"sha={head}",
                                "-f", f"commit_title={title}", "-f", f"commit_message={trailer}"))
        if not result["merged"]:
            raise ValueError(result["message"])
        print("Merged", result["sha"])
        return
    raise TimeoutError("Checks or branch rules still pending")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    targets = config()
    if not args.target:
        if args.apply:
            parser.error("--apply requires --target")
        print(json.dumps([repo.split("/")[1] for repo in targets]))
        return
    repo = args.target
    target = targets[repo]
    source = git("rev-parse", "HEAD")
    if args.apply and (os.environ.get("GITHUB_REPOSITORY") != SOURCE
                       or os.environ.get("GITHUB_EVENT_NAME") != "push"
                       or os.environ.get("GITHUB_REF") != "refs/heads/main"
                       or api(SOURCE, "commits/main")["sha"] != source):
        raise ValueError("Only current source main may publish")
    with tempfile.TemporaryDirectory() as root:
        run("git", "-c", "credential.helper=!gh auth git-credential", "clone",
            "--bare", "--single-branch", "--no-tags", f"https://github.com/{repo}.git", root)
        git("config", "credential.helper", "!gh auth git-credential", cwd=root)
        branch = git("symbolic-ref", "--short", "HEAD", cwd=root)
        base = baseline(root, source, target.get("bootstrap"))
        changes = plan(root, base, source, target)
        if not changes:
            print("Already synchronized")
            return
        tree = build_tree(root, changes)
        print("Proposed tree:", tree)
        if args.apply:
            publish(repo, root, branch, tree, source, target["required_checks"])


if __name__ == "__main__":
    main()

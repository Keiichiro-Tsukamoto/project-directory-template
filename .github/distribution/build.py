"""Build release attachments from a committed public template tree (no working files).

One plugin package serves every client:
- plugin.json at the root (Agent Plugins 1.0.0) for clients that read the portable format
- .claude-plugin/plugin.json for Claude Cowork and Claude Code
The marketplace root lists the same package for Codex/ChatGPT Work and Claude Code.
"""
import argparse
import gzip
import io
import json
import subprocess
import tarfile
import zipfile
from pathlib import Path

PLUGIN = "pdt-workspace"
MARKETPLACE = "pdt-workspace-distribution"
MARKETPLACE_DIR = "pdt-marketplace/"
ASSETS = ("pdt-workspace.plugin", "pdt-workspace.zip", "pdt-marketplace.zip")


def zipped(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as out:
        for name, content in sorted(entries.items()):
            item = zipfile.ZipInfo(name)
            item.external_attr = 0o100644 << 16
            out.writestr(item, content, compress_type=zipfile.ZIP_DEFLATED)
    return data.getvalue()


def tarred(entries):
    # Cowork rejects a plugin zip that contains another zip, so the seed is a tar.gz.
    data = io.BytesIO()
    # Fix the gzip header timestamp as well as each tar entry's timestamp.
    with gzip.GzipFile(fileobj=data, mode="wb", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as out:
            for name, content in sorted(entries.items()):
                item = tarfile.TarInfo(name)
                item.size, item.mode, item.mtime = len(content), 0o644, 0
                out.addfile(item, io.BytesIO(content))
    return data.getvalue()


def encoded(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False).encode() + b"\n"


def build(ref, dest):
    repo = Path(__file__).resolve().parents[2]
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo)
    commit = git("rev-parse", "--verify", ref + "^{commit}").decode().strip()
    def read(name):
        return git("show", commit + ":" + name)
    if not read("README.md").startswith(b"<!-- project-directory-template:source-readme -->"):
        raise ValueError("Build only from the distribution repository")
    roots = ["_control", "library", "reference", "profiles/.gitkeep", "projects/.gitkeep", ".gitignore"]
    paths = git("ls-tree", "-rz", "--name-only", commit, "--", *roots).decode().split("\0")
    seed = {p: read(p) for p in paths if p}
    seed["_control/.rules-pending"] = seed.pop("_control/rules.md")
    seed["PROJECT_DIRECTORY_TEMPLATE_LICENSE"] = read("LICENSE")

    manifest = {"name": PLUGIN, "version": "4.0.0",
                "description": "プロジェクト作業領域を新しく作るか、途中の作業を再開します。",
                "author": {"name": "Keiichiro Tsukamoto", "url": "https://github.com/Keiichiro-Tsukamoto"},
                "homepage": "https://github.com/Keiichiro-Tsukamoto/project-directory-template",
                "license": "MIT"}
    source = ".github/distribution/plugin/"
    skill = "skills/" + PLUGIN + "/"
    plugin = {n: read(source + n) for n in ("README.md", skill + "SKILL.md", skill + "scripts/initialize.sh")}
    plugin.update({
        "LICENSE": read("LICENSE"),
        "plugin.json": encoded({"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", **manifest}),
        ".claude-plugin/plugin.json": encoded(manifest),
        skill + "assets/workspace.tar.gz": tarred(seed),
        skill + "assets/workspace-readme.md": read(".github/project-readme.md"),
    })

    path = "./plugins/" + PLUGIN
    market = {MARKETPLACE_DIR + "plugins/" + PLUGIN + "/" + n: b for n, b in plugin.items()}
    market[MARKETPLACE_DIR + ".agents/plugins/marketplace.json"] = encoded({
        "name": MARKETPLACE, "interface": {"displayName": "プロジェクト作業領域"},
        "plugins": [{"name": PLUGIN, "source": {"source": "local", "path": path},
                     "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                     "category": "Productivity"}]})
    market[MARKETPLACE_DIR + ".claude-plugin/marketplace.json"] = encoded({
        "name": MARKETPLACE, "owner": {"name": "Keiichiro Tsukamoto"},
        "description": "project-directory-templateの作業領域を開くプラグインの配布元",
        "plugins": [{"name": PLUGIN, "source": path, "description": manifest["description"]}]})

    package = zipped(plugin)
    dest.mkdir(parents=True, exist_ok=False)
    for name, data in zip(ASSETS, (package, package, zipped(market))):
        (dest / name).write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", help="release commit or tag")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    build(args.ref, args.output)

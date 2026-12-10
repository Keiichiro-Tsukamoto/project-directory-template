"""Build release attachments from a committed public template tree (no working files)."""
import argparse
import io
import json
import subprocess
import zipfile
from pathlib import Path


def zipped(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as out:
        for name, content in sorted(entries.items()):
            item = zipfile.ZipInfo(name)
            item.external_attr = 0o100644 << 16
            out.writestr(item, content, compress_type=zipfile.ZIP_DEFLATED)
    return data.getvalue()


def encoded(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False).encode()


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
    def files(kind, *names):
        return {n: read(".github/distribution/" + kind + "/" + n) for n in names}
    skill = "skills/pdt-workspace/"
    manifest = {"name": "pdt-workspace", "version": "2.12.0", "description": "指定された作業領域から作業を開始・再開します。"}
    cowork = files("cowork", skill+"SKILL.md")
    cowork.update({"LICENSE": read("LICENSE"), ".claude-plugin/plugin.json": encoded(manifest)})
    work = files("work", skill+"SKILL.md", skill+"scripts/initialize.sh")
    work.update({"LICENSE": read("LICENSE"), ".claude-plugin/plugin.json": encoded(manifest),
                 "plugin.json": encoded({**manifest, "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"}),
                 skill+"assets/workspace.zip": zipped(seed),
                 skill+"assets/workspace-readme.md": read(".github/project-readme.md")})
    market = {"work-marketplace/plugins/pdt-workspace/"+n: b for n,b in work.items()}
    market["work-marketplace/.agents/plugins/marketplace.json"] = encoded({
        "name": "pdt-workspace-distribution", "interface": {"displayName": "プロジェクト作業領域"},
        "plugins": [{"name": "pdt-workspace", "source": {"source":"local","path":"./plugins/pdt-workspace"},
                     "policy": {"installation":"AVAILABLE","authentication":"ON_INSTALL"}, "category":"Productivity"}]})
    cow = zipped(cowork)
    dest.mkdir(parents=True, exist_ok=False)
    for name, data in {"pdt-work-marketplace.zip": zipped(market), "pdt-workspace-cowork.plugin": cow,
                       "pdt-workspace-cowork.zip": cow}.items():
        (dest / name).write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", help="release commit or tag")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    build(args.ref, args.output)

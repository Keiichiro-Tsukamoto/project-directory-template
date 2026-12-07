"""Build installation files locally; never accesses Drive or edits an existing output."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
from uuid import uuid4

BASE = Path(__file__).resolve().parent
FOLDERS = ("/", "protocol", "protocol/v1", "protocol/v1/schemas",
           "registry", "registry/participants", "queues", "archive", "quarantine")


def prepare(mapping, out):
    if not isinstance(mapping, dict) or set(mapping) != set(FOLDERS):
        raise ValueError("必要な論理パスと実フォルダIDの対応を指定してください")
    if any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in mapping.values()):
        raise ValueError("空のIDまたは余分な空白があります")
    if len(set(mapping.values())) != len(FOLDERS):
        raise ValueError("異なる場所に同じIDが指定されています")
    out.mkdir(exist_ok=False)
    for path in FOLDERS[1:]:
        (out / path).mkdir(exist_ok=True)
    spec = out / "protocol/v1"
    shutil.copytree(BASE / "protocol/v1", spec, dirs_exist_ok=True)
    index = json.loads((BASE / "protocol.template.json").read_text(encoding="utf-8"))
    eid = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()

    def save(path, data):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def digest(path):
        return hashlib.sha256((spec / path).read_bytes()).hexdigest()

    index["exchange_id"] = eid
    for doc in index["documents"].values():
        doc["sha256"] = digest(doc["file"])
    for schema in index["schemas"].values():
        schema["sha256"] = digest(schema["path"])
    check = index["conformance"]
    check["document_sha256"] = digest(check["document"])
    save(spec / "protocol.json", index)
    common = dict(protocol=index["protocol"], version="1.0", exchange_id=eid)
    folders = {p: dict(logical_path=p, drive_file_id=mapping[p]) for p in FOLDERS}
    save(out / "registry/bindings.json", dict(common, generated_by="pdt-setup",
         generated_at=now, binding_epoch=1, root=folders["/"], folders=folders))
    save(out / "bootstrap.json", dict(common, root_name="AI-Exchange",
         created_at=now, protocol_path="protocol/v1/protocol.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder_ids", type=Path, help="今回作成したDriveフォルダIDのJSON")
    parser.add_argument("output", type=Path, help="まだ存在しないローカル出力先")
    args = parser.parse_args()
    prepare(json.loads(args.folder_ids.read_text(encoding="utf-8")), args.output)

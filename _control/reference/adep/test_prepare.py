import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from uuid import UUID

from prepare import FOLDERS, prepare


class SetupTest(unittest.TestCase):
    def test_independent_empty_exchanges(self):
        with tempfile.TemporaryDirectory() as tmp:
            ids = set()
            for name in ("first", "second"):
                mapping = {p: f"{name}-{i}" for i, p in enumerate(FOLDERS)}
                out = Path(tmp) / name
                prepare(mapping, out)
                load = lambda p: json.loads((out / p).read_text(encoding="utf-8"))
                boot = load("bootstrap.json")
                eid = boot["exchange_id"]
                self.assertEqual(UUID(eid).version, 4)
                ids.add(eid)
                index = load(boot["protocol_path"])
                bindings = load("registry/bindings.json")
                self.assertEqual(index["exchange_id"], eid)
                self.assertEqual(bindings["exchange_id"], eid)
                self.assertEqual(bindings["root"]["drive_file_id"], mapping["/"])
                self.assertEqual({k: v["drive_file_id"] for k, v in bindings["folders"].items()}, mapping)
                for path in ("queues", "registry/participants"):
                    self.assertEqual(list((out / path).iterdir()), [])
                entries = [(x["file"], x["sha256"]) for x in index["documents"].values()]
                entries += [(x["path"], x["sha256"]) for x in index["schemas"].values()]
                entries.append((index["conformance"]["document"], index["conformance"]["document_sha256"]))
                for path, digest in entries:
                    self.assertEqual(hashlib.sha256((out / "protocol/v1" / path).read_bytes()).hexdigest(), digest)
                with self.assertRaises(FileExistsError):
                    prepare(mapping, out)
                self.assertEqual(load("bootstrap.json"), boot)
            self.assertEqual(len(ids), 2)

    def test_reject_bad_bindings_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            for mapping in ({}, dict.fromkeys(FOLDERS, ""), dict.fromkeys(FOLDERS, "same")):
                with self.assertRaises(ValueError):
                    prepare(mapping, out)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

"""Only mutate in-memory test copies. Run against the pinned local register."""
import gzip
import json
import unittest
from unittest.mock import patch

import access


class AccessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dev = access.load_dev()

    def test_pair(self):
        self.assertEqual((len(self.dev), len(set(self.dev.values()))), (8192, 2401))
        entry, donor = next(iter(self.dev.items()))
        access.require_dev(self.dev, entry, donor)
        other = next(w for w in self.dev.values() if w != donor)
        raw = access.LOG / access.POOL / "bound-v12/bound-32768.csv"
        sibling = next(r["entry_key"] for r in access.rows(raw.read_bytes())
                       if r["world_key"] == donor and r["entry_key"] not in self.dev)
        for pair in [(entry, other), (entry, int(donor)), (sibling, donor), ("", donor)]:
            with self.assertRaises(PermissionError):
                access.require_dev(self.dev, *pair)

    def test_hash(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            access.pinned(access.LOG / access.HOLDS, "0" * 64)

    def test_original_protection(self):
        roles = json.loads(gzip.decompress((access.LOG / access.NIGHT / "roles.gz").read_bytes()))
        roster = json.loads(gzip.decompress((access.LOG / "combat-deep-1/run01/roster.gz").read_bytes()))
        allowed = access.identities(roles, roster["worlds"])
        self.assertTrue(set(allowed).isdisjoint(r[3] for r in roles["do_not_open"]))
        roles["unknown"] = []
        with self.assertRaisesRegex(ValueError, "role schema"):
            access.identities(roles, roster["worlds"])

    def test_semantics_after_digest(self):
        original = access.pinned
        donor = next(iter(self.dev.values()))
        for name, message in [("holds-v2.txt", "role mismatch"),
                              ("roles-v2.csv", "role mismatch"),
                              ("roles.gz", "ambiguous donor")]:
            def inject(path, sha):
                data = original(path, sha)
                if path.name != name:
                    return data
                if name == "holds-v2.txt":
                    return donor.encode()
                if name == "roles-v2.csv":
                    return data.replace(b"DEV_ONLY", b"UNKNOWN", 1)
                roles = json.loads(gzip.decompress(data))
                roles["do_not_open"][0][2] = int(donor)
                return gzip.compress(json.dumps(roles).encode())

            with self.subTest(name=name), patch.object(access, "pinned", inject):
                with self.assertRaisesRegex(ValueError, message):
                    access.load_dev()


if __name__ == "__main__":
    unittest.main()

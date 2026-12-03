"""The wave studies' data as release assets: the fetch with its checks, the build's refusals, and the
manifest in the repository. None of these tests needs the archives themselves."""
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
import wave_data as wd  # noqa: E402

FETCH = os.path.join(HERE, "tools", "fetch-wave-data.py")
BUILD = os.path.join(HERE, "tools", "build-wave-data.py")


def write(path, text, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as f:
        f.write(text)


class Base(unittest.TestCase):
    STUDY = "connection-churn"

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        self.tree = os.path.join(self.d, "tree")
        root = os.path.join(self.tree, self.STUDY)
        write(os.path.join(root, "e-plain", "legs.jsonl"), '{"leg_id": "r01-s-ka", "cycles": 5}\n')
        write(os.path.join(root, "tables.md"), "| Row | n |\n")
        self.assets = os.path.join(self.d, "assets")
        os.makedirs(self.assets)
        self.members = [("README.md", os.path.join(HERE, "docs", "wave-data", "README.md"))] + [
            (self.STUDY + "/" + r, os.path.join(root, r)) for r in wd.tree_files(root)]
        self.asset = os.path.join(self.assets, wd.ASSET % self.STUDY)
        wd.write_archive(self.asset, self.members)
        self.manifest = os.path.join(self.d, "manifest")
        self.sums = os.path.join(self.d, "sums")
        with open(self.manifest, "w") as f:
            f.write("# comment\n")
            for arc, src in self.members:
                f.write("%s  %d  %s  %s\n" % (wd.sha256_file(src), os.path.getsize(src), self.STUDY, arc))
        with open(self.sums, "w") as f:
            f.write("%s  %s\n" % (wd.sha256_file(self.asset), os.path.basename(self.asset)))
        self.dest = os.path.join(self.d, "dest")

    def fetch(self, *args):
        return subprocess.run([sys.executable, FETCH, "--manifest", self.manifest, "--sums", self.sums,
                               "--dest", self.dest] + list(args), capture_output=True, text=True)

    def build(self, *args):
        return subprocess.run([sys.executable, BUILD, self.tree, os.path.join(self.d, "out"), "--study", self.STUDY]
                              + list(args), capture_output=True, text=True)


class FetchTest(Base):
    def test_fetch_from_a_directory_and_verify(self):
        r = self.fetch("--from", self.assets)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("3 files of 1 studies checked against the manifest, 0 problems", r.stdout)
        self.assertEqual(self.fetch("--verify").returncode, 0)
        write(os.path.join(self.dest, self.STUDY, "tables.md"), "changed\n", "a")
        r = self.fetch("--verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("differs from the manifest: connection-churn/tables.md", r.stdout)

    def test_a_changed_archive_is_not_unpacked(self):
        with open(self.asset, "ab") as f:
            f.write(b"x")
        r = self.fetch("--from", self.assets)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("data/wave-data.SHA256SUMS; nothing unpacked", r.stderr)
        self.assertFalse(os.path.exists(self.dest))

    def test_a_member_outside_the_manifest_is_refused(self):
        evil = os.path.join(self.d, "evil.txt")
        write(evil, "x")
        wd.write_archive(self.asset, self.members + [("../escape.txt", evil)])
        with open(self.sums, "w") as f:
            f.write("%s  %s\n" % (wd.sha256_file(self.asset), os.path.basename(self.asset)))
        r = self.fetch("--from", self.assets)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unexpected member", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.d, "escape.txt")))

    def test_absent_asset_and_unknown_study(self):
        os.remove(self.asset)
        r = self.fetch("--from", self.assets)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("is skipped", r.stdout)
        r = self.fetch("--from", self.assets, self.STUDY)
        self.assertIn("not at", r.stderr)
        self.assertIn("unknown study", self.fetch("--from", self.assets, "nope").stderr)

    def test_tag_selects_a_release(self):
        r = self.fetch("--tag", "waves-2026-11b", "--from", self.assets)
        self.assertNotEqual(r.returncode, 0)          # the synthetic manifest has no study of that release
        self.assertIn("no study", r.stderr)
        r = self.fetch("--tag", "waves-2026-11", "--from", self.assets)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("unknown tag", self.fetch("--tag", "nope").stderr)

    def test_list_names_the_wave(self):
        out = self.fetch("--list").stdout
        self.assertIn("connection-churn     wave 3", out)
        self.assertIn(wd.ASSET % self.STUDY, out)


class BuildTest(Base):
    def test_a_clean_tree_builds_and_nothing_in_the_repository_changes(self):
        before = {p: wd.sha256_file(p) for p in wd.manifests() + [wd.SUMS]}
        r = self.build()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = os.path.join(self.d, "out")
        self.assertEqual(sorted(os.listdir(out)), ["SHA256SUMS", wd.ASSET % self.STUDY])
        with tarfile.open(os.path.join(out, wd.ASSET % self.STUDY)) as tar:
            names = tar.getnames()
        self.assertEqual(names[:2], ["README.md", "WHAT-WAS-CHANGED.md"])
        self.assertIn("connection-churn/e-plain/legs.jsonl", names)
        self.assertEqual({p: wd.sha256_file(p) for p in wd.manifests() + [wd.SUMS]}, before)

    def test_a_home_path_is_refused(self):
        write(os.path.join(self.tree, self.STUDY, "queue.log"), "cd /home/bob/epl\n")
        r = self.build()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("connection-churn/queue.log would change", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.d, "out", wd.ASSET % self.STUDY)))

    def test_keys_and_certificates_are_refused(self):
        head = "-----BEGIN " + "PRIVATE KEY-----\nMII\n"
        for rel, text in (("e-tls/certs/ecdsa-p256.crt", "x\n"), ("e-tls/server.key", "x\n"),
                          ("e-tls/log.txt", "loaded\n" + head)):
            d = os.path.join(self.tree, self.STUDY)
            write(os.path.join(d, rel), text)
            r = self.build()
            self.assertNotEqual(r.returncode, 0, rel)
            self.assertTrue("certificate or key file" in r.stderr or "holds a private key" in r.stderr, r.stderr)
            shutil.rmtree(os.path.join(d, "e-tls"))
        self.assertEqual(self.build().returncode, 0)

    def test_a_private_name_is_refused_when_given(self):
        write(os.path.join(self.tree, self.STUDY, "ls.txt"), "-rw------- 1 bob bob 10 lbr-1.data\n")
        names = os.path.join(self.d, "names.txt")
        write(names, "bob=user\n")
        self.assertEqual(self.build().returncode, 0)          # the name is private: only the file knows it
        r = self.build("--names-file", names)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ls.txt would change", r.stderr)

    def test_binary_files_only_where_allowed(self):
        d = os.path.join(self.tree, self.STUDY)
        write(os.path.join(d, "f2-grpc", "origin", "www", "_grpc", "g.grpc"), b"\x00\x00\x00\x00\x05abcde", "wb")
        self.assertEqual(self.build().returncode, 0)
        write(os.path.join(d, "blob.bin"), b"\x00\x01\x02", "wb")
        r = self.build()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("blob.bin is not text", r.stderr)


class SecondReleaseBuildTest(Base):
    STUDY = "http3"

    def test_its_readme_sits_in_the_study_directory(self):
        r = self.build()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = os.path.join(self.d, "out")
        self.assertEqual(sorted(os.listdir(out)), ["SHA256SUMS", "waves-2026-11b-data-http3.tar.gz"])
        with tarfile.open(os.path.join(out, "waves-2026-11b-data-http3.tar.gz")) as tar:
            names = tar.getnames()
        self.assertIn("http3/README.md", names)
        self.assertIn("http3/WHAT-WAS-CHANGED.md", names)
        self.assertNotIn("README.md", names)

    def test_a_tree_file_at_a_top_file_name_is_refused(self):
        write(os.path.join(self.tree, self.STUDY, "README.md"), "mine\n")
        r = self.build()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("takes from docs/", r.stderr)


class RepositoryListsTest(unittest.TestCase):
    """What git keeps about the archives is consistent with itself and with the docs."""

    def setUp(self):
        self.manifest = wd.read_manifest()
        self.sums = wd.read_sums()

    def test_one_asset_per_study(self):
        self.assertEqual(sorted(self.sums), sorted(wd.asset(s) for s in wd.STUDIES))
        self.assertEqual({m[2] for m in self.manifest}, set(wd.STUDIES))
        for h in list(self.sums.values()) + [m[0] for m in self.manifest]:
            self.assertRegex(h, "^[0-9a-f]{64}$")

    def test_paths_are_inside_their_study_or_the_two_top_files(self):
        for _, _, study, rel in self.manifest:
            top = {dst for _, dst in wd.top_files(study)}
            self.assertTrue(rel in top or rel.startswith(study + "/"), rel)
            self.assertNotIn("..", rel.split("/"))

    def test_no_key_or_certificate_in_the_archives(self):
        for _, _, _, rel in self.manifest:
            parts = rel.split("/")
            self.assertNotIn("certs", parts[:-1], rel)
            self.assertFalse(parts[-1].endswith((".key", ".pem", ".crt", ".p12", ".data")), rel)

    def test_top_files_are_the_ones_in_the_repository(self):
        for study in wd.STUDIES:
            for src, dst in wd.top_files(study):
                want = wd.sha256_file(os.path.join(HERE, src))
                got = {m[0] for m in self.manifest if m[3] == dst and m[2] == study}
                self.assertEqual(got, {want}, "%s changed after the archives were built: build them again" % src)

    def test_the_first_release_is_unchanged_by_the_second(self):
        # a published release keeps its bytes: its archives' checksums stay what they were published with
        first = {"waves-2026-11-data-code-layout.tar.gz": "a5e56f6209a59e7bfa106b525bb7c4a9d9c3d04406c264f36a6d98ebcfa893f7",
                 "waves-2026-11-data-connection-churn.tar.gz": "9f6d79dbe6e03fe8563901e53374142c57f7196aa03a744cdfb7c3016758ff79",
                 "waves-2026-11-data-ext-proc-xds.tar.gz": "257b7b4bcf86815324e85c0110e15a0527f81e6d0d0c7887c2b8015be99f0ee5",
                 "waves-2026-11-data-statsd-batching.tar.gz": "16732dc00e06811e1a8aba41d443fdcf0d67e3393a4a65d89c5f1d5331f3822a",
                 "waves-2026-11-data-topdown.tar.gz": "6a29af2f107f0c513912200cbe2ce60fbfa4efcd446cacc8017454e30d759199",
                 "waves-2026-11-data-upstream-protocols.tar.gz": "4a585966ddd92d8bae559ab9e32e67d4c13ffee9892a79a72c45e36cb7675e7c"}
        self.assertEqual({k: v for k, v in self.sums.items() if k.startswith("waves-2026-11-data-")}, first)

    def test_each_study_has_its_release(self):
        self.assertEqual(wd.asset("http3"), "waves-2026-11b-data-http3.tar.gz")
        self.assertEqual(wd.base_url("http3"), "https://github.com/We-Amp/envoy-price-list/releases/download/waves-2026-11b/")
        self.assertEqual(wd.asset("topdown"), "waves-2026-11-data-topdown.tar.gz")
        self.assertEqual(set(wd.TAG_OF.values()) | {wd.TAG}, set(wd.TOP_FILES_OF))
        self.assertEqual(wd.asset("arm-metal-layout"), "waves-2026-11c-data-arm-metal-layout.tar.gz")
        self.assertEqual(wd.top_files("mitigations")[0][1], "mitigations/README.md")

    def test_no_manifest_file_over_1_mb(self):
        for p in wd.manifests():
            self.assertLess(os.path.getsize(p), 1000000, p)

    def test_the_second_release_is_unchanged_by_the_third(self):
        self.assertEqual(self.sums.get("waves-2026-11b-data-http3.tar.gz"),
                         "f422feb18ecf5265588d2a9c0703d9925e0e3e2a489841457bec6fe9f28590d2")

    def test_the_third_release_is_unchanged_by_the_fourth(self):
        want = {"waves-2026-11c-data-mitigations.tar.gz": "f6f965a7009f8fafc4de89314badbe75f48ca631a3f36f2c0d2951b9a61b2373",
                "waves-2026-11c-data-mitigations-cloud.tar.gz": "00691c641568b37260d940ed1a62be42fc15dde5dddd2e436f4c8d4d1a234ab2",
                "waves-2026-11c-data-arm-vm-layout.tar.gz": "e483e80a86e44f19ca1f8ad5b370676c55a92816cabfd3dc5bd8086a9625042a",
                "waves-2026-11c-data-arm-metal-layout.tar.gz": "2b908558f090f8b651f428f59102600794714ef31c63ba87e5779f41e7d2731a"}
        self.assertEqual({k: self.sums.get(k) for k in want}, want)
        self.assertEqual(wd.asset("second-hop"), "waves-2026-11d-data-second-hop.tar.gz")
        self.assertEqual(wd.top_files("http3-receive")[1][1], "http3-receive/WHAT-WAS-CHANGED.md")

    def test_the_fourth_release_is_unchanged_by_the_fifth(self):
        want = {"waves-2026-11d-data-bodies-streams.tar.gz": "51645ff7d74fb89facd5faf4a9f9c3eb976b6e950b092d33987ff07e2f7ec9ec",
                "waves-2026-11d-data-chunked-copy.tar.gz": "d0f5bc46ba6d9368eff553bd82e2fda11c163c4fb406a8bc9d798c0f1ba8e200",
                "waves-2026-11d-data-feature-stack.tar.gz": "aaebe94a417621bfa4ac8b5cc799d868bc7420c96991bddd2b709f1c6c5a9a61",
                "waves-2026-11d-data-http3-receive.tar.gz": "744d5f19d6da95f385ee71ebbcb0446bdb58a849727ab67f163ff51670b577bf",
                "waves-2026-11d-data-relay-syscalls.tar.gz": "4a9db293966c3e777c8cbe37aff1eaf89a415e2ef54605bf379b4d1bc98588a0",
                "waves-2026-11d-data-second-hop.tar.gz": "bba5a7dd888eb1a14ff1cb28f55d8fdeac1b3f925406ba362115666d9ebf8028",
                "waves-2026-11d-data-tests-profile-integration.tar.gz": "54510723c6443f4534e2c34a0e7b841aef97357ad34425c60d6cd2937fa125ec",
                "waves-2026-11d-data-tracing-tests-profile.tar.gz": "58b254f8bb06c94a58ad07a810e27bd932b7e604da1f416ae290edfb93d93565"}
        self.assertEqual({k: self.sums.get(k) for k in want}, want)
        self.assertEqual(wd.asset("config-settings-c1"), "t2-2026-11-data-config-settings-c1.tar.gz")
        self.assertEqual(wd.top_files("config-settings-rows"), [("docs/wave-data/t2-2026-11/README.md",
                                                                 "config-settings-rows/README.md")])

    def test_the_fifth_release_is_unchanged_by_the_sixth(self):
        want = {"t2-2026-11-data-config-settings-c1.tar.gz": "3fc1628a3c01dab331812e37a77e2a993a4af2ebaeaa5a484856b82cbe83068c",
                "t2-2026-11-data-config-settings-c2.tar.gz": "14c70cb5633928ddafa61af55cbd82345780cd6b6e7e684ee90075c173f2161c",
                "t2-2026-11-data-config-settings-rows.tar.gz": "1bd7caa99cd284e8a7c5c9c71645585eb417b64d5ffa6037e93dfa4be4f2aedd"}
        self.assertEqual({k: self.sums.get(k) for k in want}, want)
        self.assertEqual(wd.asset("worker-balance-rates-d1"), "t15-2026-11-data-worker-balance-rates-d1.tar.gz")
        self.assertEqual(wd.top_files("worker-balance-rates-rows"), [("docs/wave-data/t15-2026-11/README.md",
                                                                      "worker-balance-rates-rows/README.md")])

    def test_the_sixth_release_is_unchanged_by_the_seventh(self):
        want = {"t15-2026-11-data-worker-balance-rates-d1.tar.gz": "8249a6f04ea5ec3d15cd70a98bb0511ef1b086eaaef6e5320c154a99d350b5e7",
                "t15-2026-11-data-worker-balance-rates-d2.tar.gz": "c11a28bf9875fea60e548b0570fd33aab6cd6d333d9a3317e0b1dec45035e016",
                "t15-2026-11-data-worker-balance-rates-rows.tar.gz": "0aff97f5ccf6134355141b813db6faacc4ea8c2d169ec05f504ecb0cd0485a6b"}
        self.assertEqual({k: self.sums.get(k) for k in want}, want)
        self.assertEqual(wd.asset("otel-restart"), "sb-otel-2026-11-data-otel-restart.tar.gz")
        self.assertEqual(wd.top_files("otel-restart"), [("docs/wave-data/sb-otel-2026-11/README.md",
                                                         "otel-restart/README.md")])

    def test_the_seventh_release_is_unchanged_by_the_eighth(self):
        want = {"sb-otel-2026-11-data-otel-restart.tar.gz": "d7ff25d7694308ea4fe2426548f8ee2ac3622c4626d00bfca6408544ae76c63d"}
        self.assertEqual({k: self.sums.get(k) for k in want}, want)
        for study in ("worker-count-limit-2cpu", "worker-count-limit-1p5cpu", "worker-count-limit-rows"):
            self.assertEqual(wd.asset(study), "t7-2026-12-data-%s.tar.gz" % study)
            self.assertEqual(wd.top_files(study), [("docs/wave-data/t7-2026-12/README.md", study + "/README.md")])

    def test_tables_in_git_are_the_ones_in_the_archives(self):
        by = {m[3]: m[0] for m in self.manifest}
        root = os.path.join(HERE, "docs", "wave-tables")
        files = wd.tree_files(root)
        self.assertGreaterEqual(len(files), 12)
        for rel in files:
            self.assertEqual(wd.sha256_file(os.path.join(root, rel)), by.get(rel), rel)

    def test_every_study_has_its_example_directory_and_a_docs_section(self):
        with open(os.path.join(HERE, "docs", "wave-studies.md")) as f:
            doc = f.read()
        for study, (_, _, ex) in wd.STUDIES.items():
            if ex is not None:  # None: the configs and scripts are not in this repository
                self.assertTrue(os.path.isfile(os.path.join(HERE, ex, "README.md")), ex)
            self.assertIn("(`%s`)" % study, doc)

    def test_the_data_directory_is_ignored_by_git(self):
        with open(os.path.join(HERE, ".gitignore")) as f:
            self.assertIn("data/waves/", f.read().split())


if __name__ == "__main__":
    unittest.main()

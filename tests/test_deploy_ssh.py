import hashlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def load_module(name, filename):
    path = Path(__file__).resolve().parents[1] / "deploy" / "ssh" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipIf(sys.platform == "win32", "POSIX deployment transport")
class DeploymentTransportTests(unittest.TestCase):
    def setUp(self):
        self.receiver = load_module("deployment_receiver", "receive-release.py")
        self.wrapper = load_module("deployment_wrapper", "activate-upload.py")

    def transfer(self, payload, digest=None):
        reader, writer = os.pipe()
        try:
            os.write(writer, payload)
            os.close(writer)
            writer = None
            output = io.BytesIO()
            self.receiver.receive(
                reader, output, digest or hashlib.sha256(payload).hexdigest(), timeout=1
            )
            return output.getvalue()
        finally:
            os.close(reader)
            if writer is not None:
                os.close(writer)

    def test_upload_preserves_bytes_and_checks_digest(self):
        self.assertEqual(self.transfer(b"release archive"), b"release archive")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            self.transfer(b"release archive", "0" * 64)

    def test_empty_or_oversized_upload_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            self.transfer(b"")
        with patch.object(self.receiver, "MAX_BYTES", 3):
            with self.assertRaisesRegex(ValueError, "upload limit"):
                self.transfer(b"four")

    def test_stalled_upload_times_out(self):
        reader, writer = os.pipe()
        try:
            with self.assertRaisesRegex(ValueError, "timed out"):
                self.receiver.receive(reader, io.BytesIO(), "0" * 64, timeout=0.01)
        finally:
            os.close(reader)
            os.close(writer)

    def test_forced_command_rejects_shells_and_injected_arguments(self):
        for command in (
            "bash",
            "scp -t /tmp/file",
            "internal-sftp",
            "deploy ../file digest",
            "deploy " + "a" * 40 + " " + "b" * 64 + "; id",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.receiver.COMMAND.fullmatch(command))

    def run_wrapper(self, incoming, store, digest):
        sha = "a" * 40
        with (
            patch.object(self.wrapper, "INCOMING", incoming),
            patch.object(self.wrapper, "STORE", store),
            patch.object(self.wrapper.os, "geteuid", return_value=0),
            patch.object(
                self.wrapper.pwd, "getpwnam", return_value=SimpleNamespace(pw_uid=os.getuid())
            ),
            patch.object(sys, "argv", ["activate-upload.py", sha, digest]),
            patch.object(self.wrapper.subprocess, "run") as activate,
        ):
            self.wrapper.main()
            return activate

    def test_wrapper_stages_verified_bytes_before_activation(self):
        with tempfile.TemporaryDirectory() as directory:
            incoming, store = Path(directory) / "incoming", Path(directory) / "store"
            incoming.mkdir()
            store.mkdir()
            payload = b"verified release"
            source = incoming / ("a" * 40 + ".tar.gz")
            source.write_bytes(payload)
            source.chmod(0o600)
            digest = hashlib.sha256(payload).hexdigest()
            activate = self.run_wrapper(incoming, store, digest)
            arguments = activate.call_args.args[0]
            self.assertEqual(Path(arguments[1]).read_bytes(), payload)
            self.assertEqual(arguments[2], "a" * 40)

    def test_wrapper_rejects_symlink_and_incorrect_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            incoming, store = Path(directory) / "incoming", Path(directory) / "store"
            incoming.mkdir()
            store.mkdir()
            actual = Path(directory) / "actual"
            actual.write_bytes(b"release")
            source = incoming / ("a" * 40 + ".tar.gz")
            source.symlink_to(actual)
            with self.assertRaises(OSError):
                self.run_wrapper(incoming, store, "0" * 64)
            source.unlink()
            source.write_bytes(b"release")
            source.chmod(0o600)
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                self.run_wrapper(incoming, store, "0" * 64)
            self.assertEqual(list(store.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

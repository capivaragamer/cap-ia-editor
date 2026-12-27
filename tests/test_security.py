"""Checkpoint do BEATs: nunca executar pickle de um arquivo que não foi verificado."""
import pickle
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai import beats


class FakeTorch:
    def __init__(self, safe_works):
        self.safe_works = safe_works
        self.calls = []

    def load(self, path, map_location=None, weights_only=False):
        self.calls.append(weights_only)
        if weights_only and not self.safe_works:
            raise pickle.UnpicklingError("Weights only load failed")
        return {"cfg": {}, "model": {}}


class BeatsCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.file = Path(tempfile.mkdtemp()) / "ckpt.pt"
        self.file.write_bytes(b"conteudo qualquer")

    def test_safe_mode_is_tried_first_and_is_enough(self):
        torch = FakeTorch(safe_works=True)
        beats._load_checkpoint(torch, self.file)
        self.assertEqual(torch.calls, [True])

    def test_unverified_file_is_never_loaded_with_pickle(self):
        torch = FakeTorch(safe_works=False)
        with self.assertRaises(RuntimeError):
            beats._load_checkpoint(torch, self.file)
        self.assertEqual(torch.calls, [True])

    def test_pickle_fallback_only_for_the_official_checkpoint(self):
        torch = FakeTorch(safe_works=False)
        with patch.object(beats, "CHECKPOINT_SHA256", beats._sha256(self.file)):
            beats._load_checkpoint(torch, self.file)
        self.assertEqual(torch.calls, [True, False])


if __name__ == "__main__":
    unittest.main()

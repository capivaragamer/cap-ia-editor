"""Detecção de cortes (PySceneDetect): cancelamento e compatibilidade entre versões."""
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from analysis import scenes
from app.tasks import CancelToken, Cancelled


class FakeVideo:
    closed = False

    def close(self):
        self.closed = True


class BlockingManager:
    """Finge uma leitura longa: só termina quando stop() é chamado (ou após 5 s, para o teste não travar)."""

    def __init__(self):
        self._stop = threading.Event()

    def add_detector(self, detector):
        pass

    def detect_scenes(self, video, show_progress=False, frame_skip=0):
        self._stop.wait(5.0)
        return 0

    def stop(self):
        self._stop.set()

    def get_scene_list(self, start_in_scene=False):
        return []


class SceneCancelTests(unittest.TestCase):
    def test_cancel_stops_a_long_detection_quickly(self):
        token = CancelToken()
        video = FakeVideo()
        threading.Timer(0.2, token.cancel).start()
        t0 = time.time()
        with patch("scenedetect.open_video", return_value=video), patch("scenedetect.SceneManager", BlockingManager):
            with self.assertRaises(Cancelled):
                scenes.detect_scene_cuts("video.mp4", token=token)
        self.assertLess(time.time() - t0, 3.0)
        self.assertTrue(video.closed)

    def test_already_cancelled_token_does_not_even_open_the_video(self):
        token = CancelToken()
        token.cancel()
        with patch("scenedetect.open_video") as opened:
            with self.assertRaises(Cancelled):
                scenes.detect_scene_cuts("video.mp4", token=token)
        opened.assert_not_called()

    def test_timecode_without_seconds_attribute_still_works(self):
        # PySceneDetect 0.6 não tem FrameTimecode.seconds (só get_seconds()).
        self.assertEqual(scenes._seconds(SimpleNamespace(get_seconds=lambda: 4.5)), 4.5)
        self.assertEqual(scenes._seconds(SimpleNamespace(seconds=2.0)), 2.0)


if __name__ == "__main__":
    unittest.main()

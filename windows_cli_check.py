"""Windows CLI lookup and Studio failure reporting, without launching Tk."""
import os
from concurrent.futures import Future
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from studio import Studio
from studio_core import windows_inkstitch


@unittest.skipUnless(os.name == "nt", "Windows only")
class Lookup(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, PATH="")
        env.start()
        self.addCleanup(env.stop)
        for key in ("INKSTITCH_CLI", "INKSCAPE_PROFILE_DIR", "APPDATA"):
            os.environ.pop(key, None)
        self.root = Path.cwd() / "output" / ("測試 CLI " + uuid4().hex)
        self.project = self.root / "work/05"

    def fixture(self, relative):
        path = self.root / relative
        for parent in reversed(path.parents):
            if parent == self.root or self.root in parent.parents:
                if not parent.exists():
                    parent.mkdir(parents=True)
                    self.addCleanup(parent.rmdir)
        path.touch()
        self.addCleanup(path.unlink)
        return path

    def test_priority(self):
        app = self.fixture("資料/inkscape/extensions/inkstitch/bin/inkstitch.exe")
        os.environ["APPDATA"] = str(self.root / "資料")
        self.assertEqual(windows_inkstitch(self.project), str(app))
        binary = self.fixture("bin/inkstitch.exe")
        os.environ["PATH"] = str(binary.parent)
        self.assertEqual(windows_inkstitch(self.project), str(binary))
        custom = self.fixture("自訂/custom.exe")
        os.environ["INKSTITCH_CLI"] = str(custom)
        self.assertEqual(windows_inkstitch(self.project), str(custom))
        self.assertEqual(os.environ["INKSTITCH_CLI"], str(custom))
        self.assertNotIn("INKSCAPE_PROFILE_DIR", os.environ)

    def test_ancestor(self):
        binary = self.fixture("tools/inkscape-profile/extensions/inkstitch/bin/inkstitch.exe")
        self.assertEqual(windows_inkstitch(self.project), str(binary))
        self.assertEqual(os.environ["INKSCAPE_PROFILE_DIR"], str(binary.parents[3]))
        os.environ["INKSCAPE_PROFILE_DIR"] = "custom"
        windows_inkstitch(self.project)
        self.assertEqual(os.environ["INKSCAPE_PROFILE_DIR"], "custom")

    def test_missing(self):
        # Complete the real render callback synchronously, with no Tk window.
        app = Mock(busy=False, parts=None, cache=None, buttons={"重算預覽": Mock()})
        app.doc = {"objects": [{"kind": "run"}]}
        app.temp.name = str(self.root)
        app.preview = lambda done: Studio.preview(app, done)
        app.calculate = lambda doc, folder: Studio.calculate(app, doc, folder)

        def submit(fn, *args):
            job = Future()
            with patch.object(Path, "is_file", return_value=False):
                with self.assertRaisesRegex(FileNotFoundError, "找不到 Ink/Stitch") as exc:
                    fn(*args)
            job.set_exception(exc.exception)
            return job

        app.pool.submit.side_effect = submit
        Studio.output(app)
        self.assertIn("找不到 Ink/Stitch", app.tell.call_args.args[0])
        self.assertFalse(app.busy)


if __name__ == "__main__":
    unittest.main()

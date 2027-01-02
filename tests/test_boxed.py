import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOG = "x = []\ntry:\n    while len(x) < 20: x.append(bytearray(50 * 2 ** 20))\nexcept MemoryError: pass\nprint(len(x))"


@unittest.skipUnless(sys.platform == "win32", "only for Windows")
class Boxed(unittest.TestCase):
    def test_memory_is_limited_also_for_what_it_starts(self):
        child = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {HOG!r}])"
        said = subprocess.run([sys.executable, str(ROOT / "tools/boxed.py"), "--gb", "0.4", sys.executable, "-c", child], capture_output=True, text=True)
        self.assertLess(int(said.stdout), 9)
        self.assertEqual(said.returncode, 0)


if __name__ == "__main__":
    unittest.main()

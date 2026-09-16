import importlib.util
import inspect
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "skills" / "build-random-ground-material" / "scripts" / "build_random_ground_material.py"
SPEC = importlib.util.spec_from_file_location("build_random_ground_material", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TextureDiscoveryTest(unittest.TestCase):
    def test_discovers_complete_sets_and_rejects_incomplete_sets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for number in ("1", "2"):
                folder = root / number
                folder.mkdir()
                for suffix in ("Basecolor", "Normal", "Specularroughness", "Geometrydisplacement"):
                    (folder / f"{number}_{suffix}.png").touch()
                (folder / f"{number}_Emissioncolor.png").touch()
            sets = MODULE.discover_texture_sets(root)
            self.assertEqual([item["name"] for item in sets], ["1", "2"])
            self.assertEqual(set(sets[0]["files"]), set(MODULE.CHANNELS))
            self.assertEqual(MODULE._validate_mask_math(4)["max_sum_error"], 0.0)
            self.assertEqual(inspect.signature(MODULE.build_random_ground_material).parameters["edge_noise"].default, 0.4)
            self.assertEqual(MODULE.PREVIEW_COLORS, ((1.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.0, 1.0), (0.0, 0.0, 1.0, 1.0), (1.0, 1.0, 0.0, 1.0)))
            self.assertEqual(MODULE.MATERIAL_LAYOUT_OVERRIDES["RGM Mask Preview"], (-844.865, 723.114))
            (root / "2" / "2_Normal.png").unlink()
            with self.assertRaisesRegex(RuntimeError, "2: Normal"):
                MODULE.discover_texture_sets(root)


if __name__ == "__main__":
    unittest.main()

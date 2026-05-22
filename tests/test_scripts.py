from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN_ROOT / "scripts"


class ScriptTests(unittest.TestCase):
    def run_script(
        self,
        tmp_path: Path,
        script: str,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            cwd=tmp_path,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_scaffold_test_structure_creates_pytest_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            result = self.run_script(
                tmp_path, "scaffold_test_structure.py", "--root", str(tmp_path)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (tmp_path / "tests" / "conftest.py").read_text(),
                'pytest_plugins = ["tests.fixtures"]\n',
            )
            self.assertTrue((tmp_path / "tests" / "fixtures" / "__init__.py").exists())
            self.assertTrue(
                (tmp_path / "tests" / "fixtures" / "entities" / "__init__.py").exists()
            )
            self.assertTrue(
                (tmp_path / "tests" / "fixtures" / "containers" / "__init__.py").exists()
            )
            self.assertTrue((tmp_path / "tests" / "unit").is_dir())
            self.assertTrue((tmp_path / "tests" / "integration").is_dir())

    def test_create_test_module_writes_marked_aaa_template(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self.run_script(tmp_path, "scaffold_test_structure.py", "--root", str(tmp_path))

            result = self.run_script(
                tmp_path,
                "create_test_module.py",
                "--root",
                str(tmp_path),
                "--kind",
                "integration",
                "--entity",
                "annotation",
                "--action",
                "get",
                "--case",
                "act",
                "--marker",
                "annotation",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            test_file = tmp_path / "tests" / "integration" / "annotation" / "get" / "act.py"
            content = test_file.read_text()
            self.assertIn("@pytest.mark.integration", content)
            self.assertIn("@pytest.mark.annotation", content)
            self.assertIn("async def test_get_annotation_scenario() -> None:", content)
            self.assertIn("# Arrange", content)
            self.assertIn("# Act", content)
            self.assertIn("# Assert", content)

    def test_create_entity_factory_writes_factory_and_registers_plugin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self.run_script(tmp_path, "scaffold_test_structure.py", "--root", str(tmp_path))

            result = self.run_script(
                tmp_path,
                "create_entity_factory.py",
                "--root",
                str(tmp_path),
                "--model",
                "Annotation",
                "--import-from",
                "src.models",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            factory_file = tmp_path / "tests" / "fixtures" / "entities" / "annotation.py"
            content = factory_file.read_text()
            self.assertIn(
                "from polyfactory.factories.pydantic_factory import ModelFactory", content
            )
            self.assertIn("from src.models import Annotation", content)
            self.assertIn("class AnnotationFactory(ModelFactory[Annotation]):", content)
            self.assertIn("def annotation_factory() -> type[AnnotationFactory]:", content)
            init_content = (
                tmp_path / "tests" / "fixtures" / "entities" / "__init__.py"
            ).read_text()
            self.assertIn('"tests.fixtures.entities.annotation"', init_content)

    def test_validate_test_layout_reports_missing_business_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            test_dir = tmp_path / "tests" / "unit" / "annotation"
            test_dir.mkdir(parents=True)
            (test_dir / "test_missing_marker.py").write_text(
                "import pytest\n\n"
                "@pytest.mark.unit\n"
                "def test_missing_business_marker() -> None:\n"
                "    assert True\n"
            )

            result = self.run_script(
                tmp_path, "validate_test_layout.py", "--root", str(tmp_path)
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn("missing business marker", result.stdout)
            self.assertIn("test_missing_marker.py", result.stdout)


if __name__ == "__main__":
    unittest.main()

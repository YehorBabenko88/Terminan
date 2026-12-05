import pathlib
import tempfile
import shutil
import zipapp
root = pathlib.Path(__file__).resolve().parents[1]
out = root / "dist"
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    stage = pathlib.Path(tmp)
    shutil.copytree(root / "terminan", stage / "terminan",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (stage / "__main__.py").write_text("from terminan.server import run\nrun()\n", encoding="utf-8")
    zipapp.create_archive(stage, out / "terminan.pyz", compressed=True)

"""Build a reproducible Python zipapp from the exact runtime source bytes."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED

root = Path(__file__).resolve().parents[1]
out = root / 'dist'
out.mkdir(exist_ok=True)
entries = {'__main__.py': b'from terminan.server import run\nrun()\n'}
for path in (root / 'terminan').rglob('*'):
    relative = path.relative_to(root)
    if '__pycache__' in relative.parts or path.suffix == '.pyc':
        continue
    if path.is_symlink():
        raise ValueError(f'Symlink not supported: {relative}')
    if path.is_file():
        entries[relative.as_posix()] = path.read_bytes()
with ZipFile(out / 'terminan.pyz', 'w', compression=ZIP_STORED) as archive:
    for name, payload in sorted(entries.items()):
        info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        archive.writestr(info, payload)

"""Pack JWL_Encounters_Compat into Packages/JWL_Encounters_Compat.pak and .zip. Run generate.py first.

Usage: python build.py
"""
import shutil
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

from config import MODULE, ROOT, SOURCE, setting

DIVINE = setting('divine')


def divine(*args):
    result = subprocess.run([str(DIVINE), '-g', 'bg3', *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f'ERROR: Divine failed:\n{result.stdout}{result.stderr}')
    return result.stdout


def main():
    staging, packages = ROOT / 'Staging', ROOT / 'Packages'
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(SOURCE, staging)
    for lsx in sorted((staging / 'Public' / MODULE / 'RootTemplates').glob('*.lsx')):
        lsf = lsx.with_suffix('.lsf')
        divine('-a', 'convert-resource', '-s', lsx, '-d', lsf)
        if not lsf.is_file():
            raise SystemExit(f'ERROR: {lsf.name} was not created')
        lsx.unlink()
    packages.mkdir(exist_ok=True)
    pak = packages / f'{MODULE}.pak'
    pak.unlink(missing_ok=True)
    divine('-a', 'create-package', '-c', 'lz4', '-s', staging, '-d', pak)
    listing = divine('-a', 'list-package', '-s', pak)
    packed = {line.split('\t')[0].strip().replace('\\', '/') for line in listing.splitlines()}
    missing = {p.relative_to(staging).as_posix() for p in staging.rglob('*') if p.is_file()} - packed
    if missing:
        raise SystemExit(f'ERROR: not packed: {sorted(missing)}')
    with ZipFile(pak.with_suffix('.zip'), 'w', compression=ZIP_DEFLATED) as archive:
        archive.write(pak, arcname=pak.name)
    print(f'Built {pak} ({pak.stat().st_size:,} bytes)')


if __name__ == '__main__':
    main()

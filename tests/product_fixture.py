"""Copy only offline composition inputs, never machine config or build caches."""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def copy_product(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name in ('product.json', 'Makefile'):
        shutil.copy2(ROOT / name, output / name)
    for directory in ('hardware', 'config', 'tools', 'scripts', 'sources/board-frdm-imx91s'):
        shutil.copytree(ROOT / directory, output / directory,
                        ignore=shutil.ignore_patterns('.git', '__pycache__', '*.env'))
    shutil.copytree(ROOT / 'sources/gar-servo-pet', output / 'sources/gar-servo-pet',
                    ignore=shutil.ignore_patterns('.git', 'build', '__pycache__'))
    shutil.copytree(ROOT / 'sources/gar-tools/targets/frdm-imx91s', output / 'sources/gar-tools/targets/frdm-imx91s')
    shutil.copytree(ROOT/'sources/gar-tools/composition',output/'sources/gar-tools/composition',
                    ignore=shutil.ignore_patterns('__pycache__'))


if __name__ == '__main__':
    copy_product(sys.argv[1])

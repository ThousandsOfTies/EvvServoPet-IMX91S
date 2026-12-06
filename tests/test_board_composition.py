import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from product_fixture import copy_product

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('product_composition', ROOT / 'tools/product.py')
product = importlib.util.module_from_spec(spec)
spec.loader.exec_module(product)


class BoardCompositionTests(unittest.TestCase):
    def fixture(self, root):
        copy_product(root)

    def test_three_components_and_native_environment_are_selected(self):
        data, components, board, profile, app, binding, policy, _ = product.load()
        self.assertEqual({'application', 'tools', 'board'}, set(components))
        values = product.environment(entry=True)
        self.assertEqual('aarch64-linux-gnu-gcc', values['GAR_BOARD_TARGET_CC'])
        self.assertEqual('-static', values['GAR_BOARD_TARGET_LDFLAGS'])
        self.assertEqual(str(components['application']), values['GAR_APP_ROOT'])
        self.assertNotIn('GAR_IMX91S_NAND_LAYOUT_CONFIRMED', values)

    def test_simulation_bus_or_foreign_board_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            binding = root / 'hardware/i2c.csv'
            original = binding.read_text()
            binding.write_text(original.replace(',3,/dev/i2c-3,',',99,/dev/i2c-99,'))
            with self.assertRaisesRegex(ValueError, 'I2C binding'):
                product.load(root)
            binding.write_text(original)
            board = root / 'sources/board-frdm-imx91s/board.json'
            data = json.loads(board.read_text())
            data['id'] = 'lyra-plus'
            board.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'FRDM-IMX91S'):
                product.load(root)

    def test_board_geometry_cannot_silently_diverge_from_safety_template(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            path = root / 'sources/board-frdm-imx91s/profiles/nxp-linux-6.6-spinand.json'
            data = json.loads(path.read_text())
            data['uuu']['partitions'][0]['size'] += 4096
            data['uuu']['partitions'][1]['size'] -= 4096
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'NAND geometry'):
                product.load(root)

    def test_profile_changes_reach_generated_environment_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            path = root / 'sources/board-frdm-imx91s/profiles/nxp-linux-6.6-spinand.json'
            data = json.loads(path.read_text())
            data['uuu']['environment']['GAR_UUU_TRANSFER_TIMEOUT_MS'] = '41000'
            path.write_text(json.dumps(data))
            self.assertEqual('41000', product.environment(root)['GAR_UUU_TRANSFER_TIMEOUT_MS'])
            product.stage_board(root / 'staged', root)
            metadata = json.loads((root / 'staged/profile.json').read_text())
            self.assertEqual('41000', metadata['uuu']['environment']['GAR_UUU_TRANSFER_TIMEOUT_MS'])
            self.assertNotIn(str(root), (root / 'staged/composition.json').read_text())

    def test_real_packaging_pipeline_stays_write_blocked_and_packages_board(self):
        # Compiler and ELF inspection are stand-ins; all remaining composition,
        # rootfs archive and UUU generation/checksums use the real scripts.
        with tempfile.TemporaryDirectory(prefix='gar-product-composition-') as directory:
            root = Path(directory)
            self.fixture(root)
            tools = root / 'fake-tools'
            tools.mkdir()
            for name, source in {
                'aarch64-linux-gnu-gcc': '#!/bin/sh\nexit 0\n',
                'make': '#!/bin/sh\nmkdir -p "$GAR_APP_ROOT/build/target"\nprintf fake-binary > "$GAR_APP_ROOT/build/target/gar-servoctl"\nchmod +x "$GAR_APP_ROOT/build/target/gar-servoctl"\n',
                'readelf': '#!/bin/sh\nprintf "  Machine: AArch64\\n"\n',
            }.items():
                path = tools / name
                path.write_text(source)
                path.chmod(0o755)
            artifact = root / 'artifacts/from-codespace'
            for name in (
                'u-boot/flash_gar_servo_pet.bin', 'u-boot/flash_gar_servo_pet_spinand.bin',
                'kernel/Image', 'kernel/imx91-11x11-frdm-imx91s-gar-servo-pet.dtb',
                'rootfs/rootfs.squashfs', 'mfgtools/fsl-image-mfgtool-initramfs-imx_mfgtools.cpio.zst',
            ):
                path = artifact / 'pub' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'BSP-component-fixture')
            with tarfile.open(artifact / 'pub/rootfs/usr.local.tar.bz2', 'w:bz2'):
                pass
            environment = {**os.environ, 'PATH': str(tools) + os.pathsep + os.environ['PATH'],
                           'GAR_ALLOW_UNCONFIRMED_UUU': '1',
                           'GAR_IMX91S_UUU_CONFIG': str(root / 'config/frdm-imx91s.env.example')}
            result = subprocess.run(['bash', str(root / 'scripts/product-target-build.sh')], cwd=root, env=environment,
                                    text=True, capture_output=True, timeout=60)
            self.assertEqual(0, result.returncode, result.stderr)
            package = artifact / 'files/gar-servo-pet'
            self.assertTrue((package / 'board/composition.json').is_file())
            profile = json.loads((package / 'board/profile.json').read_text())
            self.assertEqual('frdm-imx91s', profile['board'])
            with tarfile.open(artifact / 'pub/rootfs/usr.local.tar.bz2', 'r:bz2') as archive:
                self.assertIn('opt/gar/apps/gar-servo-pet/board/profile.json',
                              {name.removeprefix('./') for name in archive.getnames()})
            factory = (artifact / 'Factory-uuu-gar-servo-pet.lst').read_text()
            gate = factory.index('FB: ucmd test 0 = 1')
            self.assertLess(gate, factory.index('fspinand init'))
            self.assertLess(gate, factory.index('flash_erase'))
            subprocess.run(['sha256sum', '-c', 'checksums.sha256'], cwd=artifact, check=True, capture_output=True)


if __name__ == '__main__':
    unittest.main()

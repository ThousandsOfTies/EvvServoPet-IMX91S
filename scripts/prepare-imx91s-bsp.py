"""Stage a locally supplied NXP FRDM-IMX91S 4.0 archive for this Product."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "LF_v6.6.36-2.1.0_images_FRDM_4.0_IMX91S"
# Local SHA-256 of the tested NXP download. Do not mix releases or board variants.
SHA256 = "68e68d5f0ec484a20592594711707cb136afae0e0112a9986a4b71bac2acc5fa"
BOOT = "imx-boot-imx91frdmimx91s-"
BASE = "imx91-11x11-frdm-imx91s"
ROOTFS = "imx-image-base-imx91frdmimx91s.rootfs.tar.zst"


def convert_rootfs(source, output):
    # Pipe the original tar stream directly to preserve metadata and device nodes.
    with subprocess.Popen(["zstd", "-dc", source], stdout=subprocess.PIPE) as reader:
        try:
            subprocess.run([
                "mksquashfs", "-", output, "-tar", "-noappend", "-no-progress",
                "-processors", "4", "-root-uid", "0", "-root-gid", "0",
                "-root-mode", "0755", "-root-time", "0", "-mkfs-time", "0",
            ], stdin=reader.stdout, check=True)
        finally:
            reader.stdout.close()
        if reader.wait():
            raise ValueError("Could not decode the NXP root filesystem")
    subprocess.run(["unsquashfs", "-stat", output], check=True)


def prepare(archive):
    artifacts = ROOT / "artifacts"
    target = artifacts / "from-codespace"
    if artifacts.is_symlink() or target.exists() or target.is_symlink():
        raise ValueError("Use a fresh checkout with no artifacts/from-codespace")
    for cmd in ("zstd", "mksquashfs", "unsquashfs", "dtc", "fdtoverlay", "fdtget"):
        if not shutil.which(cmd):
            raise ValueError(f"Missing tool: {cmd}")
    with archive.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != SHA256:
            raise ValueError(f"Expected the tested {RELEASE}.zip (SHA-256 mismatch)")
        artifacts.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=artifacts) as temporary:
            work = Path(temporary)
            pub = work / "bundle/pub"
            with zipfile.ZipFile(stream) as z:
                def copy(name, destination):
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(f"{RELEASE}/{name}") as src, destination.open("xb") as dst:
                        shutil.copyfileobj(src, dst, 1024 * 1024)

                # The pinned factory template uses SD U-Boot in RAM and a separate
                # ROM-bootable SPI-NAND image for the NAND payload.
                copy(BOOT + "sd.bin-flash_singleboot", pub / "u-boot/flash_gar_servo_pet.bin")
                copy(BOOT + "nand.bin-flash_singleboot_spinand",
                     pub / "u-boot/flash_gar_servo_pet_spinand.bin")
                copy("Image-imx91frdmimx91s.bin", pub / "kernel/Image")
                copy(BASE + ".dtb", work / "base.dtb")
                # Preserve the legacy uImage header for the factory iminfo check.
                copy("fsl-image-mfgtool-initramfs-imx91frdmimx91s.cpio.zst.u-boot",
                     pub / "mfgtools/fsl-image-mfgtool-initramfs-imx_mfgtools.cpio.zst")
                copy(ROOTFS, work / ROOTFS)

            subprocess.run(["bash", ROOT / "scripts/build-imx91s-dtb.sh",
                            "--base", work / "base.dtb",
                            "--output", pub / f"kernel/{BASE}-gar-servo-pet.dtb"], check=True)
            (pub / "rootfs").mkdir()
            convert_rootfs(work / ROOTFS, pub / "rootfs/rootfs.squashfs")
            # The factory checks /usr/local. package.sh adds the application to /opt.
            (work / "overlay/usr/local").mkdir(parents=True)
            subprocess.run(["python3", ROOT / "scripts/overlay_archive.py", "create",
                            "--input", work / "overlay",
                            "--output", pub / "rootfs/usr.local.tar.bz2"], check=True)
            (work / "bundle").rename(target)
    print(f"Staged {RELEASE} in {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    try:
        prepare(parser.parse_args().archive)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"IMX91S BSP preparation failed: {exc}\n")

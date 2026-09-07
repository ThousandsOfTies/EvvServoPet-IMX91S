# GarServoPet-IMX91S

GarServoPet の NXP FRDM-IMX91S 製品リポジトリです。1つのApplication Capsule
`gar-servo-pet` と、1つの物理ターゲット `frdm-imx91s` を固定して構成します。

このリポジトリにはターゲット選択機能がありません。別のコントローラを使う
製品構成は別リポジトリで管理します。Product の履歴、CI、設定、成果物は
FRDM-IMX91Sだけに閉じています。

## 構成

```text
GarServoPet-IMX91S/
  config/
    artifact.json                 # IMX91S用GAR/UUU成果物契約
    frdm-imx91s.env.example       # UUUとNAND安全設定
    product.env
  hardware/
    binding.json                  # LPI2C4との固定binding
    i2c.csv                       # /dev/i2c-3 runtime設定
    connections.csv
    servo-calibration.csv
  scripts/
    product-target-build.sh       # GARから呼ばれる固定entrypoint
    target/
      package.sh
      device-tree/
      provisioning/uuu/
  sources/
    gar-servo-pet/                # 共通Application Capsule submodule
    gar-tools/                    # 共通Target Pack submodule
  panel/                          # ブラウザシミュレータ
  .imx91s-build/                  # local NXP Yocto source/build cache（Git対象外）
  .tools/                         # local host tool cache（Git対象外）
```

`scripts/product-target-build.sh` は固定値を設定して
`scripts/target/package.sh` を直接呼びます。Deployment Profile、
`GAR_DEPLOYMENT`、dispatcher は使用しません。`GAR_TARGET` に
`frdm-imx91s` 以外が渡された場合は構成ミスとして終了します。

## セットアップと検証

```bash
git clone --recurse-submodules \
  https://github.com/ThousandsOfTies/GarServoPet-IMX91S.git
cd GarServoPet-IMX91S
make setup
make check
```

既存checkoutでは次を実行します。

```bash
git submodule update --init --recursive
```

親リポジトリは子リポジトリの正確なcommitを記録します。子側の変更は先に
commit・pushし、その後でこのリポジトリのsubmodule pointerを更新します。

## IMX91S向け成果物の作成

設定例をlocal設定へコピーし、実機でMTD layoutを確認するまでは
`GAR_IMX91S_NAND_LAYOUT_CONFIRMED=0` のままにします。

```bash
cp config/frdm-imx91s.env.example config/frdm-imx91s.env
scripts/generate-imx91s-layout-probe.sh \
  --config config/frdm-imx91s.env --validate
```

probe結果がNXP DTSのpartitionと一致した場合だけ、local設定で
`GAR_IMX91S_NAND_LAYOUT_CONFIRMED=1` にします。既存のBSP componentを
`artifacts/from-codespace` に用意してからpackageを実行します。

```bash
scripts/product-target-build.sh
```

hostに `aarch64-linux-gnu-gcc` がない場合は、既にlocal build済みの
`gar-build-env:latest` imageを使用します。未確認imageをpullしません。

`gar target build` が通常ビルドするのはApplication Capsuleと最終GAR artifactです。
NXP Yocto BSPの全ビルドは、EULA同意、vendor source取得、大容量のdownload/build
cache、長い実行時間を伴うため暗黙には実行しません。ローカルで調査・再生成に使う
Yocto treeは `.imx91s-build`、UUUの一時取得物は `.tools` に置き、どちらもGitへ
commitしません。正式な成果物入力は、同一BSP releaseから生成して
`artifacts/from-codespace` へstageしたcomponent treeです。

`.tools` 内の `uuu.exe` は保存場所であり、GARが自動選択する実行パスではありません。
Windowsで `gar target deploy` を使うときは、host-nativeの `uuu` / `uuu.exe` を
`PATH` から実行できる状態にします。

## GAR/UUU成果物

`config/artifact.json` は `deploy.app`、単一のfactory UUU script、UUUが参照する
component fileを宣言します。成果物は単一 `.wic` ではなく、次のcomponent tree
です。

```text
artifacts/from-codespace/
  artifact.json
  Factory-uuu-gar-servo-pet.lst
  files/gar-servo-pet/
  pub/u-boot/flash_gar_servo_pet.bin
  pub/u-boot/flash_gar_servo_pet_spinand.bin
  pub/kernel/Image
  pub/kernel/imx91-11x11-frdm-imx91s-gar-servo-pet.dtb
  pub/uuu-ram/flash_gar_servo_pet_spinand.bin.padded
  pub/uuu-ram/Image.padded
  pub/uuu-ram/imx91-11x11-frdm-imx91s-gar-servo-pet.dtb.padded
  pub/uuu-ram/fsl-image-mfgtool-initramfs-imx_mfgtools.cpio.zst.padded
  pub/rootfs/rootfs.squashfs
  pub/rootfs/usr.local.tar.bz2
  pub/mfgtools/fsl-image-mfgtool-initramfs-imx_mfgtools.cpio.zst
```

再利用可能なboard protocol、NAND safety gate、command templateは
`sources/gar-tools/targets/frdm-imx91s` が所有します。このProductのfilename、
Device Tree、application overlay、出力先は `scripts/target` が所有します。

既にbuild済みcomponentをstageする場合は次を使います。

```bash
scripts/stage-imx91s-uuu.sh --input-dir /path/to/built-components \
  --config config/frdm-imx91s.env --validate
```

`--allow-unconfirmed` は最初のNAND write前に停止するreview bundleだけを生成します。

## Device TreeとI2C

NXP base DTBでは40-pin headerのI2C4が無効です。このProductのoverlayはpin 3を
LPI2C4 SDA、pin 5をLPI2C4 SCLに割り当て、100 kHzに設定します。またheaderの
switched 3.3 V/5 V regulatorをLinux起動後も有効に保ちます。

```bash
scripts/build-imx91s-dtb.sh
```

出力は
`artifacts/from-codespace/pub/kernel/imx91-11x11-frdm-imx91s-gar-servo-pet.dtb`
です。既にprovision済みのboardへDTBだけを更新する場合は次を使います。

```bash
GAR_UUU_BIN=/home/user/.local/bin/uuu \
  scripts/generate-imx91s-dtb-update.sh --validate
```

成功時は `GAR_IMX91S_DTB_UPDATE_COMPLETE` が表示されます。power cycle後のLinux
aliasは `i2c3`、deviceは `/dev/i2c-3` です。

PCA9685のlogicのみを3.3 Vへ接続します。4個のSG90のV+には十分な容量の別5 V
電源を使い、FRDM boardと共通GNDにしてください。provision中は外部servo電源を
切り、機構を無負荷にします。

## WSL2からのUUU

WSL2/usbipdでは、ROM `1fc9:0159` からU-Boot fastboot `1fc9:0152` へUSB deviceが
再enumerateされます。Windowsの管理者PowerShellで一度bindし、auto-attachを
使います。

```powershell
usbipd bind --busid 4-3
usbipd attach --wsl --busid 4-3 --auto-attach
```

UUU helperは既定で1 MiB chunkと30秒timeoutを使います。必要ならlocal設定の
`GAR_UUU_TRANSFER_CHUNK_SIZE` と `GAR_UUU_TRANSFER_TIMEOUT_MS` を調整します。
manufacturing initramfsはELE予約領域を避けるため既定で `0x85000000` にloadします。

## 実行

target上ではbundle済みentrypointを使います。

```bash
cd /opt/gar/apps/gar-servo-pet
./run validate
./run probe
./run off
```

引数なしのservice modeは非駆動です。明示的な `probe` や動作命令を実行する前に
配線と機構の安全を確認してください。

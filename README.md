# EvvServoPet-IMX91S

## Embedded Workbench

Clone this repository with its submodules and install the Embedded Workbench
Python package in Linux or WSL. From the Product root:

```sh
evv product validate
evv product build --for simulation
```

仮想 I²C は CUSE を使います。専用 Linux ゲストで root の `evv product sim start` を
実行すると、App のネイティブコントローラーを WebPanel から操作できます。
`evv product sim test` で仮想 PWM の出力と全出力停止を確認し、
`evv product sim stop` で停止します。
Arm64 Linux では、BSP パッケージに入れる静的リンクの App をビルドして
シミュレーションに使います。

### NXP 4.0 ZIP からのオフライン検証用ビルド

[NXP FRDM-IMX91S の Software](https://www.nxp.com/design/design-center/development-boards-and-designs/FRDM-IMX91S)
から **FRDM-IMX91S Demo Images Rev 4.0** を取得します。アカウントとライセンスの
手続きは NXP のサイトで行います。ZIP や展開した BSP は手元で管理し、Git に追加しません。

Linux / WSL でサブモジュールを含む新規クローンを使います。Embedded Workbench、
Python 3、make、AArch64 Linux GCC、binutils、device-tree-compiler、zstd、
squashfs-tools（4.6.1 で確認）、[UUU 1.5.243](https://github.com/nxp-imx/mfgtools/releases/tag/uuu_1.5.243)
を用意してください。UUU は PATH に置くか `GAR_UUU_BIN` に絶対パスを指定します。

```bash
evv product validate
python3 scripts/prepare-imx91s-bsp.py /path/to/LF_v6.6.36-2.1.0_images_FRDM_4.0_IMX91S.zip
GAR_ALLOW_UNCONFIRMED_UUU=1 GAR_VALIDATE_UUU=1 evv product build
(cd artifacts/from-codespace && sha256sum -c checksums.sha256)
```

初回だけ ZIP を取り込みます。スクリプトは検証した ZIP の SHA-256 と一致することを
確認し、必要なファイルだけを読み込みます。`artifacts/from-codespace` が既にあれば
停止します。同じ入力で再ビルドするときは ZIP 取り込みを省略してください。

- 共通 UUU テンプレートに合わせて RAM 起動用に SD 版、NAND 用に SPI-NAND 版の
  U-Boot を使います。製造用 initramfs は U-Boot ヘッダーを保持します。
- 同じ ZIP のベース DTB に Product の配線・電源設定を適用します。
  Base rootfs を SquashFS に変換し、`/usr/local` を含むオーバーレイを準備します。
  既存のパッケージ処理がアプリを `/opt/gar/apps/gar-servo-pet` に追加します。
- 標準設定の `GAR_IMX91S_NAND_LAYOUT_CONFIRMED=0` のまま `uuu -dry` を実行します。
  生成されるのは NAND 書き込みを禁止した検証用パッケージです。実機の起動、NAND 配置、
  UBIFS 展開後の容量、サーボ動作は別途実機での確認が必要です。

## GarServoPet-IMX91S

ブラウザシミュレーション：[Motion Studio](https://github.com/ThousandsOfTies/gar-servo-pet/tree/c21facf036c8d4e1ff5423bf74502ff66942c816/simulation/panel)。Productルートで

```sh
python sources/gar-tools/web-simulator/serve.py --panel sources/gar-servo-pet/simulation/panel --port 8766
```

を実行し、ブラウザで http://127.0.0.1:8766 を開くと、VMなしで4サーボのデモを操作できます。


GarServoPet の NXP FRDM-IMX91S 製品リポジトリです。1つのApplication Capsule
`gar-servo-pet` と、1つの物理ターゲット `frdm-imx91s` を固定して構成します。

このリポジトリにはターゲット選択機能がありません。別のコントローラを使う
製品構成は別リポジトリで管理します。Product の履歴、CI、設定、成果物は
FRDM-IMX91Sだけに閉じています。

## 構成

```text
EvvServoPet-IMX91S/
  product.json                    # application / tools / board の構成宣言
  tools/product.py                # offline検査と既存hookのadapter
  config/
    artifact.json                 # IMX91S用GAR/UUU成果物契約
    frdm-imx91s.env.example       # UUUとNAND安全設定
    product.env
  hardware/
    interfaces.csv               # LPI2C4のProduct要求
    i2c.csv                       # /dev/i2c-3 runtime設定
    connections.csv
    servo-calibration.csv
  scripts/
    product-target-build.sh       # GARから呼ばれる固定entrypoint
    target/
      package.sh
      device-tree/                # Product policy -> board DTB tools
      provisioning/uuu/
  sources/
    gar-servo-pet/                # 共通Application Capsule submodule
    gar-tools/                    # 共通Target Pack submodule
    board-frdm-imx91s/             # 基板・BSP・pinmuxのsubmodule
  sources/gar-servo-pet/simulation/panel/  # 共通 Motion Studio
  .imx91s-build/                  # local NXP Yocto source/build cache（Git対象外）
  .tools/                         # local host tool cache（Git対象外）
```

`product.json` が3つの独立したrepositoryと `nxp-linux-6.6-spinand` profileを
選択します。board repositoryは
[gar-board-frdm-imx91s](https://github.com/ThousandsOfTies/gar-board-frdm-imx91s) です。

| 所有者 | 内容 |
|---|---|
| application | Cの制御、motion logic、CLI、application manifest |
| gar-tools | GAR lifecycle、simulation device、UUU command templateとsafety gate |
| board | NXP BSP/ABI/compiler、header I2C/pinmux、rail node、NAND geometry、UUU転送情報 |
| Product | サーボ配線/channel/校正、I2C周波数とrailの有効化方針、成果物名、rootfs合成 |

`scripts/product-target-build.sh` はcomponent宣言、app manifest、board profileから
環境を生成し、既存の `scripts/target/package.sh` を呼びます。UUUのartifact契約と
公開entrypointは保持しています。Deployment dispatcherやtarget selectorは追加しません。
`GAR_TARGET` に `frdm-imx91s` 以外が渡された場合は構成ミスとして終了します。

boardのregister値をProductへ複製するのではなく、共通hardware CSVから生成するI2C bindingの方針から
board toolsがDevice Treeを生成・検証します。使用したprofile/policyと3つのcomponentの
commitをapp payloadとrootfs overlayの `board/` に同梱します。SDKやlocal接続情報は
配布物に含めません。従来のnative C/UUU合成hookを使用し、汎用compositionエンジンの
build/packageへの移行は今回行っていません。

## セットアップと検証

```bash
git clone --recurse-submodules \
  https://github.com/ThousandsOfTies/EvvServoPet-IMX91S.git
cd EvvServoPet-IMX91S
make setup
python3 tools/product.py describe
python3 tools/product.py validate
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

再利用可能なUUU procedure、NAND safety gate、command templateは
`sources/gar-tools/targets/frdm-imx91s` が所有します。基板のtransfer/layout/BSP定義は
`sources/board-frdm-imx91s` が所有します。このProductのfilename、I2C/power policy、
application overlay、出力先は `scripts/target` と `hardware` が所有します。

既にbuild済みcomponentをstageする場合は次を使います。

```bash
scripts/stage-imx91s-uuu.sh --input-dir /path/to/built-components \
  --config config/frdm-imx91s.env --validate
```

`--allow-unconfirmed` は最初のNAND write前に停止するreview bundleだけを生成します。

## Device TreeとI2C

NXP base DTBでは40-pin headerのI2C4が無効です。board profileから生成するoverlayはpin 3を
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

## 今回の構成変更の確認範囲

`describe` / `validate` はオフライン検査です。board単体のDTB生成・検証、Productの
配線照合、書き込み禁止のUUU artifact/rootfs合成をfixtureで試験します。fixtureのBSPや
compiler stand-inは実機用成果物ではありません。実機への新たな書き込み、NXP BSP全ビルド、
新しいBSP releaseの動作認定は行っていません。localのNAND確認フラグを自動変更しません。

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

VirtualBoxでCプログラムを動かす手順は [simulation/README.md](simulation/README.md) を参照してください。専用VMの操作画面は <http://127.0.0.1:8767/> です。

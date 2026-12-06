# GarServoPet FRDM-IMX91S target

このディレクトリはGarServoPet-IMX91S固有の物理ターゲット実装です。

```text
target/
├── package.sh
├── device-tree/
│   ├── build.sh
└── provisioning/uuu/
    ├── common.sh
    ├── generate.sh
    ├── generate-dtb-update.sh
    ├── generate-layout-probe.sh
    └── stage.sh
```

リポジトリの公開entrypointは `scripts/product-target-build.sh` です。targetの選択や
dispatchは行わず、このdirectoryの `package.sh` を直接呼びます。

Device Tree subtreeは薄いadapterです。hardwareの共通CSVから導出する`.gar/composition/i2c-binding.json`がI2C周波数と
維持するrailを選び、`sources/board-frdm-imx91s` がpinmux、DTのnodeとコンパイル・
検証を所有します。overlayは一時生成物でありProductに数値のpinmuxを重複保持しません。
UUU subtreeはProduct固有のfilename/defaultとcompositionを所有します。
転送address、partition inventory、compilerとBSP定義はboard profileから取得し、
command templateとNAND safety gateは `sources/gar-tools/targets/frdm-imx91s` に委譲します。

`tools/product.py validate` は3つのcomponent、実機I2C CSVとbinding、board resource、
GAR UUU geometryの一致を実機に接続せず検査します。`product-target-build.sh` は
app manifestとboard profileから既存package変数を生成します。app payloadとrootfs
overlayの両方に、使用したboard profile/policy/component commitの記録を同梱します。

local設定は `config/frdm-imx91s.env.example` を
`config/frdm-imx91s.env` へコピーします。移行互換のため、既存のignored
`config/imx91s-uuu.env` も認識します。

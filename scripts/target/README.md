# GarServoPet FRDM-IMX91S target

このディレクトリはGarServoPet-IMX91S固有の物理ターゲット実装です。

```text
target/
├── package.sh
├── device-tree/
│   ├── build.sh
│   └── imx91s-gar-servo-pet-i2c4-overlay.dtso
└── provisioning/uuu/
    ├── common.sh
    ├── generate.sh
    ├── generate-dtb-update.sh
    ├── generate-layout-probe.sh
    └── stage.sh
```

リポジトリの公開entrypointは `scripts/product-target-build.sh` です。targetの選択や
dispatchは行わず、このdirectoryの `package.sh` を直接呼びます。

Device Tree subtreeはcontroller pinmuxとexpansion railを所有します。UUU subtreeは
Product固有のdefaultとcompositionだけを所有し、board protocolとNAND safety gateは
`sources/gar-tools/targets/frdm-imx91s` に委譲します。

local設定は `config/frdm-imx91s.env.example` を
`config/frdm-imx91s.env` へコピーします。移行互換のため、既存のignored
`config/imx91s-uuu.env` も認識します。

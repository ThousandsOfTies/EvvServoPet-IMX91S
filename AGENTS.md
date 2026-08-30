# GarServoPet-IMX91S Agent Rules

このリポジトリは `gar-servo-pet` applicationと `frdm-imx91s` targetを固定した
Product rootです。別の物理targetを追加せず、別Product repositoryとして作成して
ください。Deployment dispatcherやtarget selectorを再導入しないでください。

## Ownership

- `sources/gar-servo-pet`: application behaviorとmotion logic
- `sources/gar-tools`: reusable target/simulation tooling
- `hardware`: IMX91S版Product固有の配線、channel、校正
- `scripts/target`: IMX91S版Product固有のpackage、Device Tree、UUU composition
- `config/artifact.json`: このrepositoryだけが生成するGAR成果物契約

Product固有のhardware CSVや校正値を `sources/gar-tools/targets` に置かないで
ください。submodule変更は子repositoryで先にcommit・pushし、その後に親pointerを
更新します。生成artifactはcommitしません。NAND write gateは実機確認なしに
有効化しないでください。

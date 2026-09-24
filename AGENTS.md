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
- `.imx91s-build`: NXP Yocto source、download、build cache。local生成物でcommitしない
- `.tools`: UUUなどのhost toolを一時保存するlocal cache。commitしない

Product固有のhardware CSVや校正値を `sources/gar-tools/targets` に置かないで
ください。submodule変更は子repositoryで先にcommit・pushし、その後に親pointerを
更新します。生成artifactはcommitしません。NAND write gateは実機確認なしに
有効化しないでください。

`gar target build` はApplication Capsuleをビルドし、準備済みの同一BSP releaseの
componentへ重ねてGAR artifactを作ります。NXP EULA同意、vendor source取得、Yocto
full build、host-native UUUの導入は通常のtarget buildへ暗黙に混ぜません。

## Web simulator

For any GAR App simulator, read `sources/gar-tools/AGENTS.md`
before editing the panel. If the pinned copy lacks it, consult the latest
gar-tools guide; update the pin when using newer shared components. Build
reusable device UI and interactions as shared Web
Components in `sources/gar-tools/web-simulator/components/`; keep Product
mapping, bridge protocol, and commands in the Product adapter.

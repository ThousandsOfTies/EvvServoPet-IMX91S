# GarServoPet-IMX91S hardware

このディレクトリは、FRDM-IMX91S版GarServoPet固有の配線と機械校正を所有します。

- `interfaces.csv`: LPI2C4、速度・電圧などProductの電気的要求
- `i2c.csv`: applicationが使う `/dev/i2c-3` とPCA9685 address `0x40`
- `connections.csv`: 基板のSDA/SCL配線とPCA9685 channel 0..3から4個のSG90への対応
- `servo-calibration.csv`: direction、neutral、pulse range、rate limit
- `components.csv`: シミュレーション上の部品一覧

実機・シミュレータは同じ`i2c.csv`を読みます。既存のビルド処理が必要とするJSONは、
配線・部品・I2C・要求CSVから`.gar/composition/i2c-binding.json`へ導出します。
手書きのbinding JSONやsimulation専用CSVは管理しません。I2Cは100 kHz、3.3 V logicです。

NXP pinmux実装は
`scripts/target/device-tree/imx91s-gar-servo-pet-i2c4-overlay.dtso` に隔離されて
います。Product固有のCSVや校正値を `sources/gar-tools/targets` に置かないで
ください。

servo V+はcontroller boardとは別の5 V電源を使い、GNDのみ共有します。実機で
負荷時の電流と可動域を測るまでは、現在のpulse envelopeを広げないでください。

#!/usr/bin/env bash
# Select Product policy; board tools own pinmux, DT compilation and verification.
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
board_environment="$(python3 "${repo_root}/tools/product.py" board-environment)"
eval "$board_environment"
unset board_environment
default_kernel_dir="${repo_root}/artifacts/from-codespace/pub/kernel"
base_dtb="${GAR_IMX91S_BASE_DTB:-${default_kernel_dir}/${GAR_BOARD_BASE_DTB}}"
overlay="${GAR_IMX91S_DT_OVERLAY:-}"
output="${GAR_IMX91S_PRODUCT_DTB:-${default_kernel_dir}/imx91-11x11-frdm-imx91s-gar-servo-pet.dtb}"
while (($#)); do
  case "$1" in
    --base|--overlay|--output)
      [[ "$#" -ge 2 ]] || { echo "$1 requires a file" >&2; exit 2; }
      case "$1" in
        --base) base_dtb="$2" ;;
        --overlay) overlay="$2" ;;
        --output) output="$2" ;;
      esac
      shift 2 ;;
    -h|--help)
      echo "Usage: scripts/build-imx91s-dtb.sh [--base FILE] [--overlay FILE] [--output FILE]"
      echo "The selected board supplies pinmux; Product binding supplies I2C/power policy."
      exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done
work="$(mktemp -d /tmp/gar-product-dtb.XXXXXX)"
trap 'rm -rf -- "$work"' EXIT
python3 "${repo_root}/tools/product.py" dtb-policy --output "${work}/policy.json"
options=()
[[ -z "$overlay" ]] || options+=(--overlay "$overlay")
python3 "${GAR_BOARD_ROOT}/tools/board.py" --profile "$GAR_BOARD_PROFILE" build-dtb \
  --policy "${work}/policy.json" --base "$base_dtb" --output "$output" "${options[@]}"

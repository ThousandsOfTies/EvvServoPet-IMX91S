#!/usr/bin/env python3
"""Compose the pinned components for the existing GAR/UUU artifact hooks.

Offline commands only: no USB/UUU invocation, BSP build or device motion.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path
import shlex
import shutil
import sys
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def inside(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError(f"Expected repository-relative path: {relative}")
    path = (root / relative).resolve()
    if root.resolve() not in path.parents or not path.exists():
        raise ValueError(f"Missing/invalid component path: {relative}; initialize pinned submodules")
    return path


def hardware_binding(root=ROOT):
    root=Path(root).resolve()
    data=read(root/'product.json')
    tools=inside(root,data['components']['tools'])
    board=read(inside(root,data['components']['board'])/'board.json')
    sys.path.insert(0,str(tools/'composition'))
    from i2c_binding import derive
    return derive(root,data,board['target_id'])


def load(root=ROOT):
    root = Path(root).resolve()
    data = read(root / "product.json")
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported Product schema")
    components = {role: inside(root, data["components"][role]) for role in ("application", "tools", "board")}
    spec = importlib.util.spec_from_file_location("selected_board", inside(components["board"], "tools/board.py"))
    board_tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(board_tools)
    board, profile = board_tools.load(data["board_profile"], components["board"])
    if board["id"] != "frdm-imx91s" or board["target_id"] != "frdm-imx91s":
        raise ValueError("This Product is fixed to FRDM-IMX91S")
    app = read(inside(components["application"], "app.json"))
    sys.path.insert(0, str(components['tools'] / 'composition'))
    from i2c_binding import derive
    binding = derive(root, data, board['target_id'])
    artifact = read(inside(root, data["deployment"]["manifest"]))
    if not app["id"] == binding["product"] == "gar-servo-pet":
        raise ValueError("Product/application identity mismatch")
    if not artifact["target"] == binding["target"] == board["target_id"]:
        raise ValueError("Board/binding/artifact target mismatch")
    install_dir = profile["startup"]["application_root"] + "/" + app["id"]
    if app["runtime"]["install_dir"] != install_dir or artifact["entrypoint"] != install_dir + "/" + app["runtime"]["entrypoint"]:
        raise ValueError("Application deployment differs from selected board startup root")
    interfaces = binding["interfaces"]
    if len(interfaces) != 1 or interfaces[0]["kind"] != "i2c":
        raise ValueError("Expected one Product I2C binding")
    interface = interfaces[0]
    buses = {bus["controller"]: bus for bus in profile["i2c"]}
    bus = buses.get(interface["controller"])
    if not bus or any(interface[key] != bus[key] for key in ("bus", "device", "pins", "logic_voltage_v")):
        raise ValueError("Product I2C binding does not match board resources")
    policy = {"controller": interface["controller"], "frequency_hz": interface["frequency_hz"], **binding["preparation"]}
    board_tools.validate_policy(profile, policy)
    with inside(root, data["hardware"]["i2c"]).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 1 or (int(rows[0]["bus"]), rows[0]["dev"], int(rows[0]["address"], 0)) != (bus["bus"], bus["device"], int(interface["address"], 0)):
        raise ValueError("Runtime I2C CSV differs from derived Product binding")
    for relative in data["hardware"].values():
        if isinstance(relative,str): inside(root, relative)
        else:
            for key in ('components','connections','interfaces'): inside(root,relative[key])
    # Existing GAR protocol templates support one fixed geometry. Reject drift
    # instead of pretending a newly edited profile changes their safety checks.
    template = inside(components["tools"], "targets/frdm-imx91s/provisioning/uuu/factory-spinand.lst.in").read_text(encoding="utf-8")
    if profile["bsp"]["contract"] != "frdm-imx91s-spinand-v1":
        raise ValueError("Unsupported GAR BSP protocol contract")
    for partition in profile["uuu"]["partitions"]:
        token = partition["env"].removeprefix("GAR_IMX91S_NAND_")
        for property_name, expected in (("name", partition["name"]), ("size", partition["size"])):
            if f'mtd@@{token}@@/{property_name})" = {expected}' not in template:
                raise ValueError("Board NAND geometry differs from the GAR UUU safety contract")
    return data, components, board, profile, app, binding, policy, board_tools


def _generated_binding(root,data,target):
    from i2c_binding import generate
    return generate(root,data,target)


def environment(root=ROOT, *, entry=False, generate_binding=True):
    root = Path(root).resolve()
    data, components, board, profile, app, binding, policy, board_tools = load(root)
    values = board_tools.environment(profile)
    values.update(GAR_PRODUCT_ROOT=str(root), GAR_BOARD_ROOT=str(components["board"]), GAR_BOARD_PROFILE=data["board_profile"], GAR_TOOLS_ROOT=str(components["tools"]))
    if not entry:
        return values
    application, runtime, deployment = components["application"], app["runtime"], data["deployment"]
    values.update({
        "GAR_PRODUCT_ID": app["id"], "GAR_TARGET": board["target_id"],
        "GAR_TARGET_ARTIFACT_KIND": deployment["artifact_kind"],
        "GAR_TARGET_ARTIFACT_MANIFEST": str(root / deployment["manifest"]),
        "GAR_TARGET_DEFAULT_CONFIG": str(root / deployment["default_config"]),
        "GAR_TARGET_LOCAL_CONFIG": str(root / deployment["local_config"]),
        "GAR_APP_ID": app["id"], "GAR_APP_MANIFEST": str(application / "app.json"),
        "GAR_APP_ROOT": str(application), "GAR_APP_BUILD_GOAL": app["build"]["goal"],
        "GAR_APP_BINARY": str(application / app["build"]["binary"]), "GAR_APP_BINARY_NAME": app["build"]["artifact_name"],
        "GAR_APP_ENTRYPOINT": str(application / runtime["entrypoint"]), "GAR_APP_ENTRYPOINT_NAME": runtime["entrypoint"],
        "GAR_APP_README": str(application / runtime["readme"]), "GAR_APP_INSTALL_DIR": runtime["install_dir"],
        "GAR_HARDWARE_BINDING": str(_generated_binding(root,data,board["target_id"]) if generate_binding else root/'.gar/composition/i2c-binding.json'),
    })
    for name, key in (("I2C", "i2c"), ("CONNECTIONS", "connections"), ("SERVO", "servo_calibration")):
        values[f"GAR_APP_{name}_CONFIG_DEST"] = runtime["configuration"][key]
        values[f"GAR_RUNTIME_{name}_CONFIG"] = str(root / data["hardware"][key])
    return values


def stage_board(output, root=ROOT):
    data, components, board, profile, app, binding, policy, _ = load(root)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(components["board"] / "board.json", output / "board.json")
    for filename, content in (("profile.json", profile), ("policy.json", policy)):
        (output / filename).write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    commits = {}
    for role, path in components.items():
        result = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], text=True, capture_output=True)
        commits[role] = result.stdout.strip() if result.returncode == 0 else "unknown"
    (output / "composition.json").write_text(json.dumps({
        "product": data["id"], "board": board["id"], "profile": data["board_profile"],
        "architecture": profile["architecture"], "abi": profile["abi"], "components": commits,
    }, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("describe", "validate", "board-environment", "entry-environment", "build-environment", "dtb-policy", "stage-board"))
    parser.add_argument('--clean',action='store_true')
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data, components, board, profile, app, binding, policy, _ = load()
    if args.action in ("describe", "validate"):
        print(json.dumps({"product": data["id"], "components": data["components"], "board": board["id"],
                          "profile": data["board_profile"], "architecture": profile["architecture"],
                          "build": data["build"], "i2c": binding["interfaces"]}, indent=2))
    elif args.action == 'build-environment':
        print(json.dumps(environment(entry=True,generate_binding=not args.clean)))
    elif args.action in ("board-environment", "entry-environment"):
        for key, value in environment(entry=args.action == "entry-environment").items():
            print(f"export {key}={shlex.quote(value)}")
    elif args.action == "dtb-policy":
        payload = json.dumps(policy, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding="utf-8")
        else:
            print(payload, end="")
    else:
        if not args.output:
            parser.error("stage-board requires --output")
        stage_board(args.output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(f"Product composition: {error}") from error

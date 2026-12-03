#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOTFS = Path(os.environ.get("TB_ROOTFS", "/opt/tb/ounce-devkit"))

IMAGE_ENV = {
    "PATH": "/opt/devkitpro/tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
    "DEBIAN_FRONTEND": "noninteractive",
    "LANG": "en_US.UTF-8",
    "DEVKITPRO": "/opt/devkitpro",
    "DEVKITARM": "/opt/devkitpro/devkitARM",
    "HOME": "/root",
}


def image_id() -> str:
    h = hashlib.sha256(str(ROOTFS).encode())
    local = ROOTFS / "opt/devkitpro/pacman/var/lib/pacman/local"
    if local.is_dir():
        for entry in sorted(p.name for p in local.iterdir()):
            h.update(entry.encode() + b"\0")
    return "sha256:" + h.hexdigest()


def die(message: str) -> None:
    print(f"podman-chroot: {message}", file=sys.stderr)
    sys.exit(125)


def parse_run(args: list[str]) -> dict:
    opts = {"entrypoint": None, "env": {}, "volumes": [], "workdir": "/"}
    i = 0
    while i < len(args):
        a = args[i]
        if not a.startswith("-"):
            break
        name, eq, inline = a.partition("=")
        takes_value = name in ("--entrypoint", "-e", "--env", "-v", "--volume", "-w", "--workdir",
                               "--user", "-u", "--network", "--userns", "--name")
        if takes_value and not eq:
            i += 1
            if i >= len(args):
                die(f"{a} needs a value")
            value = args[i]
        else:
            value = inline
        if name == "--rm" or name in ("--network", "--userns", "--user", "-u", "--name",
                                      "-i", "-t", "-it", "--interactive", "--tty", "--init"):
            pass
        elif name == "--entrypoint":
            opts["entrypoint"] = value
        elif name in ("-e", "--env"):
            k, _, v = value.partition("=")
            opts["env"][k] = v if _ else os.environ.get(k, "")
        elif name in ("-v", "--volume"):
            parts = value.split(":")
            if len(parts) < 2:
                die(f"bad volume {value}")
            opts["volumes"].append((parts[0], parts[1], "ro" in parts[2:]))
        elif name in ("-w", "--workdir"):
            opts["workdir"] = value
        else:
            die(f"unsupported run option {a}")
        i += 1
    if i >= len(args):
        die("run needs an image")
    opts["image"] = args[i]
    opts["args"] = args[i + 1:]
    return opts


def sh(*argv: str) -> None:
    subprocess.run(argv, check=True)


def run_inside(opts: dict) -> int:
    root = str(ROOTFS)
    for src, dst in (("/proc", "proc"), ("/sys", "sys"), ("/dev", "dev")):
        sh("mount", "--rbind", src, f"{root}/{dst}")
    sh("cp", "-L", "/etc/resolv.conf", f"{root}/etc/resolv.conf")
    tmp = f"{root}/tmp"
    sh("mount", "-t", "tmpfs", "tmpfs", tmp)
    for src, dst, ro in opts["volumes"]:
        target = Path(root + dst)
        if not os.path.exists(src):
            die(f"volume source missing: {src}")
        if os.path.isdir(src):
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch(exist_ok=True)
        sh("mount", "--bind", src, str(target))
        if ro:
            sh("mount", "-o", "remount,bind,ro", str(target))
    env = dict(IMAGE_ENV)
    env["TERM"] = os.environ.get("TERM", "xterm")
    env.update(opts["env"])
    argv = ([opts["entrypoint"]] if opts["entrypoint"] else []) + opts["args"]
    if not argv:
        argv = ["bash"]
    os.chroot(root)
    os.chdir(opts["workdir"])
    os.execvpe(argv[0], argv, env)
    return 127


def main() -> int:
    args = sys.argv[1:]
    if not args:
        die("no command")
    cmd = args[0]
    if cmd == "--internal-run":
        import json
        return run_inside(json.loads(args[1]))
    if cmd in ("info", "--version", "version"):
        print(f"podman-chroot: rootfs {ROOTFS}")
        return 0 if (ROOTFS / "opt/devkitpro").is_dir() else 125
    if cmd == "image" and len(args) >= 2 and args[1] == "inspect":
        if not (ROOTFS / "opt/devkitpro").is_dir():
            return 125
        if "--format" in args or any(a.startswith("--format=") for a in args):
            print(image_id())
        else:
            print(f'[{{"Id": "{image_id()}"}}]')
        return 0
    if cmd == "pull":
        return 0
    if cmd == "run":
        import json
        opts = parse_run(args[1:])
        if os.geteuid() != 0:
            die("must run as root")
        return subprocess.run(["unshare", "--mount", "--propagation", "private",
                               sys.executable, os.path.abspath(__file__), "--internal-run",
                               json.dumps(opts)]).returncode
    die(f"unsupported command: {' '.join(args)}")
    return 125


if __name__ == "__main__":
    sys.exit(main())

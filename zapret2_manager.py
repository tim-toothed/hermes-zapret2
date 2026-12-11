from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

UPSTREAM = "https://github.com/bol-van/zapret2.git"
SOURCE = Path("/opt/zapret2")
SOURCE_BACKUP = Path("/opt/zapret2.previous")
BINARY = Path("/usr/local/bin/nfqws2")
BINARY_BACKUP = Path("/usr/local/bin/nfqws2.previous")
REVISION = Path("/usr/local/share/zapret2/REVISION")


def _run(argv: list[str], *, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=cwd, check=check, text=True, capture_output=True)


def _require_linux_root() -> None:
    if os.name != "posix" or not Path("/proc").exists():
        raise RuntimeError("zapret2 plugin supports Linux hosts only")
    if os.geteuid() != 0:
        raise RuntimeError("install, update and rollback must run as root")


def _pkg_config_module() -> tuple[str, str]:
    for version, module in (("5.4", "lua5.4"), ("5.4", "lua-5.4"), ("5.3", "lua5.3"), ("5.3", "lua-5.3")):
        if _run(["pkg-config", "--exists", module], check=False).returncode == 0:
            return version, module
    raise RuntimeError("Lua development package is missing (supported: Lua 5.4 or 5.3)")


def _install_dependencies() -> None:
    if shutil.which("apt-get"):
        _run(["apt-get", "update", "-qq"])
        _run(["apt-get", "install", "-y", "-qq", "git", "make", "gcc", "libc6-dev", "pkg-config",
              "libnetfilter-queue-dev", "libmnl-dev", "libcap-dev", "zlib1g-dev", "liblua5.4-dev",
              "ca-certificates"])
        return
    if shutil.which("dnf"):
        _run(["dnf", "install", "-y", "git", "make", "gcc", "glibc-devel", "pkgconf-pkg-config",
              "libnetfilter_queue-devel", "libmnl-devel", "libcap-devel", "zlib-devel", "lua-devel",
              "ca-certificates"])
        return
    raise RuntimeError("supported package manager not found (apt-get or dnf required)")


def _head(path: Path) -> str | None:
    if not (path / ".git").exists():
        return None
    result = _run(["git", "-C", str(path), "rev-parse", "HEAD"], check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def _service_states() -> dict[str, str]:
    states: dict[str, str] = {}
    if not shutil.which("systemctl"):
        return states
    result = _run(["systemctl", "list-unit-files", "--type=service", "--no-legend", "--no-pager"], check=False)
    for line in result.stdout.splitlines():
        unit = line.split(maxsplit=1)[0] if line.strip() else ""
        if "zapret" not in unit.lower():
            continue
        state = _run(["systemctl", "is-active", unit], check=False).stdout.strip() or "inactive"
        states[unit] = state
    return states


def status() -> dict:
    recorded = REVISION.read_text(encoding="utf-8").strip() if REVISION.exists() else None
    version = _run([str(BINARY), "--version"], check=False).stdout.strip() if BINARY.exists() else None
    return {
        "installed": BINARY.is_file(),
        "binary": str(BINARY) if BINARY.exists() else None,
        "binary_version": version,
        "source": str(SOURCE) if SOURCE.exists() else None,
        "source_revision": _head(SOURCE),
        "recorded_revision": recorded,
        "rollback_available": BINARY_BACKUP.exists() and SOURCE_BACKUP.exists(),
        "services": _service_states(),
    }


def _build_latest(staging: Path) -> tuple[Path, str, str]:
    checkout = staging / "zapret2"
    _run(["git", "clone", "--depth=1", UPSTREAM, str(checkout)])
    commit = _head(checkout)
    if not commit or len(commit) != 40:
        raise RuntimeError("upstream master did not resolve to a full Git commit")
    lua_version, lua_module = _pkg_config_module()
    env = os.environ.copy()
    env["LUA_CFLAGS"] = _run(["pkg-config", "--cflags", lua_module]).stdout.strip()
    env["LUA_LIB"] = _run(["pkg-config", "--libs", lua_module]).stdout.strip()
    subprocess.run(
        ["make", "-C", str(checkout / "nfq2"), "LUA_JIT=0", f"LUA_VER={lua_version}", "-j" + str(os.cpu_count() or 1)],
        check=True, text=True, capture_output=True, env=env,
    )
    built = checkout / "nfq2" / "nfqws2"
    if not built.is_file() or not os.access(built, os.X_OK):
        raise RuntimeError("build produced no executable nfqws2")
    probe = _run([str(built), "--version"], check=False)
    if probe.returncode != 0:
        raise RuntimeError("new nfqws2 failed its execution probe")
    return checkout, commit, lua_version


def _activate(checkout: Path, commit: str) -> None:
    new_binary = BINARY.with_name(BINARY.name + ".new")
    new_source = SOURCE.with_name(SOURCE.name + ".new")
    shutil.copy2(checkout / "nfq2" / "nfqws2", new_binary)
    new_binary.chmod(0o755)
    if new_source.exists():
        shutil.rmtree(new_source)
    shutil.move(str(checkout), str(new_source))

    if BINARY_BACKUP.exists():
        BINARY_BACKUP.unlink()
    if BINARY.exists():
        BINARY.replace(BINARY_BACKUP)
    new_binary.replace(BINARY)

    if SOURCE_BACKUP.exists():
        shutil.rmtree(SOURCE_BACKUP)
    if SOURCE.exists():
        SOURCE.replace(SOURCE_BACKUP)
    new_source.replace(SOURCE)

    REVISION.parent.mkdir(parents=True, exist_ok=True)
    revision_new = REVISION.with_name("REVISION.new")
    revision_new.write_text(commit + "\n", encoding="utf-8")
    revision_new.replace(REVISION)


def install_or_update(*, install: bool) -> dict:
    _require_linux_root()
    current = status()
    if install and current["installed"]:
        return {"action": "already-installed", **current}
    if not install and not current["installed"]:
        raise RuntimeError("zapret2 is absent; run 'hermes zapret2 install'")
    _install_dependencies()
    services_before = _service_states()
    with tempfile.TemporaryDirectory(prefix="hermes-zapret2-") as temp:
        checkout, commit, lua_version = _build_latest(Path(temp))
        if commit == current.get("source_revision") and BINARY.exists():
            return {"action": "already-current", "commit": commit, "lua": lua_version, **status()}
        _activate(checkout, commit)
    restarted = []
    for unit, state in services_before.items():
        if state == "active":
            _run(["systemctl", "restart", unit])
            restarted.append(unit)
    return {"action": "installed" if install else "updated", "commit": commit, "lua": lua_version,
            "restarted_services": restarted, **status()}


def rollback() -> dict:
    _require_linux_root()
    if not BINARY_BACKUP.exists() or not SOURCE_BACKUP.exists():
        raise RuntimeError("no complete rollback snapshot is available")
    services_before = _service_states()
    failed_binary = BINARY.with_name(BINARY.name + ".failed")
    failed_source = SOURCE.with_name(SOURCE.name + ".failed")
    if failed_binary.exists(): failed_binary.unlink()
    if failed_source.exists(): shutil.rmtree(failed_source)
    if BINARY.exists(): BINARY.replace(failed_binary)
    BINARY_BACKUP.replace(BINARY)
    if SOURCE.exists(): SOURCE.replace(failed_source)
    SOURCE_BACKUP.replace(SOURCE)
    REVISION.parent.mkdir(parents=True, exist_ok=True)
    REVISION.write_text((_head(SOURCE) or "unknown") + "\n", encoding="utf-8")
    for unit, state in services_before.items():
        if state == "active": _run(["systemctl", "restart", unit])
    return {"action": "rolled-back", **status()}


def configure_parser(parser) -> None:
    parser.add_argument("action", choices=("status", "install", "update", "rollback"))


def run_command(args) -> int:
    try:
        if args.action == "status": result = status()
        elif args.action == "install": result = install_or_update(install=True)
        elif args.action == "update": result = install_or_update(install=False)
        else: result = rollback()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (RuntimeError, subprocess.CalledProcessError, OSError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) and exc.stderr else str(exc)
        print(json.dumps({"ok": False, "error": detail}, ensure_ascii=False), file=os.sys.stderr)
        return 1

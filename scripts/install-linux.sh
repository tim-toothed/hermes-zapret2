#!/bin/sh
set -eu

usage() {
  echo "Usage: $0 [--root /opt/zapret2] [--prefix /usr/local]" >&2
  exit 2
}

root=/opt/zapret2
prefix=/usr/local
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root) [ "$#" -ge 2 ] || usage; root=$2; shift 2 ;;
    --prefix) [ "$#" -ge 2 ] || usage; prefix=$2; shift 2 ;;
    *) usage ;;
  esac
done

[ "$(id -u)" -eq 0 ] || { echo "ERROR: run as root" >&2; exit 1; }

if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq git make gcc libc6-dev pkg-config libnetfilter-queue-dev libmnl-dev zlib1g-dev ca-certificates liblua5.4-dev
elif command -v dnf >/dev/null 2>&1; then
  dnf install -y git make gcc glibc-devel pkgconf-pkg-config libnetfilter_queue-devel libmnl-devel zlib-devel lua-devel ca-certificates
else
  echo "ERROR: supported package manager not found (apt-get or dnf required)" >&2
  exit 1
fi

if [ -e "$root" ] && [ ! -d "$root/.git" ]; then
  echo "ERROR: $root exists but is not a Git checkout" >&2
  exit 1
fi
if [ -d "$root/.git" ]; then
  [ -z "$(git -C "$root" status --porcelain)" ] || { echo "ERROR: local changes exist in $root; preserve or remove them before updating" >&2; exit 1; }
  origin=$(git -C "$root" remote get-url origin)
  [ "$origin" = "https://github.com/bol-van/zapret2.git" ] || [ "$origin" = "https://github.com/bol-van/zapret2" ] || {
    echo "ERROR: unexpected origin for $root: $origin" >&2
    exit 1
  }
else
  git clone --filter=blob:none --no-checkout https://github.com/bol-van/zapret2.git "$root"
fi

git -C "$root" fetch --force --depth=1 origin master
commit=$(git -C "$root" rev-parse FETCH_HEAD)
echo "$commit" | grep -Eq '^[0-9a-f]{40}$' || { echo "ERROR: origin/master did not resolve to a full Git SHA" >&2; exit 1; }
git -C "$root" checkout --detach --force "$commit"

lua_ver=
for v in 5.4 5.3 5.2 5.1; do
  if pkg-config --exists "lua$v"; then lua_ver=$v; break; fi
done
[ -n "$lua_ver" ] || { echo "ERROR: no supported Lua development pkg-config module found" >&2; exit 1; }

make -C "$root/nfq2" clean
make -C "$root/nfq2" LUA_JIT=0 LUA_VER="$lua_ver" -j"$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)"
[ -x "$root/nfq2/nfqws2" ] || { echo "ERROR: nfqws2 build produced no executable" >&2; exit 1; }

install -d "$prefix/bin" "$prefix/share/zapret2"
install -m 0755 "$root/nfq2/nfqws2" "$prefix/bin/nfqws2"
printf '%s\n' "$commit" >"$prefix/share/zapret2/REVISION"

installed_commit=$(git -C "$root" rev-parse HEAD)
[ "$installed_commit" = "$commit" ] || { echo "ERROR: checkout revision changed during installation" >&2; exit 1; }
"$prefix/bin/nfqws2" --version >/dev/null 2>&1 || "$prefix/bin/nfqws2" --help >/dev/null 2>&1 || {
  echo "ERROR: installed nfqws2 does not execute" >&2
  exit 1
}

printf 'OK commit=%s lua=%s binary=%s\n' "$installed_commit" "$lua_ver" "$prefix/bin/nfqws2"

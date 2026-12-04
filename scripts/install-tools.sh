#!/usr/bin/env bash
# Install the tools pinned in tools/tools.lock into .tools/bin.
# Each archive is checked against its pinned SHA-256 before use.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
lock="$root/tools/tools.lock"
bin="$root/.tools/bin"
mkdir -p "$bin"

case "$(uname -s)" in
  Darwin) os=darwin ;;
  Linux) os=linux ;;
  *) echo "unsupported OS: $(uname -s)" >&2; exit 1 ;;
esac
case "$(uname -m)" in
  arm64 | aarch64) arch=arm64 ;;
  x86_64 | amd64) arch=amd64 ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac
platform="$os-$arch"

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

triple() {
  case "$platform" in
    darwin-arm64) echo aarch64-apple-darwin ;;
    darwin-amd64) echo x86_64-apple-darwin ;;
    linux-arm64) echo aarch64-unknown-linux-gnu ;;
    linux-amd64) echo x86_64-unknown-linux-gnu ;;
  esac
}

# Prints "<archive URL> <path of the binary inside the archive>".
archive_info() {
  local tool="$1" version="$2"
  case "$tool" in
    actionlint)
      echo "https://github.com/rhysd/actionlint/releases/download/v$version/actionlint_${version}_${os}_${arch}.tar.gz actionlint"
      ;;
    zizmor)
      echo "https://github.com/zizmorcore/zizmor/releases/download/v$version/zizmor-$(triple).tar.gz zizmor"
      ;;
    uv)
      echo "https://github.com/astral-sh/uv/releases/download/$version/uv-$(triple).tar.gz uv-$(triple)/uv"
      ;;
    *)
      echo "no download rule for tool: $tool" >&2
      return 1
      ;;
  esac
}

found=0
while IFS=' ' read -r tool version plat digest; do
  case "$tool" in '' | '#'*) continue ;; esac
  [ "$plat" = "$platform" ] || continue
  found=1
  stamp="$bin/.$tool-$version"
  if [ -x "$bin/$tool" ] && [ -f "$stamp" ]; then
    continue
  fi
  info="$(archive_info "$tool" "$version")"
  url="${info%% *}"
  member="${info#* }"
  tmp="$(mktemp -d)"
  echo "installing $tool $version ($platform)" >&2
  curl -sSfL --retry 3 -o "$tmp/archive.tar.gz" "$url"
  actual="$(sha256 "$tmp/archive.tar.gz")"
  if [ "$actual" != "$digest" ]; then
    echo "checksum mismatch for $tool $version: expected $digest, got $actual" >&2
    rm -rf "$tmp"
    exit 1
  fi
  tar -xzf "$tmp/archive.tar.gz" -C "$tmp" "$member"
  install -m 0755 "$tmp/$member" "$bin/$tool"
  rm -f "$bin/.$tool-"*
  touch "$stamp"
  rm -rf "$tmp"
done <"$lock"

if [ "$found" -eq 0 ]; then
  echo "no tools pinned for platform $platform" >&2
  exit 1
fi

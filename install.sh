#!/bin/sh
# Installs the latest Reelterm release into ~/.local/bin, after checking its checksum.
#
#   curl -fsSL https://raw.githubusercontent.com/AksharP5/reelterm/main/install.sh | sh
#
# REELTERM_VERSION=v0.2.0 picks a release, and REELTERM_BIN another directory.
set -eu

fail() { printf 'reelterm: %s\n' "$*" >&2; exit 1; }

# Everything is in a function, so a download cut short runs nothing.
main() {
  repo=https://github.com/AksharP5/reelterm
  bin=${REELTERM_BIN:-$HOME/.local/bin}
  case "$(uname -s) $(uname -m)" in
    'Linux x86_64') name=reelterm-linux-x64 ;;
    'Linux aarch64') name=reelterm-linux-arm64 ;;
    'Darwin arm64') name=reelterm-macos-arm64 ;;
    'Darwin x86_64') name=reelterm-macos-x64 ;;
    *) fail "there is no build for $(uname -s) on $(uname -m)" ;;
  esac
  if [ -n "${REELTERM_VERSION:-}" ]; then from=$repo/releases/download/$REELTERM_VERSION; else from=$repo/releases/latest/download; fi
  from=${REELTERM_FROM:-$from}

  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  curl -fsSL -o "$work/$name.tar.gz" "$from/$name.tar.gz" ||
    fail "cannot download $from/$name.tar.gz; to build it yourself, see $repo#from-source"
  curl -fsSL -o "$work/SHA256SUMS" "$from/SHA256SUMS" || fail "cannot download $from/SHA256SUMS"
  want=$(awk -v f="$name.tar.gz" '$2 == f { print $1 }' "$work/SHA256SUMS")
  if command -v sha256sum >/dev/null; then got=$(sha256sum "$work/$name.tar.gz"); else got=$(shasum -a 256 "$work/$name.tar.gz"); fi
  [ -n "$want" ] && [ "$want" = "${got%% *}" ] || fail "the download does not match its checksum; nothing was installed"

  tar -xzf "$work/$name.tar.gz" -C "$work"
  "$work/$name/reelterm" --version >/dev/null || fail "this build does not run here; to build it yourself, see $repo#from-source"
  mkdir -p "$bin"
  # Moving into place leaves a copy that is running alone.
  cp "$work/$name/reelterm" "$bin/.reelterm.new"
  mv "$bin/.reelterm.new" "$bin/reelterm"

  echo "installed reelterm $("$bin/reelterm" --version) in $bin"
  case ":$PATH:" in *":$bin:"*) ;; *) echo "add it to your PATH: export PATH=\"$bin:\$PATH\"" ;; esac
  command -v ffmpeg >/dev/null || echo "install FFmpeg too; Reelterm uses it to write video"
}

main

#!/bin/bash
# Builds every ready-made file of this repository from source.
#
#   ./build.sh WORK_FOLDER        about 1 GB free space
#
# What it does, in this order:
#   1. downloads the source of Wine 11.2 and of the Wine-Staging 11.2 changes, and checks both
#   2. applies the Wine-Staging changes, then every patch in patches/
#   3. builds only the DLLs named below, not all of Wine
#   4. removes debug information, and builds the two plugins
#   5. compares the result with SHA256SUMS
# The result is in WORK_FOLDER/out, laid out like dlls/ and plugins/ here. Nothing is installed.
#
# Needed programs: bash curl tar xz python3 patch autoconf make gcc flex bison and the MinGW-w64
# compilers for 32 and 64 bit (Arch: mingw-w64-gcc; Debian, Ubuntu: gcc-mingw-w64).
#
# Leave a fix out: move its file out of patches/, then run the script with a new work folder.
# JOBS=4 ./build.sh ... uses four processor cores instead of all.
#
# Why the Wine-Staging changes: the Wine these files are made for is a Wine-Staging build, and
# Staging changes wined3d, windowscodecs and kernelbase. Without them its own fixes would be lost.
# It changes nothing in d2d1 and dwrite.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[ $# = 1 ] || { sed -n '2,/^set/{/^set/d;s/^# \{0,1\}//;p}' "${BASH_SOURCE[0]}"; exit 2; }
mkdir -p "$1"; work=$(cd "$1" && pwd)
jobs=${JOBS:-$(nproc)}
say() { printf '\n== %s\n' "$*"; }
die() { printf '%s\n' "$*" >&2; exit 1; }

wine_url=https://dl.winehq.org/wine/source/11.x/wine-11.2.tar.xz
wine_sum=1756227bdb3feb41750afa97b44ac50a22890a88704a1f0fa14d88c4f921e183
staging_url=https://github.com/wine-staging/wine-staging/archive/refs/tags/v11.2.tar.gz
staging_sum=12405a0991445516855c307f70eb949efc9283149726cb791706763cb8225ca7   # of the unpacked .tar

for p in curl tar xz python3 patch autoreconf make gcc flex bison i686-w64-mingw32-gcc x86_64-w64-mingw32-gcc; do
    command -v "$p" >/dev/null || die "Missing program: $p"
done
case $work in *[[:space:]]*) die "The work folder must not have spaces in its path: Wine cannot be built there." ;; esac
[ ! -e "$work/wine-11.2" ] || die "$work was used before. Give a new, empty folder."

say "1. Source"
cd "$work"
[ -e wine-11.2.tar.xz ] || curl -fL -o wine-11.2.tar.xz "$wine_url"
[ -e wine-staging-11.2.tar.gz ] || curl -fL -o wine-staging-11.2.tar.gz "$staging_url"
echo "$wine_sum  wine-11.2.tar.xz" | sha256sum -c - || die "Wrong checksum. Delete the file and try again."
# GitHub packs this file on demand and may compress it differently one day, so check the contents.
[ "$(gzip -dc wine-staging-11.2.tar.gz | sha256sum | cut -d' ' -f1)" = "$staging_sum" ] ||
    die "wine-staging-11.2.tar.gz: wrong checksum. Delete the file and try again."
echo "wine-staging-11.2.tar.gz: OK"
tar -xf wine-11.2.tar.xz
tar -xf wine-staging-11.2.tar.gz

say "2. Patches"
wine-staging-11.2/staging/patchinstall.py --all --backend=patch DESTDIR="$work/wine-11.2" > patches.log 2>&1 ||
    die "The Wine-Staging changes did not apply, see $work/patches.log"
echo "Wine-Staging 11.2: applied"
for f in "$here"/patches/*.patch; do
    patch -d wine-11.2 -p1 --no-backup-if-mismatch -s < "$f" || die "Did not apply: $(basename "$f")"
    echo "$(basename "$f"): applied"
done

say "3. DLLs, output in $work/build.log"
# The options keep the folder names of this computer out of the files and make the build repeatable.
export SOURCE_DATE_EPOCH=0
export CROSSCFLAGS="-g -O2 -ffile-prefix-map=$work/=./"
mkdir build; cd build
# Only Windows DLLs are built, so the Linux side of Wine (screen, sound and so on) is not needed.
../wine-11.2/configure --enable-archs=i386,x86_64 --without-x --without-wayland --without-freetype \
    --without-gstreamer --without-cups --without-sane --without-gphoto --without-krb5 --without-netapi \
    --without-pcap --without-v4l2 --without-pulse --without-alsa --without-oss --without-usb --without-sdl \
    --without-capi --without-dbus --without-gnutls --without-opencl --without-udev --without-unwind \
    --without-ffmpeg > ../build.log 2>&1 || die "configure failed, see $work/build.log"
s4=(wined3d d2d1)                       # go beside S4_Main.exe, 32 bit
wine32=(dwrite windowscodecs kernelbase) # go into a copy of Wine
wine64=(kernelbase)
targets=()
for d in "${s4[@]}" "${wine32[@]}"; do targets+=("dlls/$d/i386-windows/$d.dll"); done
for d in "${wine64[@]}"; do targets+=("dlls/$d/x86_64-windows/$d.dll"); done
nice make -j"$jobs" "${targets[@]}" >> ../build.log 2>&1 || die "The build failed, see $work/build.log"
cd ..

say "4. Finish"
out=$work/out
mkdir -p "$out"/dlls/{s4-folder,wine/i386-windows,wine/x86_64-windows} "$out/plugins"
for d in "${s4[@]}"; do
    f=$out/dlls/s4-folder/$d.dll
    i686-w64-mingw32-strip -o "$f" "build/dlls/$d/i386-windows/$d.dll"
    # Wine marks its own DLLs with this text and ignores such a DLL in a game folder. Clear the mark.
    [ "$(dd if="$f" bs=1 skip=64 count=16 status=none)" = "Wine builtin DLL" ] || die "$d.dll: mark not found"
    dd if=/dev/zero of="$f" bs=1 seek=64 count=16 conv=notrunc status=none
done
for d in "${wine32[@]}"; do i686-w64-mingw32-strip -o "$out/dlls/wine/i386-windows/$d.dll" "build/dlls/$d/i386-windows/$d.dll"; done
for d in "${wine64[@]}"; do x86_64-w64-mingw32-strip -o "$out/dlls/wine/x86_64-windows/$d.dll" "build/dlls/$d/x86_64-windows/$d.dll"; done
cd "$out/plugins"   # the linker takes an address from the name after -o, so give it without a folder
for p in S4TerrainRefresh S4MusicFix; do
    i686-w64-mingw32-gcc -O2 -shared -s -static-libgcc -o "$p.asi" "$here/plugins/$p.c"
done
cd "$out"
chmod 644 dlls/*/*.dll dlls/wine/*/*.dll plugins/*.asi
if grep -rlaF -e "$work" -e "$HOME" .; then die "The files above contain a path of this computer."; fi

say "5. Compare with the ready-made files"
grep -E '\.(dll|asi)$' "$here/SHA256SUMS" > "$work/expected" || true
if [ -s "$work/expected" ] && sha256sum -c "$work/expected"; then
    echo "Identical to the ready-made files."
else
    echo "Not identical. That is normal with other versions of the compiler or flex, or with a patch left out:"
    echo "the ready-made files were built with $(cat "$here/dlls/COMPILER" 2>/dev/null || echo unknown)."
    echo "Yours: $(i686-w64-mingw32-gcc --version | head -1), $(i686-w64-mingw32-ld --version | head -1), $(flex --version)"
fi
echo "Done: $out"

#!/usr/bin/env bash
# Bangun wheel pycairo untuk Pyodide (WebAssembly) dari source resmi:
# zlib, libpng, pixman, cairo (statis, -fPIC) lalu pycairo -> web/dist/*.whl.
# Dijalankan GitHub Actions (.github/workflows/web.yml) di Linux x86-64 dengan
# Python 3.14 (sama dengan Pyodide 314). Resep mengikuti
# github.com/funground-hq/funground-cairo-wasm yang sudah terbukti jalan.
set -euo pipefail

PYODIDE_VERSION=314.0.7
POOL=https://archive.ubuntu.com/ubuntu/pool/main  # mirror tarball upstream
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-$ROOT/build/wasm}"
PREFIX="$WORK/prefix"
OUT="$ROOT/web/dist"
JOBS="$(nproc)"
mkdir -p "$WORK/dl" "$WORK/src" "$PREFIX" "$OUT"

fetch() { # url sha256 -> path; hash wajib cocok
  local file="$WORK/dl/$(basename "$1")"
  [ -s "$file" ] || curl -fsSL --retry 3 -o "$file" "$1"
  echo "$2  $file" | sha256sum -c - >&2
  echo "$file"
}

unpack() { # name tarball -> $WORK/src/name
  rm -rf "$WORK/src/$1" && mkdir -p "$WORK/src/$1"
  tar xf "$2" -C "$WORK/src/$1" --strip-components=1
}

# --- toolchain: pyodide-build + xbuildenv + Emscripten versi Pyodide --------
python -m pip install -q "pyodide-build==0.39.1" meson ninja
pyodide xbuildenv install "$PYODIDE_VERSION"
EMSCRIPTEN_VERSION="$(pyodide config get emscripten_version)"
[ -d "$WORK/emsdk" ] || git clone -q --depth 1 \
  https://github.com/emscripten-core/emsdk.git "$WORK/emsdk"
"$WORK/emsdk/emsdk" install "$EMSCRIPTEN_VERSION" >/dev/null
"$WORK/emsdk/emsdk" activate "$EMSCRIPTEN_VERSION" >/dev/null
# shellcheck disable=SC1091
source "$WORK/emsdk/emsdk_env.sh" >/dev/null
emcc --version | head -1

# Flag sama dengan modul utama Pyodide (wasm exceptions, longjmp), tanpa
# include CPython karena library C tidak memakai Python.h.
CFLAGS="$(pyodide config get cflags | tr ' ' '\n' | grep -v '^-I.*python' | tr '\n' ' ')"
LDFLAGS="-fwasm-exceptions -sSUPPORT_LONGJMP=wasm"
export PKG_CONFIG_LIBDIR="$PREFIX/lib/pkgconfig" PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig"
meson_list() { python -c 'import shlex,sys;print(shlex.split(sys.argv[1]))' "$1"; }
cat > "$WORK/cross.ini" <<EOF
[binaries]
c = 'emcc'
cpp = 'em++'
ar = 'emar'
ranlib = 'emranlib'
strip = 'emstrip'
pkg-config = 'pkg-config'
exe_wrapper = 'node'

[built-in options]
c_args = $(meson_list "$CFLAGS")
cpp_args = $(meson_list "$CFLAGS")
c_link_args = $(meson_list "$LDFLAGS")
cpp_link_args = $(meson_list "$LDFLAGS")

[properties]
needs_exe_wrapper = true
skip_sanity_check = true

[host_machine]
system = 'emscripten'
cpu_family = 'wasm32'
cpu = 'wasm'
endian = 'little'
EOF
MESON=(--cross-file "$WORK/cross.ini" --prefix "$PREFIX" --libdir lib
       --buildtype release -Ddefault_library=static -Db_staticpic=true)

# --- zlib & libpng ---------------------------------------------------------
unpack zlib "$(fetch "$POOL/z/zlib/zlib_1.3.dfsg+really1.3.1.orig.tar.gz" \
  60dd315c07f616887caa029408308a018ace66e3d142726a97db164b3b8f69fb)"
( cd "$WORK/src/zlib"
  CC=emcc AR=emar RANLIB=emranlib CFLAGS="$CFLAGS" LDFLAGS="$LDFLAGS" \
    ./configure --static --prefix="$PREFIX"
  make -j"$JOBS" libz.a && make install )

unpack libpng "$(fetch "$POOL/libp/libpng1.6/libpng1.6_1.6.59.orig.tar.gz" \
  2540302a1844ad2b2b501977abecfa850f265f97b78f065a712ab4074a89f5b5)"
( cd "$WORK/src/libpng"
  emconfigure ./configure --host=wasm32-unknown-emscripten --prefix="$PREFIX" \
    --disable-shared --enable-static --with-pic --disable-tools \
    --enable-hardware-optimizations=no \
    CFLAGS="$CFLAGS" CPPFLAGS="-I$PREFIX/include" LDFLAGS="$LDFLAGS -L$PREFIX/lib"
  emmake make -j"$JOBS" && emmake make install )

# --- pixman & cairo (Pyodide tanpa pthread) --------------------------------
# Python untuk patch: gagal keras bila teks sumber berubah versi.
patch_src() { # file old new count
  python - "$@" <<'EOF'
import sys
path, old, new, count = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
text = open(path).read()
assert text.count(old) == count, f"{path}: pola patch tidak cocok"
open(path, "w").write(text.replace(old, new))
EOF
}

unpack pixman "$(fetch "$POOL/p/pixman/pixman_0.46.4.orig.tar.gz" \
  d09c44ebc3bd5bee7021c79f922fe8fb2fb57f7320f55e97ff9914d2346a591c)"
# emcc menerima -pthread; tanpa ini pixman-1.pc membawa wasm shared-memory
# yang tidak bisa ditautkan ke modul Pyodide.
patch_src "$WORK/src/pixman/meson.build" "dep_threads = dependency('threads')" \
  "dep_threads = dependency('', required : false)" 1
( cd "$WORK/src/pixman"
  meson setup _b "${MESON[@]}" -Dtests=disabled -Ddemos=disabled \
    -Dgtk=disabled -Dlibpng=disabled -Dopenmp=disabled
  meson compile -C _b -j "$JOBS" && meson install -C _b )

unpack cairo "$(fetch "$POOL/c/cairo/cairo_1.18.4.orig.tar.xz" \
  445ed8208a6e4823de1226a74ca319d3600e83f6369f99b14265006599c32ccb)"
patch_src "$WORK/src/cairo/meson.build" \
  "foreach thread_flags : check_thread_flags
  if not conf.has('CAIRO_HAS_PTHREAD')" \
  "conf.set('CAIRO_NO_MUTEX', 1)  # Pyodide single-thread
foreach thread_flags : check_thread_flags
  if false" 1
# Clang Emscripten menolak pixman_image_t** ke parameter _Atomic(void*)*.
patch_src "$WORK/src/cairo/src/cairo-image-source.c" \
  "_cairo_atomic_ptr_cmpxchg (&__pixman_" \
  "_cairo_atomic_ptr_cmpxchg ((cairo_atomic_intptr_t *) &__pixman_" 3
( cd "$WORK/src/cairo"
  meson setup _b "${MESON[@]}" --wrap-mode=nofallback \
    -Dfreetype=disabled -Dfontconfig=disabled -Dxlib=disabled -Dxcb=disabled \
    -Dquartz=disabled -Ddwrite=disabled -Dglib=disabled -Dspectre=disabled \
    -Dsymbol-lookup=disabled -Dtests=disabled -Dgtk_doc=false -Dpng=enabled \
    -Dzlib=enabled -Dlzo=disabled
  meson compile -C _b -j "$JOBS" && meson install -C _b )

# --- wheel pycairo ---------------------------------------------------------
unpack pycairo "$(fetch \
  https://files.pythonhosted.org/packages/source/p/pycairo/pycairo-1.29.2.tar.gz \
  3e69fff74fe64f5ba2dfa31f67c6bdf26413342574047437d2ac520d35e9a489)"
( cd "$WORK/src/pycairo" && pyodide build . --outdir "$OUT" )
ls -l "$OUT"

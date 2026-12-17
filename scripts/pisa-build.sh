#!/usr/bin/env bash
# Build PISA (the efficiency baseline) under ~/pisa without root.
# PISA builds its HTML parser (gumbo) with autotools; where autotools are not installed, this
# compiles gumbo's C sources directly with CMake instead. Nothing else in PISA is changed.
set -euo pipefail
PISA_DIR="${PISA_DIR:-$HOME/pisa}"
if [ ! -d "$PISA_DIR" ]; then
  git clone --recursive --depth 1 https://github.com/pisa-engine/pisa.git "$PISA_DIR"
fi
cd "$PISA_DIR"
echo "PISA $(git log -1 --format='%h %cd' --date=short)"
if ! command -v autoreconf >/dev/null && grep -q "ExternalProject_Add(gumbo-external" CMakeLists.txt; then
  python3 - <<'EOF'
import re
p = "CMakeLists.txt"
s = open(p).read()
start = s.index("ExternalProject_Add(gumbo-external")
end = s.index("add_dependencies( gumbo::gumbo gumbo-external )") + len("add_dependencies( gumbo::gumbo gumbo-external )")
s = s[:start] + """file(GLOB GUMBO_SOURCES ${CMAKE_CURRENT_SOURCE_DIR}/external/gumbo-parser/src/*.c)
add_library(gumbo_static STATIC ${GUMBO_SOURCES})
target_include_directories(gumbo_static PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/external/gumbo-parser/src)
set_target_properties(gumbo_static PROPERTIES POSITION_INDEPENDENT_CODE ON)
add_library(gumbo::gumbo ALIAS gumbo_static)""" + s[end:]
open(p, "w").write(s)
print("patched gumbo build")
EOF
fi
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DPISA_BUILD_TOOLS=ON -DPISA_ENABLE_TESTING=OFF -DPISA_ENABLE_BENCHMARKING=OFF > cmake.log 2>&1 || { tail -30 cmake.log; exit 1; }
make -j"${JOBS:-6}" parse_collection invert compress_inverted_index create_wand_data lexicon evaluate_queries queries 2>&1 | grep -E "error|Error|Built target" | tail -30
ls bin

#!/bin/bash
# Is source/port/simd_sys.loup what gen_simd.py writes, and do its loops give what the portable ones give?
cd "$(dirname "$0")/../.." || exit 1
python3 -I tools/simd/gen_simd.py --check || exit 1
tools/build_tools.sh simd_check && build/simd_check

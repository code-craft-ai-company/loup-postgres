# Third-party code ported into `source/port/`

`port/libm.loup` is the single entry point for the C math library. The functions behind it are
line-by-line Loup ports of permissively licensed C code. No glibc (LGPL) code is ported. Where glibc 2.43
runs its own code, the same algorithm came from that code's permissively licensed origin, or a correctly
rounded algorithm stands in for it.

Each file's header names its source file, the upstream commit and the copyright line. The licence texts
below apply to those files.

| Loup file | Origin | Licence |
| --- | --- | --- |
| `libm_cr_asinh.loup`, `libm_cr_acosh.loup`, `libm_cr_atanh.loup` | CORE-MATH `src/binary64/{asinh,acosh,atanh}` | MIT |
| `libm_cr_erf.loup`, `libm_cr_erf_data.loup` | CORE-MATH `src/binary64/{erf,erfc}` | MIT |
| `libm_cr_gamma.loup`, `libm_cr_gamma_data.loup` | CORE-MATH `src/binary64/{lgamma,tgamma}` | MIT |
| `libm_cr_trig.loup`, `libm_cr_trig_data.loup` | CORE-MATH `src/binary64/{sin,cos}` | MIT |
| `libm_cr_tan.loup`, `libm_cr_tan_data.loup` | CORE-MATH `src/binary64/tan` | MIT |
| `libm_cr_atrig.loup`, `libm_cr_atrig_data.loup` | CORE-MATH `src/binary64/{asin,acos,atan,atan2}` | MIT |
| `libm_cr_cbrt.loup` | CORE-MATH `src/binary64/cbrt` | MIT |
| `libm_aor.loup`, `libm_aor_data.loup` | ARM optimized-routines `math/scalar/ha/{exp,log,pow}*.c` and `math/{exp,log,pow_log}_data.c` | MIT OR Apache-2.0 WITH LLVM-exception (used under MIT) |
| `libm_fdlibm.loup` | Sun fdlibm 5.3 (netlib) `s_expm1.c`, `e_log10.c`, `e_sinh.c`, `e_cosh.c`, `s_tanh.c` | Sun fdlibm notice |
| `libm_fp.loup` (`fma` slow path, `scalbn`) | musl 1.2.5 `src/math/fma.c`, `src/math/scalbn.c` | MIT |

Sources:
- CORE-MATH: https://core-math.gitlabpages.inria.fr/, git commit e2e6db2d8dcb.
- ARM optimized-routines: https://github.com/ARM-software/optimized-routines, commit 414526d7a129.
- fdlibm: https://www.netlib.org/fdlibm/.
- musl: https://musl.libc.org/, release 1.2.5.

## CORE-MATH (MIT)

Copyright holders, per file: Alexei Sibidanov, Paul Zimmermann, Tom Hubrecht and Claude-Pierre
Jeannerod (exact lines in each file's header). For example: "Copyright (c) 2023-2025 Alexei Sibidanov
<sibid@uvic.ca>. This file is part of the CORE-MATH project (https://core-math.gitlabpages.inria.fr/)."

```
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## ARM optimized-routines (MIT, chosen from MIT OR Apache-2.0 WITH LLVM-exception)

```
Copyright (c) 1999-2022, Arm Limited.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Sun fdlibm

```
Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved.

Developed at SunSoft, a Sun Microsystems, Inc. business.
Permission to use, copy, modify, and distribute this
software is freely granted, provided that this notice
is preserved.
```

## musl (MIT)

```
Copyright © 2005-2020 Rich Felker, et al.

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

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
| `xml/*.loup` | libxml2 2.9.14 `parser.c`, `SAX2.c`, `tree.c`, `valid.c`, `entities.c`, `xmlsave.c`, `HTMLtree.c`, `xpath.c`, `uri.c`, `chvalid.c` | MIT (text in `xml/LICENSE.md`) |
| `xml/xslt*.loup` | libxslt 1.1.39 `attributes.c`, `attrvt.c`, `functions.c`, `imports.c`, `keys.c`, `namespaces.c`, `numbers.c`, `pattern.c`, `preproc.c`, `templates.c`, `transform.c`, `variables.c`, `xslt.c`, `xsltutils.c` | MIT (text in `xml/LICENSE.md`) |
| `krb5/*.loup` | MIT Kerberos 1.20.1 `src/lib/{crypto,krb5,gssapi}` | MIT and others (texts in `krb5/LICENSE.md`) |
| `icu/*.loup`, `tcl/*.loup`, `python/` | ICU, Tcl, CPython | texts in each directory's `LICENSE.md` |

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

## SHA-2: `common/sha2.loup` (BSD 3-clause)

`source/common/sha2.loup` follows upstream's `src/common/sha2.c` (PostgreSQL's fallback SHA-224/256/384/512),
which is OpenBSD's `sha2.c` 1.6 by Aaron D. Gifford. The algorithm, constants and initial values are FIPS 180-4's;
the code is written anew in Loup, and this notice is kept as upstream keeps it.

```
Copyright (c) 2000-2001, Aaron D. Gifford
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions
are met:
1. Redistributions of source code must retain the above copyright
   notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright
   notice, this list of conditions and the following disclaimer in the
   documentation and/or other materials provided with the distribution.
3. Neither the name of the copyright holder nor the names of contributors
   may be used to endorse or promote products derived from this software
   without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTOR(S) ``AS IS'' AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTOR(S) BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
SUCH DAMAGE.
```

## DES crypt(): `contrib/pgcrypto/crypt_des.loup` (BSD 3-clause)

`source/contrib/pgcrypto/crypt_des.loup` follows upstream's `contrib/pgcrypto/crypt-des.c`, which is FreeSec by David
Burren. The code is written anew in Loup, and this notice is kept as upstream keeps it.

```
Copyright (c) 1994 David Burren
All rights reserved.

Adapted for FreeBSD-2.0 by Geoffrey M. Rehmet
   this file should now *only* export crypt(), in order to make
   binaries of libcrypt exportable from the USA

Adapted for FreeBSD-4.0 by Mark R V Murray
   this file should now *only* export px_crypt_des(), in order to make
   a module that can be optionally included in libcrypt.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions
are met:
1. Redistributions of source code must retain the above copyright
   notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright
   notice, this list of conditions and the following disclaimer in the
   documentation and/or other materials provided with the distribution.
3. Neither the name of the author nor the names of other contributors
   may be used to endorse or promote products derived from this software
   without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
SUCH DAMAGE.
```

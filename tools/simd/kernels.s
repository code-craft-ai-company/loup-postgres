# The instruction versions of the hot loops, for x86-64. tools/simd/gen_simd.py assembles this file with GNU as and
# writes source/port/simd_sys.loup, where every instruction stands as the bytes `as` made of it: loup-llbe's assembler
# knows only a few vector instructions.
#
#   #@ name(regs) doc     starts a kernel; each register gets an argument, the result is what rax holds.
#
# The kernels may change rax, rcx, rdx, rsi, rdi, r8-r11 and every vector register; those are all the caller's to save.
.intel_syntax noprefix

# Sixteen words at \at with a byte in each, as sixteen bytes; uses xmm11 to xmm13.
.macro  pack16 to, base, at
        movdqu  \to, xmmword ptr [\base + \at]
        movdqu  xmm11, xmmword ptr [\base + \at + 16]
        packusdw \to, xmm11
        movdqu  xmm11, xmmword ptr [\base + \at + 32]
        movdqu  xmm12, xmmword ptr [\base + \at + 48]
        packusdw xmm11, xmm12
        packusdw \to, xmm11
        movdqu  xmm11, xmmword ptr [\base + \at + 64]
        movdqu  xmm12, xmmword ptr [\base + \at + 80]
        packusdw xmm11, xmm12
        movdqu  xmm12, xmmword ptr [\base + \at + 96]
        movdqu  xmm13, xmmword ptr [\base + \at + 112]
        packusdw xmm12, xmm13
        packusdw xmm11, xmm12
        packuswb \to, xmm11
.endm
# The other way: the bytes of \from, a word for each. Changes \from and xmm11.
.macro  unpack16 from, base, at
.irp    k, 0, 16, 32, 48, 64, 80, 96
        pmovzxbq xmm11, \from
        movdqu  xmmword ptr [\base + \at + \k], xmm11
        psrldq  \from, 2
.endr
        pmovzxbq xmm11, \from
        movdqu  xmmword ptr [\base + \at + 112], xmm11
.endm

#@ asmCpuFeatures() Which instructions the processor has: 1 SSE4.2 with crc32, 2 AVX2 the system saves, 4 SHA with SSSE3, 8 AES with PCLMULQDQ.
        mov     r8, rbx
        mov     eax, 1
        xor     ecx, ecx
        cpuid
        mov     r9d, ecx
        mov     r11d, eax
        xor     r10d, r10d
        bt      r9d, 20
        jnc     1f
        or      r10d, 1
1:      mov     eax, 7
        xor     ecx, ecx
        cpuid
        mov     r11d, ebx
        bt      r9d, 27
        jnc     2f
        xor     ecx, ecx
        xgetbv
        and     eax, 6
        cmp     eax, 6
        jne     2f
        bt      r11d, 5
        jnc     2f
        or      r10d, 2
2:      bt      r11d, 29
        jnc     3f
        bt      r9d, 9
        jnc     3f
        bt      r9d, 19
        jnc     3f
        or      r10d, 4
3:      and     r9d, 0x2080202
        cmp     r9d, 0x2080202
        jne     4f
        or      r10d, 8
4:      mov     rbx, r8
        mov     eax, r10d

#@ asmCrc32cWords(rdi rsi rdx) CRC-32C of rsi words at rdi, continued from rdx (not yet inverted).
        mov     eax, edx
        mov     rcx, rsi
        shr     rcx, 2
        jz      2f
1:      crc32   rax, qword ptr [rdi]
        crc32   rax, qword ptr [rdi + 8]
        crc32   rax, qword ptr [rdi + 16]
        crc32   rax, qword ptr [rdi + 24]
        add     rdi, 32
        dec     rcx
        jnz     1b
2:      and     esi, 3
        jz      4f
3:      crc32   rax, qword ptr [rdi]
        add     rdi, 8
        dec     esi
        jnz     3b
4:

#@ asmCrc32cBytes(rdi rsi rdx) CRC-32C of rsi bytes, one in each word at rdi, continued from rdx (not yet inverted).
        mov     eax, edx
        test    rsi, rsi
        jz      2f
1:      crc32   eax, byte ptr [rdi]
        add     rdi, 8
        dec     rsi
        jnz     1b
2:

#@ asmChecksumPage(rdi rsi) The 32 sums of pg_checksum_block of the page at rdi, xored; rsi: the 32 offsets, packed.
        vmovdqu ymm0, ymmword ptr [rsi]
        vmovdqu ymm1, ymmword ptr [rsi + 32]
        vmovdqu ymm2, ymmword ptr [rsi + 64]
        vmovdqu ymm3, ymmword ptr [rsi + 96]
        mov     eax, 16777619
        vmovd   xmm15, eax
        vpbroadcastd ymm15, xmm15
        xor     eax, eax
        vmovdqu xmm4, xmmword ptr [rdi]
        vpinsrw xmm4, xmm4, eax, 4
        vinserti128 ymm4, ymm4, xmmword ptr [rdi + 16], 1
        mov     ecx, 66
        jmp     2f
1:      vmovdqu ymm4, ymmword ptr [rdi]
2:      vpxor   ymm0, ymm0, ymm4
        vpxor   ymm1, ymm1, ymmword ptr [rdi + 32]
        vpxor   ymm2, ymm2, ymmword ptr [rdi + 64]
        vpxor   ymm3, ymm3, ymmword ptr [rdi + 96]
        add     rdi, 128
3:      vpsrld  ymm8, ymm0, 17
        vpsrld  ymm9, ymm1, 17
        vpsrld  ymm10, ymm2, 17
        vpsrld  ymm11, ymm3, 17
        vpmulld ymm0, ymm0, ymm15
        vpmulld ymm1, ymm1, ymm15
        vpmulld ymm2, ymm2, ymm15
        vpmulld ymm3, ymm3, ymm15
        vpxor   ymm0, ymm0, ymm8
        vpxor   ymm1, ymm1, ymm9
        vpxor   ymm2, ymm2, ymm10
        vpxor   ymm3, ymm3, ymm11
        dec     ecx
        jz      4f
        cmp     ecx, 2
        ja      1b
        jmp     3b
4:      vpxor   ymm0, ymm0, ymm1
        vpxor   ymm2, ymm2, ymm3
        vpxor   ymm0, ymm0, ymm2
        vextracti128 xmm1, ymm0, 1
        vpxor   xmm0, xmm0, xmm1
        vpshufd xmm1, xmm0, 78
        vpxor   xmm0, xmm0, xmm1
        vpshufd xmm1, xmm0, 177
        vpxor   xmm0, xmm0, xmm1
        vmovd   eax, xmm0
        vzeroupper

#@ asmSha256Blocks(rdi rsi rdx rcx) SHA-256 of rdx blocks at rsi (a byte in each word) into the state at rdi (a value in each word); rcx: the 64 constants, packed.
        # the byte order of the message's words
        mov     rax, 0x0405060700010203
        movq    xmm8, rax
        mov     rax, 0x0c0d0e0f08090a0b
        pinsrq  xmm8, rax, 1
        # the state as the instructions want it: xmm1 = ABEF, xmm2 = CDGH, highest first
        movd    xmm1, dword ptr [rdi + 40]
        pinsrd  xmm1, dword ptr [rdi + 32], 1
        pinsrd  xmm1, dword ptr [rdi + 8], 2
        pinsrd  xmm1, dword ptr [rdi], 3
        movd    xmm2, dword ptr [rdi + 56]
        pinsrd  xmm2, dword ptr [rdi + 48], 1
        pinsrd  xmm2, dword ptr [rdi + 24], 2
        pinsrd  xmm2, dword ptr [rdi + 16], 3
1:      movdqa  xmm9, xmm1
        movdqa  xmm10, xmm2
.macro  rounds msg, at
        movdqu  xmm0, xmmword ptr [rcx + \at]
        paddd   xmm0, \msg
        sha256rnds2 xmm2, xmm1
        pshufd  xmm0, xmm0, 14
        sha256rnds2 xmm1, xmm2
.endm
.macro  schedule a, b, c, d
        sha256msg1 \a, \b
        movdqa  xmm11, \d
        palignr xmm11, \c, 4
        paddd   \a, xmm11
        sha256msg2 \a, \d
.endm
        pack16  xmm3, rsi, 0
        pshufb  xmm3, xmm8
        pack16  xmm4, rsi, 128
        pshufb  xmm4, xmm8
        pack16  xmm5, rsi, 256
        pshufb  xmm5, xmm8
        pack16  xmm6, rsi, 384
        pshufb  xmm6, xmm8
        rounds  xmm3, 0
        rounds  xmm4, 16
        rounds  xmm5, 32
        rounds  xmm6, 48
.irp    at, 64, 128, 192
        schedule xmm3, xmm4, xmm5, xmm6
        rounds  xmm3, \at
        schedule xmm4, xmm5, xmm6, xmm3
        rounds  xmm4, \at + 16
        schedule xmm5, xmm6, xmm3, xmm4
        rounds  xmm5, \at + 32
        schedule xmm6, xmm3, xmm4, xmm5
        rounds  xmm6, \at + 48
.endr
        paddd   xmm1, xmm9
        paddd   xmm2, xmm10
        add     rsi, 512
        dec     rdx
        jnz     1b
        pextrd  eax, xmm1, 3
        mov     [rdi], rax
        pextrd  eax, xmm1, 2
        mov     [rdi + 8], rax
        pextrd  eax, xmm2, 3
        mov     [rdi + 16], rax
        pextrd  eax, xmm2, 2
        mov     [rdi + 24], rax
        pextrd  eax, xmm1, 1
        mov     [rdi + 32], rax
        movd    eax, xmm1
        mov     [rdi + 40], rax
        pextrd  eax, xmm2, 1
        mov     [rdi + 48], rax
        movd    eax, xmm2
        mov     [rdi + 56], rax

#@ asmAesCtr(rdi rsi rdx rcx) AES in counter mode: rdx blocks at rdi, a byte in each word, to rsi. rcx: the counter block as a number (2 words; it is left counted up), the number of rounds, a word unused, the round keys.
        mov     rax, 0x08090a0b0c0d0e0f
        movq    xmm14, rax
        mov     rax, 0x0001020304050607
        pinsrq  xmm14, rax, 1
        mov     eax, 1
        movd    xmm15, eax
        movdqu  xmm10, xmmword ptr [rcx]
        mov     r8, [rcx + 16]
        shl     r8, 4
        lea     r8, [rcx + r8 + 32]
        # r8: the last round key; xmm5: the first
        movdqu  xmm5, xmmword ptr [rcx + 32]
        sub     rdx, 4
        jb      3f
1:
.irp    r, xmm0, xmm1, xmm2, xmm3
        movdqa  \r, xmm10
        pshufb  \r, xmm14
        paddd   xmm10, xmm15
        pxor    \r, xmm5
.endr
        lea     r9, [rcx + 48]
2:      movdqu  xmm4, xmmword ptr [r9]
.irp    r, xmm0, xmm1, xmm2, xmm3
        aesenc  \r, xmm4
.endr
        add     r9, 16
        cmp     r9, r8
        jb      2b
        movdqu  xmm4, xmmword ptr [r8]
        aesenclast xmm0, xmm4
        aesenclast xmm1, xmm4
        aesenclast xmm2, xmm4
        aesenclast xmm3, xmm4
        pack16  xmm4, rdi, 0
        pxor    xmm0, xmm4
        unpack16 xmm0, rsi, 0
        pack16  xmm4, rdi, 128
        pxor    xmm1, xmm4
        unpack16 xmm1, rsi, 128
        pack16  xmm4, rdi, 256
        pxor    xmm2, xmm4
        unpack16 xmm2, rsi, 256
        pack16  xmm4, rdi, 384
        pxor    xmm3, xmm4
        unpack16 xmm3, rsi, 384
        add     rdi, 512
        add     rsi, 512
        sub     rdx, 4
        jae     1b
3:      add     rdx, 4
        jz      6f
4:      movdqa  xmm0, xmm10
        pshufb  xmm0, xmm14
        paddd   xmm10, xmm15
        pxor    xmm0, xmm5
        lea     r9, [rcx + 48]
5:      movdqu  xmm4, xmmword ptr [r9]
        aesenc  xmm0, xmm4
        add     r9, 16
        cmp     r9, r8
        jb      5b
        movdqu  xmm4, xmmword ptr [r8]
        aesenclast xmm0, xmm4
        pack16  xmm4, rdi, 0
        pxor    xmm0, xmm4
        unpack16 xmm0, rsi, 0
        add     rdi, 128
        add     rsi, 128
        dec     rdx
        jnz     4b
6:      movdqu  xmmword ptr [rcx], xmm10

#@ asmGhash(rdi rsi rdx) GCM's hash of rsi blocks at rdi, a byte in each word. rdx: the hash key and the hash so far, each as a number of two words; the hash is left there.
        mov     rax, 0x08090a0b0c0d0e0f
        movq    xmm14, rax
        mov     rax, 0x0001020304050607
        pinsrq  xmm14, rax, 1
        movdqu  xmm15, xmmword ptr [rdx]
        movdqu  xmm0, xmmword ptr [rdx + 16]
        test    rsi, rsi
        jz      2f
1:      pack16  xmm1, rdi, 0
        pshufb  xmm1, xmm14
        pxor    xmm0, xmm1
        # the product, 256 bits in xmm4:xmm1
        movdqa  xmm1, xmm0
        pclmulqdq xmm1, xmm15, 0
        movdqa  xmm2, xmm0
        pclmulqdq xmm2, xmm15, 16
        movdqa  xmm3, xmm0
        pclmulqdq xmm3, xmm15, 1
        movdqa  xmm4, xmm0
        pclmulqdq xmm4, xmm15, 17
        pxor    xmm2, xmm3
        movdqa  xmm3, xmm2
        pslldq  xmm3, 8
        psrldq  xmm2, 8
        pxor    xmm1, xmm3
        pxor    xmm4, xmm2
        # one bit to the left, as the bits of GCM's numbers run the other way
        movdqa  xmm5, xmm1
        psrld   xmm5, 31
        movdqa  xmm6, xmm4
        psrld   xmm6, 31
        pslld   xmm1, 1
        pslld   xmm4, 1
        movdqa  xmm7, xmm5
        psrldq  xmm7, 12
        pslldq  xmm6, 4
        pslldq  xmm5, 4
        por     xmm1, xmm5
        por     xmm4, xmm6
        por     xmm4, xmm7
        # modulo x^128 + x^7 + x^2 + x + 1
        movdqa  xmm5, xmm1
        pslld   xmm5, 31
        movdqa  xmm6, xmm1
        pslld   xmm6, 30
        movdqa  xmm7, xmm1
        pslld   xmm7, 25
        pxor    xmm5, xmm6
        pxor    xmm5, xmm7
        movdqa  xmm6, xmm5
        psrldq  xmm6, 4
        pslldq  xmm5, 12
        pxor    xmm1, xmm5
        movdqa  xmm2, xmm1
        psrld   xmm2, 1
        movdqa  xmm3, xmm1
        psrld   xmm3, 2
        movdqa  xmm5, xmm1
        psrld   xmm5, 7
        pxor    xmm2, xmm3
        pxor    xmm2, xmm5
        pxor    xmm2, xmm6
        pxor    xmm1, xmm2
        movdqa  xmm0, xmm4
        pxor    xmm0, xmm1
        add     rdi, 128
        dec     rsi
        jnz     1b
2:      movdqu  xmmword ptr [rdx + 16], xmm0

#@ asmPackBytes(rdi rsi rdx) The bytes of 16 * rdx words at rdi, one in each, side by side at rsi.
        test    rdx, rdx
        jz      2f
1:      pack16  xmm0, rdi, 0
        movdqu  xmmword ptr [rsi], xmm0
        add     rdi, 128
        add     rsi, 16
        dec     rdx
        jnz     1b
2:

#@ asmUnpackBytes(rdi rsi rdx) The 16 * rdx bytes at rdi, each in a word of its own at rsi.
        test    rdx, rdx
        jz      2f
1:      movdqu  xmm0, xmmword ptr [rdi]
        unpack16 xmm0, rsi, 0
        add     rdi, 16
        add     rsi, 128
        dec     rdx
        jnz     1b
2:

#@ asmFirstDifference(rdi rsi rdx) Where the rdx bytes at rdi and those at rsi differ first, rdx where they do not.
        xor     eax, eax
        cmp     rdx, 16
        jb      3f
1:      lea     rcx, [rax + 16]
        cmp     rcx, rdx
        ja      2f
        movdqu  xmm0, xmmword ptr [rdi + rax]
        movdqu  xmm1, xmmword ptr [rsi + rax]
        pcmpeqb xmm0, xmm1
        pmovmskb ecx, xmm0
        xor     ecx, 0xffff
        jnz     4f
        add     rax, 16
        jmp     1b
2:      cmp     rax, rdx
        je      9f
        lea     rax, [rdx - 16]
        movdqu  xmm0, xmmword ptr [rdi + rax]
        movdqu  xmm1, xmmword ptr [rsi + rax]
        pcmpeqb xmm0, xmm1
        pmovmskb ecx, xmm0
        xor     ecx, 0xffff
        jnz     4f
        mov     rax, rdx
        jmp     9f
4:      bsf     ecx, ecx
        add     rax, rcx
        jmp     9f
3:      cmp     rdx, 8
        jb      5f
        mov     r8, qword ptr [rdi]
        xor     r8, qword ptr [rsi]
        jnz     6f
        lea     rax, [rdx - 8]
        mov     r8, qword ptr [rdi + rax]
        xor     r8, qword ptr [rsi + rax]
        jnz     6f
        mov     rax, rdx
        jmp     9f
6:      bsf     r8, r8
        shr     r8, 3
        add     rax, r8
        jmp     9f
5:      cmp     rax, rdx
        jae     9f
        movzx   ecx, byte ptr [rdi + rax]
        cmp     cl, byte ptr [rsi + rax]
        jne     9f
        inc     rax
        jmp     5b
9:

#@ asmFlipCase(rdi rsi rdx) Change the case of the 26 ASCII letters from rdx on in the 16 * rsi bytes at rdi.
        test    rsi, rsi
        jz      2f
        mov     eax, 0x80
        sub     eax, edx
        movd    xmm3, eax
        punpcklbw xmm3, xmm3
        punpcklwd xmm3, xmm3
        pshufd  xmm3, xmm3, 0
        mov     eax, 0x9a9a9a9a
        movd    xmm4, eax
        pshufd  xmm4, xmm4, 0
        mov     eax, 0x20202020
        movd    xmm5, eax
        pshufd  xmm5, xmm5, 0
1:      movdqu  xmm0, xmmword ptr [rdi]
        movdqa  xmm1, xmm0
        paddb   xmm1, xmm3
        movdqa  xmm2, xmm4
        pcmpgtb xmm2, xmm1
        pand    xmm2, xmm5
        pxor    xmm0, xmm2
        movdqu  xmmword ptr [rdi], xmm0
        add     rdi, 16
        dec     rsi
        jnz     1b
2:

#@ asmMoveBytes(rdi rsi rdx) memmove of the rdx bytes at rsi to rdi, whichever way they overlap.
        cmp     rdx, 16
        jb      5f
        cmp     rdi, rsi
        ja      3f
# the last 16 bytes are read before anything is written over them
        movdqu  xmm2, xmmword ptr [rsi + rdx - 16]
        lea     r8, [rdi + rdx - 16]
        sub     rdx, 16
        jz      2f
        xor     ecx, ecx
1:      movdqu  xmm0, xmmword ptr [rsi + rcx]
        movdqu  xmmword ptr [rdi + rcx], xmm0
        add     rcx, 16
        cmp     rcx, rdx
        jb      1b
2:      movdqu  xmmword ptr [r8], xmm2
        jmp     9f
# from the end, the first 16 bytes read beforehand
3:      movdqu  xmm2, xmmword ptr [rsi]
4:      movdqu  xmm0, xmmword ptr [rsi + rdx - 16]
        movdqu  xmmword ptr [rdi + rdx - 16], xmm0
        sub     rdx, 16
        cmp     rdx, 16
        ja      4b
        movdqu  xmmword ptr [rdi], xmm2
        jmp     9f
5:      cmp     rdx, 8
        jb      6f
        mov     r8, qword ptr [rsi]
        mov     r9, qword ptr [rsi + rdx - 8]
        mov     qword ptr [rdi], r8
        mov     qword ptr [rdi + rdx - 8], r9
        jmp     9f
6:      cmp     rdx, 4
        jb      7f
        mov     r8d, dword ptr [rsi]
        mov     r9d, dword ptr [rsi + rdx - 4]
        mov     dword ptr [rdi], r8d
        mov     dword ptr [rdi + rdx - 4], r9d
        jmp     9f
7:      test    rdx, rdx
        jz      9f
        movzx   r8d, byte ptr [rsi]
        movzx   r9d, byte ptr [rsi + rdx - 1]
        mov     rcx, rdx
        shr     rcx, 1
        movzx   r10d, byte ptr [rsi + rcx]
        mov     byte ptr [rdi], r8b
        mov     byte ptr [rdi + rcx], r10b
        mov     byte ptr [rdi + rdx - 1], r9b
9:

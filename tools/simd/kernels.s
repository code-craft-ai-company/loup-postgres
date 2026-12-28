# The instruction versions of the hot loops, for x86-64. tools/simd/gen_simd.py assembles this file with GNU as and
# writes source/port/simd_sys.loup, where every instruction stands as the bytes `as` made of it: loup-llbe's assembler
# knows only a few vector instructions.
#
#   #@ name(regs) doc     starts a kernel; each register gets an argument, the result is what rax holds.
#
# The kernels may change rax, rcx, rdx, rsi, rdi, r8-r11 and every vector register; those are all the caller's to save.
.intel_syntax noprefix

#@ asmCpuFeatures() Which instructions the processor has: 1 SSE4.2 with crc32, 2 AVX2 the system saves, 4 SHA with SSSE3.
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
3:      mov     rbx, r8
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
.macro  pack16 to, at
        movdqu  \to, xmmword ptr [rsi + \at]
        movdqu  xmm11, xmmword ptr [rsi + \at + 16]
        packusdw \to, xmm11
        movdqu  xmm11, xmmword ptr [rsi + \at + 32]
        movdqu  xmm12, xmmword ptr [rsi + \at + 48]
        packusdw xmm11, xmm12
        packusdw \to, xmm11
        movdqu  xmm11, xmmword ptr [rsi + \at + 64]
        movdqu  xmm12, xmmword ptr [rsi + \at + 80]
        packusdw xmm11, xmm12
        movdqu  xmm12, xmmword ptr [rsi + \at + 96]
        movdqu  xmm13, xmmword ptr [rsi + \at + 112]
        packusdw xmm12, xmm13
        packusdw xmm11, xmm12
        packuswb \to, xmm11
        pshufb  \to, xmm8
.endm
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
        pack16  xmm3, 0
        pack16  xmm4, 128
        pack16  xmm5, 256
        pack16  xmm6, 384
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

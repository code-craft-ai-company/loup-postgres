binary
%%%
binary foo
%%%
binary encode
%%%
binary encode foo x
%%%
binary encode hex
%%%
binary encode hex a b
%%%
binary encode base64 -x 3 a
%%%
binary encode base64 -maxlen x a
%%%
binary encode base64 -maxlen 10 -wrapchar | abcdefghijklmnopqrstuvwxyz
%%%
binary encode base64 -maxlen 3 abcdefghij
%%%
binary encode base64 -maxlen 0 abc
%%%
binary encode base64 -maxlen -1 abc
%%%
binary encode uuencode abc
%%%
binary encode uuencode -maxlen 10 abcdefghijklmnopqrstuvwxyz
%%%
binary encode uuencode -wrapchar | abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz
%%%
binary encode uuencode -maxlen 3 a
%%%
binary encode uuencode ""
%%%
binary decode
%%%
binary decode hex
%%%
binary decode hex 616
%%%
binary decode hex 6x1
%%%
binary decode hex -strict "61 62"
%%%
binary decode hex "61 62"
%%%
binary decode hex -strict 6x
%%%
binary decode hex -foo 61
%%%
binary decode base64 YWJj
%%%
binary decode base64 YWI=
%%%
binary decode base64 YQ==
%%%
binary decode base64 YQ=
%%%
binary decode base64 YQ
%%%
binary decode base64 Y
%%%
binary decode base64 Y=
%%%
binary decode base64 =
%%%
binary decode base64 -strict "YW Jj"
%%%
binary decode base64 "YW\nJj"
%%%
binary decode base64 "YW!Jj"
%%%
binary decode base64 -strict "YWJj\n"
%%%
binary decode base64 YQ==YQ==
%%%
binary decode base64 YWJjZ
%%%
binary decode uuencode "#86)C\n"
%%%
binary decode uuencode "#86)C"
%%%
binary decode uuencode "#86"
%%%
binary decode uuencode x
%%%
binary decode uuencode -strict " #86)C"
%%%
binary decode uuencode ""
%%%
encoding
%%%
encoding foo
%%%
encoding names x
%%%
encoding convertto foo a
%%%
encoding convertto utf-8 é
%%%
encoding convertfrom utf-8 Ã©
%%%
encoding convertto
%%%
encoding convertfrom iso8859-1 é
%%%
encoding convertto iso8859-1 €
%%%
encoding convertto ascii é
%%%
encoding system foo
%%%
encoding system utf-8
%%%
encoding convertto unicode a€
%%%
encoding convertto é
%%%
encoding convertto identity é
%%%
encoding convertto a b c
%%%
encoding convertfrom utf-8 a\xff\xc3
%%%
binary format
%%%
binary format a
%%%
binary format z a
%%%
binary format a* é
%%%
binary format a5A5 ab cd
%%%
binary format a* €
%%%
binary format b5b* 10101 1111000011
%%%
binary format B5B*B2 10101 1111000011 1
%%%
binary format b 2
%%%
binary format b3 1a
%%%
binary format H3h3H* abc abc 1
%%%
binary format H g
%%%
binary format c {1 2}
%%%
binary format c2 {1 2 3}
%%%
binary format c3 {1 2}
%%%
binary format c* {1 -1 300}
%%%
binary format c x
%%%
binary format c {1 x}
%%%
binary format c* x
%%%
binary format sS 258 258
%%%
binary format tintInmw 1 2 3 4 5 6 7 8
%%%
binary format iI 1 2
%%%
binary format wW 1 2
%%%
binary format fdrRqQ 1.5 1.5 1.5 1.5 1.5 1.5
%%%
binary format f x
%%%
binary format f {1 x}
%%%
binary format f 1e50
%%%
binary format d* {1 2}
%%%
binary format x3X1a b
%%%
binary format x*
%%%
binary format a3X*a abc d
%%%
binary format a3X5a abc d
%%%
binary format a@5a a b
%%%
binary format a@ x
%%%
binary format a5@*a x b
%%%
binary format a3@1a abc d
%%%
binary format {a  c} a 1
%%%
binary format a0 x
%%%
binary format c0 1
%%%
binary format c 1 2
%%%
binary format i 99999999999
%%%
binary format c 99999999999999999999999
%%%
binary format w 18446744073709551615
%%%
binary scan
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc a x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc a*a x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc a
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc a1a1 x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan {ab  } A* x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "ab \x00 " A* x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "ab \x00 " a* x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc b*B* x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc b5B5 x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc H*  x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc h3H x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01" cucu x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01" c* x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01" cu* x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" sS x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" susu x y
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" i x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" iu x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" I x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" Iu x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" s3 x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff" s2 x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff\xff\xff\xff\xff" wu x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan "\xff\x01\x02\xff\xff\xff\xff\xff" W x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh f2 x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh d x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh Q x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh xaX2ax*a x y z
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh @3aX*a@20a x y z
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh @a x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc z x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abcdefgh a2a0c0a x y z w
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan abc @*a x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan {} c x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan {} a* x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
%%%
binary scan {} a x
list [info exists x] [expr {[info exists x]?$x:{}}] [info exists y] [expr {[info exists y]?$y:{}}] [expr {[info exists z]?$z:{}}] [info exists w]
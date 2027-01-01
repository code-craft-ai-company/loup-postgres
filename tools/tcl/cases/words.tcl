set a
%%%
set a 1 2
%%%
set
%%%
set a {1 2}
%%%
set a "x y"; set b $a
%%%
set a b; set $a 5; set b
%%%
set a(1) 2; set a(1)
%%%
set a(1) 2; set a
%%%
set a 1; set a(1)
%%%
set a 1; set a(1) 2
%%%
set a(1) 2; set a 3
%%%
set a(1) 2; set a(2)
%%%
set {a b} 3; set c ${a b}
%%%
set a 1; set b "$a$a"
%%%
set a 1; set b $a.x
%%%
set a 1; set b "${a}x"
%%%
set a 1; set b $a(x
%%%
set a 1;set b {$a}
%%%
set b "[set a 3]x[set a 4]"
%%%
set b [set a 3; set a 4]
%%%
set b a\ b
%%%
set b a\nb
%%%
set b "a\tb"
%%%
set b {a\tb}
%%%
set b \x41\101\u41\U41
%%%
set b "\xzz"
%%%
set b \
 5
%%%
set b "a\
   b"
%%%
set b {a\
   b}
%%%
set b $
%%%
set b $$
%%%
set b "$ "
%%%
set b $::tcl_version
%%%
set b $::nosuch::x
%%%
set ::nosuch::x 1
%%%
set b a"b
%%%
set b a{b
%%%
set b "a"b
%%%
set b {a}b
%%%
set b [
%%%
set b "a
%%%
set b ]
%%%
set b a]
%%%
{set} b 5
%%%
"set" b 6
%%%
\x73et b 7
%%%
# comment
%%%
# comment \
set b 4
%%%
set b 1 # not a comment
%%%
set b 1 ;# a comment
%%%
;;set b 4;;
%%%
list {*}{1 2 3}
%%%
list a {*}{} b
%%%
list {*}[list a b] c
%%%
list {*}"a b"
%%%
list {*} a
%%%
list {*}{a {b}
%%%
{*}{set b 4}
%%%
{*}{}
%%%
nosuch
%%%
nosuch a b
%%%
::nosuch a
%%%
nosuch::x a
%%%
set b [nosuch]
%%%
set b "a[nosuch x]b"
%%%
set x [list a [list b [nosuch]]]
%%%
list a b c
%%%
list "a b" c
%%%
list {} a
%%%
list "a{b"
%%%
list "a}b"
%%%
list a\\
%%%
list "a\"b"
%%%
list {a"b}
%%%
list {"ab}
%%%
list {[a]}
%%%
list {$a}
%%%
list {a;b}
%%%
list "a\nb"
%%%
list \#a
%%%
list a #b
%%%
list #a
%%%
list {a\b}
%%%
list "{a"
%%%
list "a b\\"
%%%
list "a b}"
%%%
list \{a\ b
%%%
list ~a *b
%%%
list "\x01"
%%%
list é
%%%
string length [list "a b" "{" "}" "\\"]
%%%
concat a b {c d}
%%%
concat a {} b
%%%
concat { a } { b }
%%%
concat
%%%
concat {a b}
%%%
concat { a b }
%%%
concat [list a b] [list "c d"]
%%%
join {a b c} ,
%%%
join {a {b c} d}
%%%
join a b c
%%%
join
%%%
join {a b} {}
%%%
split a,b,c ,
%%%
split "a b  c"
%%%
split abc {}
%%%
split a,b;c ",;"
%%%
split {} ,
%%%
split
%%%
split ",a," ,
%%%
split aébc é
%%%
llength {a b {c d}}
%%%
llength {a {b}
%%%
llength "a \{b"
%%%
llength {a {b}c}
%%%
llength {a "b"c}
%%%
llength {a "b}
%%%
llength
%%%
llength {}
%%%
llength "  "
%%%
lindex {a b c} 1
%%%
lindex {a b c} end
%%%
lindex {a b c} end-1
%%%
lindex {a b c} 5
%%%
lindex {a b c} -1
%%%
lindex {a b c} x
%%%
lindex {a b c} 1+1
%%%
lindex {a b c} end+1
%%%
lindex {a {b c} d} 1 1
%%%
lindex {a {b c} d} {1 1}
%%%
lindex {a b c}
%%%
lindex {a b c} {}
%%%
lindex
%%%
lrange {a b c d} 1 2
%%%
lrange {a b c d} 1 end
%%%
lrange {a b c d} -1 1
%%%
lrange {a b c d} 2 1
%%%
lrange {a b c d} 1 99
%%%
lrange {a b} 0
%%%
linsert {a b c} 1 x y
%%%
linsert {a b c} end x
%%%
linsert {a b c} end-1 x
%%%
linsert {a b c} 99 x
%%%
linsert {a b c} -5 x
%%%
linsert {a b c} 1
%%%
linsert a
%%%
lreplace {a b c d} 1 2 x y z
%%%
lreplace {a b c d} 1 2
%%%
lreplace {a b c d} 0 -1 x
%%%
lreplace {a b c d} end end
%%%
lreplace {a b c d} 2 0 x
%%%
lreplace {} 0 0 x
%%%
lreplace {a} 5 6 x
%%%
lreverse {a b c}
%%%
lrepeat 3 a b
%%%
lrepeat 0 a
%%%
lrepeat -1 a
%%%
lrepeat x a
%%%
lrepeat 2
%%%
lsearch {a b c} b
%%%
lsearch {a b c} x
%%%
lsearch {a b c} ?
%%%
lsearch -exact {a b c} ?
%%%
lsearch -regexp {abc bcd cde} ^b
%%%
lsearch -all {a b a} a
%%%
lsearch -all -inline {abc bcd abd} a*
%%%
lsearch -inline {abc bcd abd} a*
%%%
lsearch -inline {abc} x
%%%
lsearch -not {a a b} a
%%%
lsearch -all -not {a a b} a
%%%
lsearch -start 1 {a b a} a
%%%
lsearch -start end {a b a} a
%%%
lsearch -integer {1 2 3} 2
%%%
lsearch -integer {1 2 x} 3
%%%
lsearch -integer -exact {1 2 3} 2
%%%
lsearch -integer -exact {1 x 3} 3
%%%
lsearch -real -exact {1.0 2.0} 2
%%%
lsearch -nocase {A B} b
%%%
lsearch -nocase -exact {A B} b
%%%
lsearch -index 1 {{a b} {c d}} d
%%%
lsearch -index 1 -inline {{a b} {c d}} d
%%%
lsearch -index 1 -subindices -all {{a b} {c d}} d
%%%
lsearch -index 5 {{a b} {c d}} d
%%%
lsearch -sorted {a b c} b
%%%
lsearch -sorted -integer {1 5 9} 5
%%%
lsearch -sorted -integer -bisect {1 5 9} 6
%%%
lsearch -sorted -decreasing -integer {9 5 1} 5
%%%
lsearch -bogus {a b} a
%%%
lsearch -i {a b} a
%%%
lsearch a
%%%
lsearch -dictionary -exact {a1 a01} a1
%%%
lsort {c a b}
%%%
lsort -decreasing {c a b}
%%%
lsort -integer {10 9 1}
%%%
lsort -integer {10 x 1}
%%%
lsort -real {1.5 1 0.5}
%%%
lsort -real {1.5 a}
%%%
lsort -dictionary {a10 a9 A1 a1 B b}
%%%
lsort -dictionary {x10 x9 x010 x1}
%%%
lsort -ascii {a10 a9 A1 a1 B b}
%%%
lsort -nocase {b A c B}
%%%
lsort -unique {a b a c b}
%%%
lsort -unique -nocase {a A b}
%%%
lsort -index 1 {{a 3} {b 1} {c 2}}
%%%
lsort -index end {{a 3} {b 1} {c 2}}
%%%
lsort -index 2 {{a 3} {b 1}}
%%%
lsort -index {1 0} {{a {3 x}} {b {1 y}}}
%%%
lsort -indices {c a b}
%%%
lsort -stride 2 {c 1 a 2 b 3}
%%%
lsort -stride 2 -index 1 -integer {c 3 a 2 b 1}
%%%
lsort -stride 2 {a b c}
%%%
lsort -stride 1 {a b c}
%%%
lsort -command {string compare} {c a b}
%%%
lsort -command nosuch {c a b}
%%%
proc cmp {a b} {error oops}; lsort -command cmp {c a b}
%%%
proc cmp {a b} {return x}; lsort -command cmp {c a b}
%%%
proc cmp {a b} {expr {$b-$a}}; lsort -command cmp {1 3 2}
%%%
lsort
%%%
lsort -foo {a}
%%%
lsort -command {a b}
%%%
lsort -index {a b}
%%%
set a {1 2 3}; lset a 1 x; set a
%%%
set a {1 2 3}; lset a 3 x; set a
%%%
set a {1 2 3}; lset a 4 x
%%%
set a {1 {2 3}}; lset a 1 0 x
%%%
set a {1 {2 3}}; lset a {1 0} x
%%%
set a {1 2 3}; lset a x
%%%
set a {1 2 3}; lset a {} x
%%%
set a 1; lset a
%%%
lset nosuch 0 1
%%%
lappend a 1 2 3; set a
%%%
set a {1 2}; lappend a {3 4}; set a
%%%
set a "x {"; lappend a b
%%%
lappend a; set a
%%%
lappend
%%%
set a(1) 1; lappend a 2
%%%
append a b c; set a
%%%
set a x; append a y z
%%%
append a
%%%
append
%%%
incr a; set a
%%%
set a 5; incr a 3
%%%
set a 5; incr a -3
%%%
set a x; incr a
%%%
set a 5; incr a x
%%%
set a 5; incr a 1.5
%%%
set a 1.5; incr a
%%%
set a(1) 3; incr a(1)
%%%
set a(1) 3; incr a
%%%
incr
%%%
incr a b c
%%%
set a 9223372036854775807; incr a
%%%
set a { 5 }; incr a
%%%
set a 0x10; incr a
%%%
unset a
%%%
unset -nocomplain a
%%%
set a 1; unset a; set a
%%%
set a(1) 1; unset a(1); array get a
%%%
set a(1) 1; unset a(2)
%%%
set a 1; unset a(2)
%%%
unset a(1)
%%%
set a 1; set b 2; unset a b; info exists a
%%%
unset -nocomplain -- a
%%%
unset
%%%
lassign {a b c} x y; list $x $y
%%%
lassign {a} x y; list $x $y
%%%
lassign {a b c d} x y
%%%
lassign
%%%
lassign {a b}

string length abc
%%%
string length aéb
%%%
string length
%%%
string
%%%
string foo a
%%%
string l a
%%%
string le abc
%%%
string to A
%%%
string bytelength é
%%%
string cat a b c
%%%
string cat
%%%
string compare a b
%%%
string compare b a
%%%
string compare a a
%%%
string compare -nocase A a
%%%
string compare -length 2 abc abd
%%%
string compare -length x abc abd
%%%
string compare -foo abc abd
%%%
string compare a
%%%
string equal a a
%%%
string equal -nocase -length 1 Ab aC
%%%
string first b abcb
%%%
string first b abcb 2
%%%
string first x abc
%%%
string first {} abc
%%%
string first b abc -5
%%%
string first c abc end
%%%
string last b abcb
%%%
string last b abcb 2
%%%
string last {} abc
%%%
string last bcb abcb
%%%
string index abc 1
%%%
string index abc end
%%%
string index abc 5
%%%
string index abc -1
%%%
string index abc end-1
%%%
string index abc x
%%%
string index abc
%%%
string range abcdef 1 3
%%%
string range abcdef 2 end
%%%
string range abcdef -1 2
%%%
string range abcdef 4 2
%%%
string range abcdef end-1 end
%%%
string range aébc 1 2
%%%
string range abc 0
%%%
string is integer 5
%%%
string is integer 5x
%%%
string is integer {}
%%%
string is integer -strict {}
%%%
string is integer -failindex i 12x; set i
%%%
string is integer 99999999999
%%%
string is integer -failindex i 99999999999; set i
%%%
string is integer 4294967295
%%%
string is wideinteger 99999999999
%%%
string is wideinteger 99999999999999999999
%%%
string is entier 99999999999999999999
%%%
string is double 1.5
%%%
string is double 1e5
%%%
string is double -failindex i 1.5x; set i
%%%
string is double x
%%%
string is double { 1.5 }
%%%
string is double inf
%%%
string is alpha abc
%%%
string is alpha -failindex i ab1; set i
%%%
string is alpha é
%%%
string is alnum ab1
%%%
string is digit 123
%%%
string is upper ABC
%%%
string is lower abc
%%%
string is space { }
%%%
string is punct !?
%%%
string is boolean yes
%%%
string is boolean 2
%%%
string is boolean 1
%%%
string is true 1
%%%
string is true yes
%%%
string is true no
%%%
string is false 0
%%%
string is list {a b}
%%%
string is list "a \{b"
%%%
string is list -failindex i "a b \{b"; set i
%%%
string is ascii é
%%%
string is control "\n"
%%%
string is graph a
%%%
string is print "a b"
%%%
string is wordchar a_1
%%%
string is xdigit 1aF
%%%
string is foo a
%%%
string is
%%%
string is digit
%%%
string is digit -foo 1
%%%
string is digit -strict
%%%
string map {a b} banana
%%%
string map {a b b c} abab
%%%
string map {abc 1 ab 2 a 3} abcababca
%%%
string map -nocase {A x} banana
%%%
string map {a} banana
%%%
string map -foo {a b} banana
%%%
string map {} abc
%%%
string map {{} x} abc
%%%
string map {a {}} banana
%%%
string match a* abc
%%%
string match ?b? abc
%%%
string match {[a-c]x} bx
%%%
string match {[c-a]x} bx
%%%
string match {a\*} a*
%%%
string match {a\*} ab
%%%
string match {[} a
%%%
string match -nocase A* abc
%%%
string match * {}
%%%
string match {*[0-9]*} ab5c
%%%
string match a
%%%
string match {*a*b*c} xxaybzzc
%%%
string repeat ab 3
%%%
string repeat ab 0
%%%
string repeat ab -1
%%%
string repeat ab x
%%%
string replace abcdef 1 2 XX
%%%
string replace abcdef 1 2
%%%
string replace abcdef 4 2 x
%%%
string replace abcdef -5 1 x
%%%
string replace abcdef 9 10 x
%%%
string replace abcdef 4 99 x
%%%
string reverse abcé
%%%
string tolower ABCÉ
%%%
string toupper abcé
%%%
string toupper abcdef 1 2
%%%
string toupper abcdef 1
%%%
string toupper abcdef end
%%%
string totitle "abc DEF"
%%%
string totitle abcDEF 1 4
%%%
string tolower
%%%
string trim "  abc  "
%%%
string trim xxabcxx x
%%%
string trim xyabcyx xy
%%%
string trimleft "  abc  "
%%%
string trimright "  abc  "
%%%
string trim
%%%
string wordend "abc def" 1
%%%
string wordend "abc def" 3
%%%
string wordstart "abc def" 5
%%%
string wordstart "abc def" 3
%%%
string wordend "abc def" end
%%%
format %d 5
%%%
format %5d| 5
%%%
format %-5d| 5
%%%
format %05d -5
%%%
format %+d 5
%%%
format "% d" 5
%%%
format %d 5.5
%%%
format %d abc
%%%
format %d 99999999999
%%%
format %ld 99999999999
%%%
format %lld 99999999999999999999
%%%
format %llu 5
%%%
format %u -5
%%%
format %lu -5
%%%
format %hd 70000
%%%
format %x 255
%%%
format %X 255
%%%
format %#x 255
%%%
format %#X 255
%%%
format %#o 8
%%%
format %#b 5
%%%
format %o 8
%%%
format %b 5
%%%
format %x -1
%%%
format %lx -1
%%%
format %llx -255
%%%
format %08x 255
%%%
format %#08x 255
%%%
format %#d 5
%%%
format %.3d 5
%%%
format %8.3d| 5
%%%
format %-8.3d| -5
%%%
format %f 3.14159
%%%
format %.2f 3.14159
%%%
format %10.2f| 3.14159
%%%
format %-10.2f| 3.14159
%%%
format %010.2f -3.14159
%%%
format %+.1f 2.25
%%%
format %e 12345.678
%%%
format %.2E 12345.678
%%%
format %g 12345.678
%%%
format %g 0.00001234
%%%
format %g 1234567890
%%%
format %G 1e-10
%%%
format %#g 1.5
%%%
format %.3g 1234.5
%%%
format %.0f 2.5
%%%
format %#.0f 2.5
%%%
format %a 1.5
%%%
format %.2a 1.999
%%%
format %f x
%%%
format %f inf
%%%
format %s abc
%%%
format %5s| abc
%%%
format %-5s| abc
%%%
format %.2s abc
%%%
format %05s abc
%%%
format %c 65
%%%
format %c 233
%%%
format %5c| 65
%%%
format %c x
%%%
format %% 
%%%
format a%%b
%%%
format %d
%%%
format %d 1 2
%%%
format %
%%%
format %z 1
%%%
format %5
%%%
format {%2$s %1$s} a b
%%%
format {%2$s %s} a b
%%%
format {%s %2$s} a b
%%%
format {%3$s} a b
%%%
format {%0$s} a b
%%%
format %*d 5 3
%%%
format %*d -5 3
%%%
format %-*d| 5 3
%%%
format %.*f 2 3.14159
%%%
format %*d x 3
%%%
format
%%%
format abc
%%%
format %s%s%s a b c
%%%
format %i 0x1f
%%%
format %d 0b11
%%%
format %d 010
%%%
format %s {a b}
%%%
format %-+5d| 3
%%%
format %lld 5
%%%
format %Ld 5
%%%
format {%1$s %1$s} a
%%%
scan 12 %d
%%%
scan "12 13" "%d %d" a b; list $a $b
%%%
scan "12 x" "%d %d" a b
%%%
scan abc %d
%%%
scan abc %d a
%%%
scan {} %d
%%%
scan {} %d a
%%%
scan "0x1f" %x
%%%
scan 1f %x
%%%
scan 017 %o
%%%
scan 017 %i
%%%
scan 0x1f %i
%%%
scan 101 %b
%%%
scan 3.5abc %f%s
%%%
scan abc %c
%%%
scan abc %2s%s
%%%
scan "abc def" %s
%%%
scan "  abc" %s
%%%
scan "abc123" {%[a-z]%d}
%%%
scan "abc123" {%[^0-9]%d}
%%%
scan "a]b" {%[]a]}
%%%
scan "a-b" {%[a-]}
%%%
scan "abc" {%[a-c}
%%%
scan "abc" %n
%%%
scan "abc" %s%n
%%%
scan "12,13" %d,%d
%%%
scan "12 13" {%2$d %1$d}
%%%
scan "12 13" {%2$d %d}
%%%
scan "12 13" {%*d %d}
%%%
scan 99999999999 %d
%%%
scan 99999999999 %ld
%%%
scan 99999999999999999999 %ld
%%%
scan 99999999999999999999 %lld
%%%
scan -5 %u
%%%
scan -5 %lu
%%%
scan 5 %llu
%%%
scan abc %z
%%%
scan abc %5c
%%%
scan "12 13" "%d %d" a
%%%
scan "12 13" "%d" a b
%%%
scan "12 13" {%1$d %1$d} a b
%%%
scan
%%%
scan a
%%%
scan 1e5x %g%s
%%%
scan "1.5e" %f%s
%%%
scan "a%b" a%%%s
%%%
regexp a abc
%%%
regexp x abc
%%%
regexp {a(b)c} xabcx m s; list $m $s
%%%
regexp -indices {a(b)c} xabcx m s; list $m $s
%%%
regexp -indices {a(x)?b} ab m s; list $m $s
%%%
regexp {a(x)?b} ab m s; list $m $s
%%%
regexp -inline {a(b)c} xabcx
%%%
regexp -inline -all {a(.)} abacad
%%%
regexp -all {a} banana
%%%
regexp -all -inline -indices a banana
%%%
regexp -inline {x} abc
%%%
regexp -inline -all {x*} abc
%%%
regexp -inline a b c
%%%
regexp -nocase A abc
%%%
regexp -start 1 a abab m
%%%
regexp -start 1 -indices a abab m; set m
%%%
regexp -start 1 {^b} abab
%%%
regexp -start 2 {^a} "b\nab"
%%%
regexp -line {^b$} "a\nb\nc"
%%%
regexp {^b$} "a\nb\nc"
%%%
regexp -lineanchor {^b$} "a\nb\nc"
%%%
regexp -linestop {a.b} "a\nb"
%%%
regexp {a.b} "a\nb"
%%%
regexp -expanded {a b # c} ab
%%%
regexp -about {a(b)} 
%%%
regexp -- -a b-a
%%%
regexp -a b
%%%
regexp -foo a b
%%%
regexp (a b
%%%
regexp {[a} b
%%%
regexp a** b
%%%
regexp {a{2,1}} b
%%%
regexp {\mab\M} "x ab y"
%%%
regexp {(a+)(b+)} aabb x y z w; list $x $y $z $w
%%%
regexp
%%%
regexp a
%%%
regexp {} abc
%%%
regexp {\d+} ab12 m; set m
%%%
regexp {(?i)ABC} abc
%%%
regexp {[[:alpha:]]+} 12ab m; set m
%%%
regexp {(a)|(b)} b m x y; list $m $x $y
%%%
regsub a banana X
%%%
regsub -all a banana X
%%%
regsub -all a banana {[&]}
%%%
regsub -all {(a)(n)} banana {\2\1}
%%%
regsub a banana {\\&}
%%%
regsub a banana {\&}
%%%
regsub a banana {\0\9x}
%%%
regsub -all {x*} abc -
%%%
regsub -all {} abc -
%%%
regsub -all {^} abc -
%%%
regsub -all {$} abc -
%%%
regsub x banana y v; set v
%%%
regsub a banana y v; set v
%%%
regsub -all a banana y v
%%%
regsub -start 2 a banana X
%%%
regsub -all -start 2 a banana X
%%%
regsub -nocase A banana X
%%%
regsub -all -line {^} "a\nb" "> "
%%%
regsub a b
%%%
regsub
%%%
regsub -foo a b c
%%%
regsub (a b c
%%%
regsub -all {\s+} "a  b   c" " "
%%%
regsub -all é aéb X

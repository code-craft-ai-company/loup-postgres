array set a {x 1 y 2}; list $a(x) $a(y)
%%%
array set a {x 1 y}
%%%
array set a {}; array exists a
%%%
set a 1; array set a {x 1}
%%%
set a 1; array set a {}
%%%
array set a {x 1 y 2}; array size a
%%%
array size a
%%%
array set a {one 1 two 2 three 3 four 4 five 5 six 6 seven 7 eight 8 nine 9 ten 10}; array names a
%%%
array set a {one 1 two 2 three 3 four 4 five 5 six 6 seven 7 eight 8 nine 9 ten 10 11 x 12 y 13 z 14 a}; array get a
%%%
array set a {one 1 two 2 three 3 four 4 five 5 six 6 seven 7}; unset a(two); set a(two) 5; array names a
%%%
array set a {one 1 two 2}; array names a t*
%%%
array set a {one 1 two 2}; array names a -exact one
%%%
array set a {one 1 two 2}; array names a -regexp ^o
%%%
array set a {one 1 two 2}; array names a -foo ^o
%%%
array set a {one 1 two 2}; array get a t*
%%%
array set a {one 1 two 2}; array unset a t*; array get a
%%%
array set a {one 1 two 2}; array unset a; array exists a
%%%
array names a
%%%
array get a
%%%
array foo a
%%%
array
%%%
array size
%%%
array exists
%%%
array names a b c d e
%%%
array set a {one 1 two 2}; array statistics a
%%%
array statistics a
%%%
array startsearch a
%%%
array set a {one 1 two 2}; set s [array startsearch a]; list $s [array nextelement a $s] [array anymore a $s] [array nextelement a $s] [array anymore a $s] [array donesearch a $s]
%%%
array set a {one 1 two 2}; array nextelement a foo
%%%
array set a {one 1}; array anymore a s-1-a
%%%
dict create a 1 b 2
%%%
dict create a 1 b
%%%
dict create a 1 a 2
%%%
dict get {a 1 b 2} a
%%%
dict get {a 1 b 2} c
%%%
dict get {a 1 b 2}
%%%
dict get {a {x 1}} a x
%%%
dict get {a {x 1}} a y
%%%
dict get {a 1 b} a
%%%
dict get "a \{" a
%%%
dict exists {a 1} a
%%%
dict exists {a 1} b
%%%
dict exists {a {x 1}} a x
%%%
dict exists {a 1} a b
%%%
dict exists {a} a
%%%
dict size {a 1 b 2}
%%%
dict keys {a 1 b 2}
%%%
dict keys {a 1 b 2} a*
%%%
dict values {a 1 b 2}
%%%
dict values {a 1 b 2} 2
%%%
dict merge {a 1 b 2} {b 3 c 4}
%%%
dict merge
%%%
dict replace {a 1 b 2} b 3 c 4
%%%
dict replace {a 1 b 2} b
%%%
dict remove {a 1 b 2} a
%%%
dict remove {a 1 b 2} z
%%%
dict set d a 1; set d
%%%
dict set d a b 1; set d
%%%
set d {a 1}; dict set d a b 1
%%%
set d {a 1}; dict set d b 2
%%%
dict set d a
%%%
set d {a 1 b 2}; dict unset d a; set d
%%%
set d {a {x 1 y 2}}; dict unset d a x
%%%
set d {a 1}; dict unset d z
%%%
set d {a 1}; dict unset d z y
%%%
dict append d a x y; set d
%%%
set d {a 1}; dict append d a 2
%%%
dict lappend d a 1 2; set d
%%%
set d {a {1 2}}; dict lappend d a 3
%%%
dict incr d a; set d
%%%
set d {a 1}; dict incr d a 5
%%%
set d {a x}; dict incr d a
%%%
set d {a 1}; dict incr d a x
%%%
set r {}; dict for {k v} {a 1 b 2} {lappend r $k=$v}; set r
%%%
dict for {k v} {a 1 b 2} {nosuch}
%%%
dict for {k} {a 1 b 2} {}
%%%
dict for {k v} {a 1 b} {}
%%%
dict map {k v} {a 1 b 2} {expr {$v*2}}
%%%
dict map {k v} {a 1 b 2} {if {$k eq "a"} continue; set v}
%%%
dict filter {a 1 b 2} key a
%%%
dict filter {a 1 b 2} value 2
%%%
dict filter {a 1 b 2} script {k v} {expr {$v>1}}
%%%
dict filter {a 1 b 2} script {k v} {nosuch}
%%%
dict filter {a 1 b 2} foo
%%%
set d {a 1 b 2}; dict update d a x b y {incr x; unset y}; set d
%%%
set d {a 1 b 2}; dict update d a x {nosuch}
%%%
set d {a 1 b 2}; dict with d {incr a}; set d
%%%
set d {a {x 1 y 2}}; dict with d a {incr x}; set d
%%%
set d {a 1 b 2}; dict with d {nosuch}
%%%
dict with nosuch {}
%%%
dict foo
%%%
dict
%%%
dict info {a 1}
%%%
namespace current
%%%
namespace eval foo {namespace current}
%%%
namespace eval foo {variable x 5}; set foo::x
%%%
namespace eval foo {set x 5}; set ::foo::x
%%%
namespace eval foo {proc f {} {variable x; set x 7}}; foo::f; set foo::x
%%%
namespace eval foo {proc f {} {return [namespace current]}}; foo::f
%%%
namespace eval foo::bar {namespace current}
%%%
namespace eval foo {nosuch}
%%%
namespace eval foo {

nosuch}
%%%
namespace eval foo {error abc}
%%%
namespace eval
%%%
namespace eval foo {}; namespace exists foo
%%%
namespace exists nosuch
%%%
namespace eval foo {}; namespace delete foo; namespace exists foo
%%%
namespace delete nosuch
%%%
namespace children nosuch
%%%
namespace eval foo {namespace eval bar {}; namespace eval baz {}}; lsort [namespace children foo]
%%%
namespace eval foo::bar {namespace parent}
%%%
namespace parent
%%%
namespace parent foo
%%%
namespace qualifiers a::b::c
%%%
namespace qualifiers ::a
%%%
namespace qualifiers a
%%%
namespace tail a::b::c
%%%
namespace tail a
%%%
namespace tail ::a::
%%%
namespace which set
%%%
namespace which nosuch
%%%
namespace which -variable tcl_version
%%%
namespace which -foo x
%%%
namespace eval foo {proc f {} {return 5}; namespace export f}; namespace import foo::f; f
%%%
namespace eval foo {proc f {} {return 5}}; namespace import foo::f; f
%%%
namespace import nosuch::f
%%%
namespace eval foo {proc f {} {return 5}; namespace export f}; namespace import foo::*; namespace origin f
%%%
namespace origin nosuch
%%%
namespace eval foo {namespace export a b; namespace export}
%%%
namespace export a::b
%%%
namespace code {a b}
%%%
namespace eval foo {namespace code {a b}}
%%%
namespace inscope :: {set a} 5
%%%
namespace eval foo {set tcl_version}
%%%
namespace eval foo {proc set args {return mine}; set a 5}
%%%
namespace eval foo {proc f {} {return 1}; proc g {} {f}}; foo::g
%%%
namespace foo
%%%
namespace
%%%
namespace eval foo {proc a {} {return A}; proc b x {return B$x}; namespace export *; namespace ensemble create}; list [foo a] [foo b 1]
%%%
namespace eval foo {proc a {} {return A}; proc b x {return B$x}; namespace export *; namespace ensemble create}; foo c
%%%
namespace eval foo {proc a {} {return A}; proc b x {return B$x}; namespace export *; namespace ensemble create}; foo
%%%
namespace ensemble create -command zz -map {a {string length}}; zz a abc
%%%
namespace eval foo {variable a 1; variable b 2}; lsort [info vars foo::*]
%%%
namespace eval foo {variable a 1}; proc f {} {variable foo::a; set a}; f
%%%
variable a 5; set a
%%%
variable a(1) 5
%%%
variable nosuch::a 5
%%%
namespace eval foo {namespace path ::tcl::mathop; + 1 2}
%%%
namespace eval foo {namespace path nosuch}
%%%
namespace eval foo {variable v 3}; namespace upvar foo v w; set w
%%%
::tcl::mathop::+ 1 2 3
%%%
::tcl::mathop::+
%%%
::tcl::mathop::- 5
%%%
::tcl::mathop::-
%%%
::tcl::mathop::/ 2
%%%
::tcl::mathop::* 2 3 4
%%%
::tcl::mathop::< 1 2 3
%%%
::tcl::mathop::< 1 3 2
%%%
::tcl::mathop::== 1 1 1
%%%
::tcl::mathop::!= 1 2
%%%
::tcl::mathop::!= 1 2 3
%%%
::tcl::mathop::** 2 3 2
%%%
::tcl::mathop::% 7 3
%%%
::tcl::mathop::% 7
%%%
::tcl::mathop::in a {a b}
%%%
::tcl::mathop::! 1
%%%
::tcl::mathop::~ 1 2
%%%
::tcl::mathop::eq a a
%%%
proc ::tcl::mathfunc::dbl x {expr {$x*2}}; expr {dbl(5)}
%%%
proc ::tcl::mathfunc::bad x {nosuch}; expr {bad(5)}
%%%
trace add variable a write {lappend log}; set a 5; set a 6; set log
%%%
trace add variable a read {lappend log}; set a 5; set a; set log
%%%
trace add variable a unset {lappend log}; set a 5; unset a; set log
%%%
proc t args {error no}; trace add variable a write t; set a 5
%%%
trace add variable a write foo; trace info variable a
%%%
trace add variable a write foo; trace remove variable a write foo; trace info variable a
%%%
trace add variable a foo bar
%%%
trace foo
%%%
trace
%%%
trace add variable a {} bar
%%%
trace variable a w foo; trace vinfo a
%%%
package require Tcl
%%%
package require nosuch
%%%
set tcl_platform(byteOrder)
%%%
info globals tcl_*
%%%
string length [info commands]
%%%
proc f {} {return [list 1 2]}; lindex [f] 1
%%%
set a [list 1 2]; set b $a; lappend a 3; list $a $b
%%%
set a [list 1 2]; set b [lappend a 3]; lappend a 4; list $a $b
%%%
set a {}; for {set i 0} {$i<5} {incr i} {lappend a $i; set b $a}; list $a $b
%%%
set a x; set b $a; append a y; list $a $b
%%%
set l [list a b]; foreach x $l {lappend l $x}; set l
%%%
set a 5; set b "$a"; incr a; list $a $b
%%%
set a [expr {1+1}]; set b $a; incr a; list $a $b
%%%
set a 010; list [expr {$a+0}] $a
%%%
set a 1.0; list [expr {$a+1}] $a
%%%
set a 1e2; expr {$a}
%%%
set a 1e2; expr {$a+0}
%%%
set a 0x10; expr {$a}
%%%
set a 0x10; expr {$a+0}
%%%
list [expr 0x10] [expr {0x10}] [expr 1e2] [expr {" 5 "}]
%%%
set x {a b}; set y [list $x c]; lindex $y 0
%%%
set x "a\x00b"; string length $x

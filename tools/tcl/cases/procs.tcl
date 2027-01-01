proc f {} {set a}; f
%%%
proc f {} {set a(1)}; f
%%%
proc f {} {expr {$a+1}}; f
%%%
proc f {} {incr a x}; f
%%%
proc f {} {unset a}; f
%%%
proc f {} {foreach x {1 2} {
 nosuch}}; f
%%%
proc f {} {lmap x {1 2} {
 nosuch}}; f
%%%
proc f {} {foreach x {1 2} "nosuch"}; f
%%%
proc f {} {
 switch a a {
nosuch}}; f
%%%
proc f {} {
 switch -- a a {
nosuch}}; f
%%%
proc f {} {
 switch -- a {a {
nosuch}}}; f
%%%
proc f {} {
 switch a {
 a {
 b}
}}; f
%%%
proc f {} {
 switch $a {
 a {
 b}
}}; f
%%%
proc f {} {
 try {
 nosuch}}; f
%%%
proc f {} {
 try {
 nosuch} finally {set a 1}}; f
%%%
proc f {} {
 try {
 nosuch} on error {m} {
error x$m}}; f
%%%
proc f {} {
 try {
 nosuch} on error {} {
error x}}; f
%%%
proc f {} {
 try {
 nosuch} trap {A} {} {
error x}}; f
%%%
proc f {} {
 try {
 nosuch} finally {
 nosuch2}}; f
%%%
proc f {} {
 dict for {k v} {a 1} {
 nosuch}}; f
%%%
proc f {} {
 set d {a 1}; dict update d a x {
 nosuch}}; f
%%%
proc f {} {
 set d {a 1}; dict with d {
 nosuch}}; f
%%%
proc f {} {
 catch {
 nosuch} r o; set o}; f
%%%
proc f {} {
 set x [list a \
 [nosuch]]}; f
%%%
proc f {} {
 if {[nosuch]} {}}; f
%%%
proc f {} {
 if {
 [nosuch]} {}}; f
%%%
proc f {} {
 while {
 [nosuch]} {}}; f
%%%
proc f {} {
 expr {1 +
 [nosuch]}}; f
%%%
proc f {} {
 expr {1 +
}}; f
%%%
proc f {} {
 expr {1 +
 $x}}; f
%%%
proc f {} {
 if {1 +
 } {}}; f
%%%
proc f {} {
 if {"a"} {}}; f
%%%
proc f {} {
 while {"a"} {}}; f
%%%
proc f {} {
 set a b c d}; f
%%%
proc f {} {
 set a {b}c}; f
%%%
proc f {} {
 set a "b}; f
%%%
proc f {} {
 set a [b}; f
%%%
proc f {} {
 if 1 {
 set a [b}}; f
%%%
proc f {} {
 if 1 {
 set a 1; set b "c"d}}; f
%%%
proc f {} {
 eval "

nosuch"}; f
%%%
proc f {} {
 eval nosuch x}; f
%%%
proc f {} {
 uplevel {
 nosuch}}; f
%%%
proc f {} {
 namespace eval foo {
 nosuch}}; f
%%%
proc f {} {
 namespace eval foo {proc g {} {

 nosuch}; g}}; f
%%%
proc f {} {
 subst {a
 [nosuch]}}; f
%%%
proc f {} {
 subst "a
 \[nosuch]"}; f
%%%
proc f {} {
 string foo}; f
%%%
proc f {} {
 string length}; f
%%%
proc f {} {
 lindex}; f
%%%
proc f {} {
 lindex {a b} x}; f
%%%
proc f {} {
 set l {a b}; lindex $l x}; f
%%%
proc f {} {
 return [expr {1/0}]}; f
%%%
proc f {x} {
 return [expr {1/$x}]}; f 0
%%%
proc f {x} {
 if {$x} {return [g $x]} else {return 1}}; proc g x {error "bad $x"}; f 5
%%%
proc f {x} {error "a
b"}; f 1
%%%
proc f {} {error a b}; proc g {} {f}; g
%%%
proc f {} {error a {}}; proc g {} {f}; g
%%%
proc f {} {catch {error a} m; error $m $::errorInfo}; proc g {} {f}; g
%%%
proc f {} {catch {error a} m; error $m $::errorInfo $::errorCode}; proc g {} {f}; g
%%%
proc f {} {catch {nosuch} m o; return -options $o $m}; proc g {} {f}; g
%%%
proc f {} {return -code error -errorinfo "x
y" z}; proc g {} {f}; g
%%%
proc long_name_for_a_procedure_that_goes_on_and_on_and_on_for_more_than_sixty_bytes {} {nosuch}; long_name_for_a_procedure_that_goes_on_and_on_and_on_for_more_than_sixty_bytes
%%%
proc f {} {nosuch aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa}; f
%%%
proc f {} {set x [nosuch aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]}; f
%%%
set s nosuch; $s a
%%%
set s set; $s a 5
%%%
set s if; $s 1 {nosuch}
%%%
set s foreach; $s x {1 2} {nosuch}
%%%
set s expr; $s {1/0}
%%%
set s expr; $s {1+}
%%%
set s expr; $s {[nosuch]}
%%%
set s format; $s %z 1
%%%
set s format; $s %d x
%%%
set f %z; format $f 1
%%%
set f %d; format $f x
%%%
set s lindex; $s a x
%%%
set s set; $s nosuch
%%%
set s set; $s nosuch(1)
%%%
set s incr; $s a x
%%%
set s incr; set a x; $s a
%%%
set s return; $s 5
%%%
set s catch; $s {nosuch} r; set r
%%%
set s uplevel; $s nosuch
%%%
set s string; $s is foo x
%%%
set s string; $s foo
%%%
eval "set a \{"
%%%
eval "set a \["
%%%
eval "set a \"x"
%%%
eval "set a \{b\}c"
%%%
eval "set x 5; set a \{"; set x
%%%
catch {eval "set x 5; set a \{"}; set x
%%%
expr "1 + \{"
%%%
if "\{" {}
%%%
if {1 +} {}
%%%
while {1 +} {}
%%%
for {} {1 +} {} {}
%%%
if 1 "set a \{"
%%%
set x 1; if $x {nosuch}
%%%
set x 0; if {$x} {} elseif {$y} {}
%%%
set x {nosuch y}; if 1 $x
%%%
set x {nosuch y}; while 1 $x
%%%
set x {nosuch y}; catch $x r; set ::errorInfo
%%%
set x {nosuch y}; eval $x
%%%
set x {nosuch y}; expr {[eval $x]}
%%%
after 0 {nosuch}; update
%%%
proc f args {upvar 1 [lindex $args 0] v; return $v}; set q 5; f q
%%%
proc f args {upvar 1 [lindex $args 0] v; return $v}; f q
%%%
proc f {} {global a b; set a 1; set b 2; list [info locals] [info globals a]}; f
%%%
proc f {} {array set x {a 1}; return $x(b)}; f
%%%
proc f {} {array set x {a 1}; return $x}; f
%%%
proc f {} {set x 1; return $x(b)}; f
%%%
proc f {} {set x(a) 1; unset x(a); return $x(a)}; f
%%%
proc f {} {set x 1; unset x; return $x}; f
%%%
proc f {} {set x 1; unset x; info exists x}; f
%%%
proc f {} {variable zz; set zz}; f
%%%
proc f {} {variable zz; set zz 5}; f; set zz
%%%
proc f {{x 5}} {incr x}; list [f] [f] [f 1]
%%%
proc f {} {return -code ok 5}; f
%%%
proc f {} {return -code continue}; set r {}; foreach x {1 2} {lappend r a; f; lappend r b}; set r
%%%
proc f x {if {$x > 5} {return done}; f [expr {$x+1}]}; f 0
%%%
proc f {} {lappend ::log a; return}; f; f; set log

if 1 {set a 5}
%%%
if 0 {set a 5}
%%%
if 0 {set a 5} else {set a 6}
%%%
if 0 then {set a 5} elseif 1 then {set a 7} else {set a 6}
%%%
if 1
%%%
if
%%%
if 0 a else
%%%
if 0 a elseif
%%%
if 0 a b c
%%%
if x {set a 5}
%%%
if {$nosuch} {set a 5}
%%%
if {[nosuch]} {set a 5}
%%%
if 1 {nosuch}
%%%
if 1 {
  nosuch}
%%%
if 1 "nosuch"
%%%
set i 0; while {$i<3} {incr i}; set i
%%%
set i 0; while {$i<3} {incr i; if {$i==2} break}; set i
%%%
set i 0; set r {}; while {$i<5} {incr i; if {$i==2} continue; lappend r $i}; set r
%%%
while 1 {nosuch}
%%%
while 1 "nosuch"
%%%
while 1 {error abc}
%%%
while x {}
%%%
while 1
%%%
while {1} {break}
%%%
set r {}; for {set i 0} {$i<3} {incr i} {lappend r $i}; set r
%%%
for {set i 0} {$i<3} {nosuch} {}
%%%
for {nosuch} {$i<3} {} {}
%%%
for {set i 0} {$i<3} {incr i} {nosuch}
%%%
for {set i 0} {$i<3} {incr i} "nosuch"
%%%
for {set i 0} {$i<3} {incr i} {if {$i==1} break}; set i
%%%
for a b c
%%%
set r {}; foreach x {a b c} {lappend r $x$x}; set r
%%%
set r {}; foreach {x y} {a b c} {lappend r $x-$y}; set r
%%%
set r {}; foreach x {a b} y {1 2 3} {lappend r $x-$y}; set r
%%%
foreach x {a b} {nosuch $x}
%%%
foreach x {a b} "nosuch"
%%%
foreach x {a b}
%%%
foreach {} {a b} {}
%%%
foreach x "a \{" {}
%%%
foreach x {a b c} {break}; set x
%%%
set a(1) 1; foreach a {x y} {}
%%%
lmap x {a b c} {string toupper $x}
%%%
lmap {x y} {a b c d} {list $y $x}
%%%
lmap x {1 2 3 4} {if {$x%2} continue; set x}
%%%
lmap x {1 2 3 4} {if {$x==3} break; set x}
%%%
lmap x {1 2} {nosuch}
%%%
switch a {a {set r 1} b {set r 2}}
%%%
switch b a {set r 1} b {set r 2}
%%%
switch c {a {set r 1} default {set r 3}}
%%%
switch c {a {set r 1}}
%%%
switch a {a - b {set r 2}}
%%%
switch a {a -}
%%%
switch a {a {set r 1} b}
%%%
switch -glob abc {a* {set r 1} default {set r 2}}
%%%
switch -regexp abc {^b {set r 1} ^a {set r 2}}
%%%
switch -regexp -matchvar m abc {(b)(c) {set m}}
%%%
switch -regexp -indexvar m abc {(b)(c) {set m}}
%%%
switch -exact -- -a {-a {set r 1}}
%%%
switch -nocase A {a {set r 1}}
%%%
switch -foo a {a b}
%%%
switch a {a {nosuch}}
%%%
switch a a {nosuch}
%%%
switch a {a "nosuch"}
%%%
switch a
%%%
switch a {}
%%%
switch
%%%
switch -glob -exact a {a b}
%%%
switch -matchvar x a {a b}
%%%
switch a {# comment {x y} a {set r 1}}
%%%
switch a {
a {
nosuch
}
}
%%%
catch {error abc} r; set r
%%%
catch {error abc}
%%%
catch {set a 5} r; set r
%%%
catch {return 5} r
%%%
catch {return 5} r o; set o
%%%
catch {break}
%%%
catch {continue}
%%%
catch {error abc info code} r o; set o
%%%
catch {return -code 5 abc} r o; list $r $o
%%%
catch {return -level 0 -code 5 abc} r o; list $r $o
%%%
catch {return -level 0 -code error abc} r o; list $r [dict get $o -code]
%%%
catch
%%%
catch a b c d
%%%
catch {nosuch} r o; dict get $o -errorinfo
%%%
catch {nosuch} r o; dict get $o -errorline
%%%
catch {

nosuch} r o; dict get $o -errorline
%%%
error
%%%
error a
%%%
error a b
%%%
error a b c
%%%
error a b c d
%%%
error {a b} {} {C D}
%%%
throw {A B} msg
%%%
throw {} msg
%%%
throw a
%%%
try {set a 5}
%%%
try {error abc} on error {m o} {set m}
%%%
try {error abc} on error {m o} {dict get $o -errorcode}
%%%
try {throw {A B} msg} trap {A} {m} {set m}
%%%
try {throw {A B} msg} trap {B} {m} {set m}
%%%
try {throw {A B} msg} trap {A C} {} {set r 1} trap {A B} {} {set r 2}
%%%
try {set a 1} finally {set b 2}; list $a $b
%%%
try {error abc} finally {set b 2}
%%%
try {error abc} finally {error def}
%%%
try {error abc} on error {} {error def}
%%%
try {error abc} on error {} {error def} finally {set b 2}
%%%
try {set a 1} on ok {r} {set r x}
%%%
try {return 5} on return {r} {set r x}
%%%
try {break} on break {} {set r brk}
%%%
try {error a} on error - on ok {} {set r 1}
%%%
try {error a} on error {} -
%%%
try
%%%
try {} foo
%%%
try {} on
%%%
try {} on foo {} {}
%%%
try {} on error {a b c} {}
%%%
try {} finally
%%%
try {} finally a b
%%%
try {nosuch} on error {m o} {dict get $o -errorinfo}
%%%
return 5
%%%
return
%%%
return -code error abc
%%%
return -code error -errorinfo II -errorcode EE abc
%%%
return -code foo abc
%%%
return -level x abc
%%%
return -level -1 abc
%%%
return -foo bar abc
%%%
return -options {-code 1} abc
%%%
return -options a abc
%%%
return -errorcode "a \{" abc
%%%
break
%%%
break a
%%%
continue
%%%
continue a
%%%
eval {set a 5}
%%%
eval set a 5
%%%
eval {nosuch}
%%%
eval {
nosuch}
%%%
eval
%%%
eval {error abc}
%%%
eval nosuch a b
%%%
eval {break}
%%%
proc f {} {return 5}; f
%%%
proc f {} {nosuch}; f
%%%
proc f {} {

 nosuch}; f
%%%
proc f {} {error abc}; f
%%%
proc f {} {error abc x y}; f
%%%
proc f {a} {}; f
%%%
proc f {a b} {}; f 1
%%%
proc f {a {b 2} args} {list $a $b $args}; f 1
%%%
proc f {a {b 2} args} {list $a $b $args}; f 1 3 4 5
%%%
proc f {a {b 2} args} {list $a $b $args}; f
%%%
proc f {{a 1} b} {list $a $b}; f 5
%%%
proc f {args} {set args}; f a b
%%%
proc f {args a} {list $args $a}; f a b
%%%
proc f {args a} {list $args $a}; f a
%%%
proc f {} {}; f x
%%%
proc f {{a b c}} {}
%%%
proc f {{}} {}
%%%
proc f {a(1)} {}
%%%
proc f {a::b} {}
%%%
proc f {"a \{"} {}
%%%
proc f
%%%
proc a::b {} {}
%%%
proc f {} {break}; f
%%%
proc f {} {continue}; f
%%%
proc f {} {return -code break}; while 1 {f}
%%%
proc f {} {return -code break}; f
%%%
proc f {} {return -code error abc}; f
%%%
proc f {} {return -code error -errorinfo X abc}; f
%%%
proc f {} {return -code error -errorcode X abc}; f
%%%
proc f {} {return -code return abc}; proc g {} {f; return def}; g
%%%
proc f {} {return -level 2 abc}; proc g {} {f; return def}; g
%%%
proc f {} {return -level 2 -code error abc}; proc g {} {f; return def}; g
%%%
proc f {} {return -code 7 abc}; f
%%%
proc f {} {g}; proc g {} {nosuch x}; f
%%%
proc f {} {if 1 {nosuch}}; f
%%%
proc f {} {if 1 {
 nosuch}}; f
%%%
proc f {} {if 1 {
 while 1 {

 nosuch}}}; f
%%%
proc f {} {foreach x {1 2} {
 nosuch}}; f
%%%
proc f {} {
 catch {nosuch}
 nosuch2}; f
%%%
proc f {} {eval {
 nosuch}}; f
%%%
proc f {} {expr {1+[nosuch]}}; f
%%%
proc f {} {set a [nosuch]}; f
%%%
proc f {} {return [nosuch]}; f
%%%
proc f {} {set a "x[nosuch]y"}; f
%%%
proc f {} {uplevel {nosuch}}; f
%%%
proc f {} {uplevel 1 {set a 5}}; f; set a
%%%
proc f {} {uplevel #0 set a 5}; f; set a
%%%
proc f {} {uplevel 5 set a 5}; f
%%%
proc f {} {uplevel x set a 5}; f
%%%
proc f {} {uplevel}; f
%%%
proc f {} {uplevel 1}; f
%%%
proc f {} {uplevel #0}; f
%%%
proc f {} {upvar 1 a b; set b 5}; f; set a
%%%
proc f {} {upvar a b; set b 5}; f; set a
%%%
proc f {} {upvar #0 a b; set b 5}; f; set a
%%%
proc f {} {upvar 9 a b}; f
%%%
proc f {} {upvar a}; f
%%%
proc f {} {set b 1; upvar a b}; f
%%%
proc f {} {upvar 0 b b}; f
%%%
proc f {} {upvar a b(1)}; f
%%%
proc f {} {upvar a(1) b; set b 5}; f; array get a
%%%
set a 1; proc f {} {global a; incr a}; f
%%%
proc f {} {global a; set a}; f
%%%
proc f {} {global a; set a 5}; f; set a
%%%
proc f {} {set a 1; global a}; f
%%%
set a 1; proc f {} {set a}; f
%%%
set a 1; proc f {} {set ::a}; f
%%%
proc f {n} {if {$n==0} {return 1}; expr {$n*[f [expr {$n-1}]]}}; f 20
%%%
proc f {n} {if {$n==0} {return 1}; expr {$n*[f [expr {$n-1}]]}}; f 30
%%%
proc f {} {info level 0}; f
%%%
proc f {args} {info level 0}; f a b
%%%
proc f {args} {info level}; f a b
%%%
proc f {} {info level 1}; f
%%%
proc f {} {info level 5}; f
%%%
proc f {} {info level -5}; f
%%%
info level 1
%%%
proc f {a {b 1}} {body}; list [info args f] [info body f]
%%%
info args nosuch
%%%
info body nosuch
%%%
proc f {a {b 1}} {body}; list [info default f b x] $x
%%%
proc f {a {b 1}} {body}; list [info default f a x] $x
%%%
proc f {a {b 1}} {body}; info default f c x
%%%
proc f {} {set a 1; set b 2; info locals}; f
%%%
proc f {x} {set a 1; global g; info locals}; f 1
%%%
proc f {x} {set a 1; global g; set g 1; info vars}; f 1
%%%
proc f {x} {info vars x*}; f 1
%%%
info exists a
%%%
set a 1; info exists a
%%%
set a(1) 1; list [info exists a] [info exists a(1)] [info exists a(2)]
%%%
info tclversion
%%%
info patchlevel
%%%
info complete "a \{"
%%%
info complete "a b"
%%%
info complete {a "b}
%%%
info complete {a [b}
%%%
info foo
%%%
info
%%%
info commands nosuch
%%%
info commands lse*
%%%
proc ff1 {} {}; info procs ff*
%%%
proc ff1 {} {}; info commands ::ff*
%%%
info functions sin*
%%%
info cmdcount x
%%%
rename nosuch x
%%%
proc f {} {return 1}; rename f g; g
%%%
proc f {} {return 1}; rename f {}; f
%%%
proc f {} {return 1}; rename f set
%%%
rename nosuch {}
%%%
rename a
%%%
apply {{x} {expr {$x*2}}} 5
%%%
apply {{x} {expr {$x*2}}}
%%%
apply {{x} {nosuch}} 5
%%%
apply {{x} {

nosuch}} 5
%%%
apply {x}
%%%
apply {{x} {return $x} ::nosuch} 1
%%%
apply {{x y} {return $x}} 1
%%%
apply
%%%
subst {a $tcl_version [string length abc] \x41}
%%%
subst -nocommands {a $tcl_version [string length abc] \x41}
%%%
subst -novariables {a $tcl_version [string length abc] \x41}
%%%
subst -nobackslashes {a $tcl_version [string length abc] \x41}
%%%
subst {a $nosuch}
%%%
subst {a [nosuch]}
%%%
subst {a [break] b}
%%%
subst {a [continue] b}
%%%
subst {a [return x] b}
%%%
subst {a [b}
%%%
subst {a $x(b}
%%%
subst
%%%
subst -foo a
%%%
time {set a 1} 0
%%%
time
%%%
time {nosuch}
%%%
time a b
%%%
proc f {} {tailcall g 1}; proc g x {return $x$x}; f
%%%
proc f {} {tailcall nosuch 1}; f
%%%
tailcall a
%%%
uplevel #0 {set a 5}
%%%
uplevel 1 {set a 5}
%%%
set a 5; set b [set a][set a]; puts $b
%%%
puts a b c d
%%%
puts nosuch x
%%%
puts -nonewline abc
%%%
puts
%%%
proc f {} {f}; f
%%%
after 1 {set x 5}; vwait x; set x
%%%
after foo
%%%
after
%%%
set id [after 1000 {set x 5}]; after info $id
%%%
set id [after 1000 {set x 5}]; after cancel $id; after info $id
%%%
update

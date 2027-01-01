set l {}
lappend l [catch {interp create} r] $r
lappend l [catch {interp create -safe s1} r] $r
lappend l [catch {interp create s1} r] $r
lappend l [catch {interp create -foo x} r] $r
lappend l [catch {interp create -- -foo} r] $r
lappend l [catch {interp create {s1 t}} r] $r
lappend l [catch {interp eval s1 {set x 5}} r] $r
lappend l [catch {interp eval s1 set y 6} r] $r
lappend l [catch {s1 eval {expr {$x+$y}}} r] $r
lappend l [catch {s1 eval {error boo}} r] $r
lappend l [catch {set ::errorInfo} r] $r
lappend l [catch {interp eval s1 {puts hi}} r] $r
lappend l [catch {interp eval s1 {file exists x}} r] $r
lappend l [catch {interp eval nope {set x}} r] $r
lappend l [catch {interp eval} r] $r
lappend l [catch {interp eval s1} r] $r
lappend l [catch {s1} r] $r
lappend l [catch {s1 foo} r] $r
lappend l [catch {s1 eval} r] $r
lappend l [catch {interp issafe s1} r] $r
lappend l [catch {s1 issafe} r] $r
lappend l [catch {interp issafe {s1 t}} r] $r
lappend l [catch {s1 alias foo list A} r] $r
lappend l [catch {s1 eval {foo 1 2}} r] $r
lappend l [catch {s1 eval {foo}} r] $r
lappend l [catch {interp alias s1 bar {} string length} r] $r
lappend l [catch {s1 eval {bar abc}} r] $r
lappend l [catch {s1 alias foo} r] $r
lappend l [catch {interp alias s1 bar} r] $r
lappend l [catch {s1 alias foo {}} r] $r
lappend l [catch {s1 eval {foo 1}} r] $r
lappend l [catch {interp alias {} up {} expr 1 +} r] $r
lappend l [catch {up 2} r] $r
lappend l [catch {up x} r] $r
lappend l [catch {set ::errorInfo} r] $r
lappend l [catch {interp alias {}} r] $r
lappend l [catch {interp alias} r] $r
lappend l [catch {interp alias {} a {} } r] $r
lappend l [catch {interp delete s1} r] $r
lappend l [catch {interp delete s1} r] $r
lappend l [catch {interp exists s1} r] $r
lappend l [catch {s1 eval {set x}} r] $r
lappend l [catch {interp delete nope} r] $r
lappend l [catch {interp delete} r] $r
lappend l [catch {interp alias {} gone {} nocmd x} r] $r
lappend l [catch {gone 1} r] $r
lappend l [catch {interp recursionlimit {} 50} r] $r
lappend l [catch {interp recursionlimit {} x} r] $r
lappend l [catch {interp recursionlimit {} 1000} r] $r
lappend l [catch {interp create s2} r] $r
lappend l [catch {s2 eval {proc f {} {return -code break 1}; f}} r] $r
lappend l [catch {s2 eval {return 7}} r] $r
lappend l [catch {s2 eval {break}} r] $r
lappend l [catch {s2 recursionlimit} r] $r
lappend l [catch {s2 hide puts} r] $r
lappend l [catch {s2 eval {puts x}} r] $r
lappend l [catch {s2 hidden} r] $r
lappend l [catch {s2 invokehidden puts -nonewline {}} r] $r
lappend l [catch {s2 expose puts} r] $r
lappend l [catch {s2 eval {puts -nonewline {}}} r] $r
lappend l [catch {rename s2 s3} r] $r
lappend l [catch {interp eval s2 {set x 1}} r] $r
lappend l [catch {rename s3 {}} r] $r
set l
%%%
interp create
%%%
interp create -safe s1
%%%
interp create s1
%%%
s1 eval {expr {$x+$y}}
%%%
s1 eval {error boo}
%%%
set ::errorInfo
%%%
interp eval s1 {puts hi}
%%%
interp eval s1 {file exists x}
%%%
interp eval nope {set x}
%%%
interp eval
%%%
interp eval s1
%%%
s1
%%%
s1 foo
%%%
s1 eval
%%%
interp issafe s1
%%%
s1 issafe
%%%
interp issafe {s1 t}
%%%
set l {}
foreach s {{interp create -safe s1} {s1 eval {error boo}} {set ::errorInfo} {interp eval s1 {puts hi}} {s1 alias a b} {up} {interp create s2} {s2 eval {break}} {s2 hide puts} {s2 eval {puts x}} {s2 hidden} {s2 invokehidden puts -nonewline {}} {s2 expose puts} {rename s2 s3} {interp eval s2 {set x 1}} {rename s3 {}} {interp alias {} up {} expr 1 +} {up x} {set ::errorInfo} {interp alias {} gone {} nocmd x} {gone 1} {set ::errorInfo} {interp recursionlimit {} x} {interp children} {interp delete} {interp eval s1}} {append out "$s => [catch $s r] <$r>\n"}
set out

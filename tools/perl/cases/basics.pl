my ($a, $b, @c) = (1, 2, 3, 4); print "$a $b @c $#c ", scalar(@c), "\n";
%%%
my @a = (1 .. 5); print "@a[1,2] @a[-2,-1] $a[-1] $a[$#a]\n"; my @b = @a; push @b, 6, 7; unshift @b, 0; print "@b|", pop @b, shift @b, "|@b\n";
%%%
my %h = (one => 1, two => 2, three => 3); print join(",", map { "$_=$h{$_}" } sort keys %h), "\n"; delete $h{two}; print exists $h{two} ? "y" : "n", exists $h{one} ? "y" : "n", scalar(keys %h), "\n";
%%%
my $r = { a => [1, 2, { b => 'x' }], c => \"s" }; print $r->{a}[2]{b}, ${$r->{c}}, $$r{a}->[0], "@{$r->{a}}[0,1]", "\n"; print scalar @{$r->{a}}, " $#{$r->{a}}\n";
%%%
my @x; $x[3] = 1; print defined $x[0] ? 1 : 0, scalar(@x), "\n"; $#x = 1; print scalar(@x), "\n"; my %d; $d{a}{b}{c} = 1; print join ",", keys %{$d{a}}; print "\n";
%%%
print 10 / 3, " ", 10 % 3, " ", -10 % 3, " ", 10 % -3, " ", 2 ** 10, " ", 7 / 2, " ", int(7 / 2), " ", int(-3.7), "\n";
%%%
print 1e3, " ", 1.0, " ", 1.50, " ", 0x1f, " ", 0b101, " ", 017, " ", 1_000_000, " ", 1e15, " ", 1e16, " ", 1.23e-5, " ", .5, "\n";
%%%
print 9223372036854775807 + 1, " ", 18446744073709551615, " ", 18446744073709551616, " ", -9223372036854775808, " ", 9223372036854775807 * 2, "\n";
%%%
print 0.1 + 0.2, " ", 1 / 3, " ", 1e100, " ", 1 / 7, " ", 1000000 * 1000000, " ", 3.0 * 2, " ", 1e21, " ", 123456789012345678, "\n";
%%%
print "abc" x 3, "-" x 0, "|", join(",", (1, 2) x 2), "\n"; my @l = (0) x 5; print "@l\n";
%%%
print "a" . 1 + 2, "\n"; print "3 apples" * 2, "\n"; print "0x10" + 0, " ", "1e2" + 0, " ", " 12 " + 0, " ", ".5" + 0, "\n";
%%%
print 1 <=> 2, " ", "a" cmp "b", " ", 2 <=> 1, " ", 1 == 1.0, " ", "1.0" eq "1", "|", "abc" lt "abd", "\n";
%%%
print !!1, "|", !!0, "|", !1, "|", defined(!1), "|", not(0), "\n";
%%%
my $x = 5; $x += 3; $x -= 1; $x *= 2; $x /= 7; $x **= 3; $x .= "a"; print "$x\n"; my $y; $y ||= 4; $y &&= 5; $y //= 6; print "$y\n"; my $z = 6; $z |= 1; $z &= 3; $z ^= 5; $z <<= 2; $z >>= 1; $z %= 7; print "$z\n";
%%%
my $i = 5; print $i++, $i, ++$i, $i--, --$i, "\n"; my $s = "az"; $s++; print "$s "; $s = "Zz"; $s++; print "$s "; $s = "a9"; $s++; print "$s "; $s = "zZ9"; $s++; print "$s\n";
%%%
my @a = (3, 10, 2, 33, 1); print join(",", sort @a), " ", join(",", sort { $a <=> $b } @a), " ", join(",", reverse sort { $a <=> $b } @a), " ", join(",", sort { $b cmp $a } @a), "\n";
%%%
my @s = sort { length($a) <=> length($b) or $a cmp $b } qw(pear fig apple kiwi date); print "@s\n"; sub by { $b <=> $a } print join(" ", sort by 1, 3, 2), "\n"; my $f = sub { $a <=> $b }; print join(" ", sort $f 5, 3, 4), "\n";
%%%
my @g = grep { $_ % 2 } 1 .. 9; my $n = grep /a/, qw(a b ab); print "@g $n\n"; my %m = map { $_ => 1 } qw(x y); print join(",", sort keys %m), "\n"; my @p = map { ($_, $_ * 2) } 1 .. 3; print "@p\n"; print join(",", map +($_ => 1), 1, 2), "\n"; print join(",", map { +{ a => $_ } } 1)=~/HASH/ ? "ok\n" : "no\n";
%%%
for (my $i = 0; $i < 3; $i++) { print $i } print "\n"; my $j = 0; while ($j < 5) { $j++; next if $j == 2; last if $j == 4; print $j } print "\n"; until ($j == 0) { $j-- } print "$j\n"; do { $j++ } while ($j < 3); print "$j\n"; do { $j-- } until $j <= 0; print "$j\n";
%%%
OUTER: for my $i (1 .. 3) { for my $j (1 .. 3) { next OUTER if $j == 2; last OUTER if $i == 3; print "$i$j " } } print "\n"; my @a = (1, 2, 3); $_ *= 2 for @a; print "@a\n"; for my $x (@a) { $x++ } print "@a\n"; foreach (reverse 1 .. 3) { print } print "\n";
%%%
my $k = 0; { $k++; redo if $k < 3; } print "$k\n"; my $c = 0; for my $x (1 .. 3) { $c++; } continue { $c += 10 } print "$c\n"; my $w = 0; while ($w < 3) { next if $w == 1 } continue { $w++ } print "$w\n";
%%%
if (0) { print 1 } elsif (1) { print 2 } else { print 3 } unless (0) { print 4 } else { print 5 } print 6 if 1; print 7 unless 1; print "\n"; print 1 ? "a" : "b", 0 ? "a" : 1 ? "c" : "d", "\n";
%%%
sub fact { my $n = shift; return $n <= 1 ? 1 : $n * fact($n - 1) } print fact(10), " ", fact(20), " ", fact(25), "\n"; sub ctx { return wantarray ? "list" : defined(wantarray) ? "scalar" : "void" } my @l = ctx(); my $s = ctx(); print "$l[0] $s\n";
%%%
sub swap { @_[0, 1] = @_[1, 0] } my ($x, $y) = (1, 2); swap($x, $y); print "$x $y\n"; sub inc { $_[0]++ } inc($x); print "$x\n"; sub last_ { 1; 2; 3 } print last_(), "\n"; sub noret { } my @e = noret(); print scalar(@e), "\n"; my $u = noret(); print defined $u ? 1 : 0, "\n";
%%%
my @subs; for my $i (1 .. 3) { push @subs, sub { return $i * $_[0] } } print join(",", map { $_->(10) } @subs), "\n"; sub counter { my $c = shift; return (sub { $c++ }, sub { $c }) } my ($inc, $get) = counter(5); $inc->(); $inc->(); print $get->(), "\n"; print &$get, &{$get}(), "\n";
%%%
my $fib; $fib = sub { my $n = shift; $n < 2 ? $n : $fib->($n - 1) + $fib->($n - 2) }; print $fib->(15), "\n"; use feature 'state'; sub st { state $n = 10; return $n++ } st(); st(); print st(), "\n"; use feature 'say'; say "said"; say for 1 .. 2; { local $, = "-"; local $\ = "!\n"; print 1, 2, 3; }
%%%
our $g = 1; sub show { print "$g\n" } sub test { local $g = 2; show() } test(); show(); our @ga = (1, 2); { local @ga = (3); print "@ga\n" } print "@ga\n"; our %gh = (a => 1); { local $gh{a} = 2; local $gh{b} = 3; print join(",", map { "$_$gh{$_}" } sort keys %gh), "\n" } print join(",", map { "$_$gh{$_}" } sort keys %gh), "\n";
%%%
my $s = "Hello, World"; print length $s, " ", uc $s, " ", lc $s, " ", ucfirst lc $s, " ", lcfirst $s, " ", reverse($s) . "", " ", scalar reverse($s), "\n"; print index($s, "o"), index($s, "o", 5), rindex($s, "o"), rindex($s, "o", 7), index($s, "zz"), "\n"; print substr($s, 0, 5), "|", substr($s, -5), "|", substr($s, 7, -2), "|", substr($s, 2, 3), "\n";
%%%
my $s = "Hello"; substr($s, 0, 1) = "J"; print "$s\n"; substr($s, 1, 1, "E"); print "$s\n"; substr($s, -1) =~ s/o/y!/; print "$s\n"; my $t = "abc"; { my $r = \substr($t, 1, 1); $$r = "XX"; print "$t\n"; } print lc("AB"), ord("A"), chr(66), ord(""), "\n";
%%%
print join("|", split(/,/, "a,b,,c,,")), "\n"; print join("|", split(/,/, "a,b,,c,,", -1)), "\n"; print join("|", split(//, "abc")), "\n"; print join("|", split(" ", "  a b  c ")), "\n"; print join("|", split(/(-)/, "a-b-c")), "\n"; print join("|", split(/,/, "a,b,c,d", 2)), "\n"; print scalar(my @x = split(/,/, "")), "\n"; $_ = "x y"; print join("|", split), "\n"; print join("|", split /^/, "a\nb\nc"), "\n";
%%%
print sprintf("%5d|%-5d|%05d|%+d|%x|%X|%#x|%o|%b|%e|%g|%.2f|%s|%5s|%-5s|%%|%c", 42, 42, 42, 42, 255, 255, 255, 8, 5, 1234.5, 0.00001234, 3.14159, "a", "b", "c", 65), "\n"; print sprintf("%3\$s %1\$s %2\$s", "a", "b", "c"), sprintf("%*d|%-*d|%.*f", 5, 1, 5, 2, 2, 3.14159), sprintf("%vd", "1.22.333"), "\n";
%%%
print join(",", splice(@{[1 .. 5]}, 1, 2)), "\n"; my @a = (1 .. 5); splice(@a, 1, 2, "a", "b", "c"); print "@a\n"; splice(@a, -1); print "@a\n"; splice(@a, 1, 0, "z"); print "@a\n"; my $l = splice(@a, 0, 2); print "$l @a\n"; splice(@a); print scalar(@a), "\n";
%%%
my @a = (1, 2, 3); print "last: $a[-1] $a[$#a] @a[0 .. 1]\n"; my ($x) = @a; my $n = @a; my $m = () = (5, 6, 7); print "$x $n $m\n"; my ($p, undef, $q) = @a; print "$p$q\n"; print "wantarray\n" if !defined wantarray; print "@{[ map { $_ + 1 } @a ]}\n";
%%%
print "a\tb\\n\x41\x{263a}\101\e[0m\n"; print 'a\tb\'c\\', "\n"; print q(a(b)c), qq{x{1}y}, "\n"; my $v = "val"; print "$v ${v}s @{[1+1]} \$v \@x $v->[0]\n" if 0; print "${\ 'ref'} \u\LHELLO wORLD\E! \Uabc\E \Qa.b\E\n";
%%%
my $h = <<"A" . <<'B'; print $h;
x ${\ 1}
A
y $z
B
%%%
my $t = <<~EOT; print $t;
    indented
      more
    done
    EOT
%%%
my $d = eval { die "oops\n"; 1 }; print "err: $@" unless $d; eval { die { code => 42 } }; print $@->{code}, "\n"; eval { eval { die "in\n" }; print "got $@"; die "out\n" }; print "then $@"; my $r = eval { 5 }; print "$r|$@|\n"; print eval "1 +", "|", $@ ? "syntax\n" : "none\n"; print eval("2 * 3"), "\n"; die "final\n";
%%%
eval { my $x = 1 / 0 }; print $@; eval { my $x = 1 % 0 }; print $@; eval { sqrt(-1) }; print $@; eval { log(0) }; print $@; eval { my $x; my @y = @$x; print "ok\n" }; print $@; eval { use strict; my $x; my @y = @$x; }; print $@; eval { use strict; my $x = "a"; print @$x }; print $@; eval { undef->foo }; print $@; eval { Foo->bar }; print $@; eval { nosuch(1) }; print $@;
%%%
warn "careful\n"; warn "line"; local $SIG{__WARN__} = sub { print "W: $_[0]" }; warn "x\n"; local $SIG{__DIE__} = sub { print "D: $_[0]" }; eval { die "y\n" }; print "after $@";
%%%
use warnings; my $x; my $y = $x + 1; my $z = "a" . $x; print "$x\n"; my @a; print $a[2] . "\n"; my %h; print $h{q} . "\n"; my $n = "abc" + 1; print "$n\n"; print "3x" * 1, "\n"; my $s = substr("abc", 5); print undef == 0, "\n"; my $q = join(",", 1, undef);
%%%
use strict; my $x = 1; eval q{ $y = 2; }; print $@; eval q{ my $z = foo; }; print $@; eval q{ no strict; $y = 2; print "$y\n" }; print $@; eval { no strict 'refs'; my $n = "dyn"; $$n = 7; @$n = (1, 2); print ${"dyn"}, "@{'dyn'}\n"; *{"main::made"} = sub { "made @_" }; print made(1), "\n" }; print $@;
%%%
print "chained\n" if 1 < 2; my ($a, $b) = (10, 3); printf "%s %s %s\n", $a & $b, $a | $b, $a ^ $b; print ~0, " ", ~5 & 0xFF, " ", 1 << 4, " ", 256 >> 2, " ", -1 >> 60, "\n"; print "ab" | "  ", "|", "AB" ^ "  ", "\n";
%%%
my $str = "x=1;y=2"; my %h = map { split /=/ } split /;/, $str; print join(",", map { "$_$h{$_}" } sort keys %h), "\n"; my %inv = reverse %h; print join(",", map { "$_$inv{$_}" } sort keys %inv), "\n"; my @sl = @h{qw(x y)}; print "@sl\n"; @h{qw(a b)} = (7, 8); print join(",", map { "$_$h{$_}" } sort keys %h), "\n"; my %s; @s{1 .. 3} = (); print join(",", sort keys %s), "\n"; my %sub = (%h{'a', 'b'}); print join(",", map { "$_$sub{$_}" } sort keys %sub), "\n";
%%%
while (my ($k, $v) = each %{{ a => 1 }}) { print "$k$v\n"; last } my %h = (a => 1, b => 2); my $c = 0; while (my ($k, $v) = each %h) { $c += $v } print "$c\n"; print "full\n" if %h; my @e = (); print "no\n" if !@e; print scalar(%h), "\n"; my $cnt = %h; print "$cnt\n"; delete @h{qw(a b)}; print scalar(keys %h), "\n";
%%%
my @a = ([1, 2], [3, 4]); print $a[1][0], $a[1]->[1], "@{$a[0]}", "\n"; for my $r (@a) { print join("-", @$r), "\n" } my @copy = map { [@$_] } @a; $copy[0][0] = 9; print $a[0][0], $copy[0][0], "\n"; print ref([]), ref({}), ref(\1), ref(sub { }), ref(\\1), ref(qr/a/), ref(\my @z), "|", ref(1), "\n"; print "same\n" if $a[0] == $a[0]; my $r = \my @arr; push @$r, 1, 2; print "@arr\n";
%%%
my $r = [1, 2, 3]; print "$$r[0] ${$r}[1] $r->[2] $#$r $#{$r} @$r[0, 1] @{$r}[1, 2]\n"; print $r->@*, " ", $r->$#*, " ", join(",", $r->@[0, 1]), "\n"; my $h = { a => 1 }; print "$h->{a} $$h{a} @{$h}{a} ", join(",", $h->%*), "\n"; my $c = \&CORE::length; my $s = \"str"; print $$s, "\n"; my $g = \*STDOUT; print $g "via glob\n"; print {$g} "block\n"; print STDOUT "std\n"; print {*STDOUT} "x\n";
%%%
print "a" lt "b" ? 1 : 0, "a" . "b" x 2 . "c", -2 ** 2, !0 + 1, 1 + 1 . 1 + 1, "\n"; print 1 || 2, 0 || 3, 1 && 2, 0 // 4, undef // 5, "\n"; my @x = (1) x 3; print "@x\n"; print "yes\n" if not 0 and 1; my $v = 0 || ''; print "[$v]\n"; print 5 . '', -"foo", -"-foo", - -1, "\n"; print 07 + 1, "1" + "1", "1" . "1", "\n";
%%%
my ($x, $y) = (3, 4); ($x, $y) = ($y, $x); print "$x $y\n"; my @a = (my $c = 5, 6); print "@a $c\n"; my $z = my $w = 3; print $z + $w, "\n"; ($x += 2) *= 3; print "$x\n"; (my $t = "abc") =~ tr/a-c/A-C/; print "$t\n"; my ($f, @r) = reverse 1 .. 3; print "$f @r\n"; print((1, 2, 3)[1], (sort { $b <=> $a } 1 .. 3)[0], "\n"); my ($m, $n) = (1); print defined $n ? 1 : 0, "\n"; local $_ = 7; print; print "\n";
%%%
print "1" == 1.0 ? "eq" : "ne", " ", "abc" == 0 ? "eq" : "ne", " ", "10" <=> "9", " ", "10" cmp "9", " ", 1 <=> "nan", "|\n"; print 9**20, " ", 9**0.5, " ", -8 ** (1/3), " ", 1e308 * 10, " ", -1e308 * 10, " ", (9**9**9) / (9**9**9), "\n"; print int(1e20), " ", 1e20 % 7, " ", 2**53 + 1, " ", 0.1 + 0.7, " ", 1.1 * 3, " ", 1e-7, "\n"; print 1.0 . "", " ", 1.10 . "", " ", 100 . "", " ", 1e5 . "", " ", 0x7fffffffffffffff, " ", -0.0, " ", 0 * -1, "\n";
%%%
print abs(-5), sqrt(16), " ", atan2(1, 1) * 4, " ", sin(0), cos(0), " ", exp(1), " ", log(10), " ", hex("ff"), hex("0xFF"), oct("755"), oct("0x1F"), oct("0b11"), " ", int("42abc"), "\n"; print join(",", unpack("A2 x2 A2", "abXXcd")), " ", unpack("%32C*", "abc"), " ", join(",", unpack("(A2)*", "aabbc")), " ", unpack("H*", pack("n", 258)), " ", length(pack("N", 1)), " ", join(",", unpack("w*", pack("w*", 1, 300))), "\n"; print lc(undef), ucfirst(""), "|", join("-", 1), "|", "abc" x -1, "\n"; print join(",", (1, 2, 3)[0, 2]), "\n"; print chop(my $s = "abc"), chomp(my $t = "abc\n"), "\n";
%%%
my $x = "abc"; for ($x) { s/a/1/; s/b/2/; } print "$x\n"; my $n = ($x =~ s/\d/#/g); print "$n $x\n"; my $y = $x =~ s/#/-/gr; print "$y $x\n"; my $str = "a1b22"; my @n = $str =~ /\d+/g; print "@n\n"; my ($l, $d) = $str =~ /([a-z])(\d)/; print "$l$d\n"; my $cnt = () = $str =~ /\d/g; print "$cnt\n"; while ($str =~ /([a-z])(\d+)/g) { print "$1:$2 ", pos($str), ";" } print "\n"; $str =~ s/(\d+)/$1*2/ge; print "$str\n"; $str =~ s/(\w)/<$1>/; print "$str $& $` $'\n";
%%%
my $s = sprintf "%s-%s", "a"; print "$s\n"; print "A".."C", "\n"; print join(",", "aa" .. "ad"), " ", join(",", "01" .. "05"), " ", join(",", 2.5 .. 5.5), "\n"; my @e = (5 .. 1); print scalar(@e), "\n"; print "ok" . ("a" eq 'a') . "\n"; print "done", "\n" if !defined(undef); exit 3; print "never\n"; END { print "end block\n" }
%%%
my $f = eval(" package main; sub {   \n return 1; } "); print ref($f), $f->(), "\n"; sub q1 { return ::q2(@_) } sub q2 { return "q2@_" } print q1(3), "\n"; my @s = map { sub { return $_[0] + 1 } } 1 .. 2; print $s[1]->(4), "\n"; sub q3 { my $x = shift; return ::q2($x) unless $x > 2; sub { return 7 } } print q3(1), q3(4)->(), "\n";

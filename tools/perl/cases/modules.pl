use List::Util qw(sum max min first reduce shuffle uniq any all none sum0 product pairs pairkeys pairvalues pairmap maxstr minstr head tail); print sum(1 .. 4), max(3, 9, 2), min(3, 9, 2), first { $_ > 3 } (1, 5, 7); print reduce { $a * $b } 1 .. 5; print "\n"; print join(",", uniq(1, 1, 2, 3, 3)), " ", (any { $_ == 2 } 1, 2) ? 1 : 0, (all { $_ } 1, 0) ? 1 : 0, (none { $_ } 0) ? 1 : 0, sum0(), product(2, 3), "\n"; print join(",", map { "$_->[0]-$_->[1]" } pairs(1 .. 4)), join(",", pairkeys(1 .. 4)), join(",", pairvalues(1 .. 4)), join(",", pairmap { "$a$b" } 1 .. 4), "\n"; print maxstr("a", "c", "b"), minstr("b", "a"), " ", join(",", head(2, 1 .. 5)), " ", join(",", tail(2, 1 .. 5)), join(",", head(-2, 1 .. 5)), "\n"; print scalar(uniq(1, 1, 2)), defined sum() ? 1 : 0, scalar(my @s = shuffle(1 .. 10)), "\n";
%%%
use Scalar::Util qw(blessed reftype looks_like_number refaddr dualvar readonly weaken); my $o = bless [], 'X'; print blessed($o), " ", reftype($o), " ", defined blessed([]) ? 1 : 0, " ", refaddr($o) == $o + 0 ? 1 : 0, "\n"; print join(",", map { looks_like_number($_) ? 1 : 0 } 1, "1.5", "1e5", "abc", "", " 1 ", "0x10", "Inf", "nan", undef, "1a", "-5", "+.5"), "\n"; my $d = dualvar(5, "five"); print $d + 1, $d, "\n"; print readonly(1) ? 1 : 0, "\n";
%%%
use POSIX; print floor(-3.5), ceil(-3.5), floor(3.7), ceil(3.2), " ", fmod(10, 3), " ", pow(2, 8), " ", INT_MAX, " ", DBL_MAX, "\n"; print strftime("%Y-%m-%d %H:%M:%S %j %a %b", 0, 0, 0, 15, 5, 99), "\n"; print join(",", strtol("ff", 16)), " ", join(",", strtol("077", 0)), " ", POSIX::round(2.5), POSIX::trunc(-2.7), "\n"; print strftime("%A %d %B %Y", gmtime(86400 * 365)), "\n"; print mktime(0, 0, 0, 1, 0, 70), "\n"; print LONG_MAX, " ", UINT_MAX, " ", DBL_EPSILON, "\n"; print POSIX::strtod("3.14abc"), "\n"; print isatty(0) ? 1 : 0, "\n";
%%%
use Data::Dumper; $Data::Dumper::Sortkeys = 1; print Dumper({ a => 1, b => [1, 'x', undef], c => { d => \"s" } }); print Dumper(1, "a'b", [1, [2, 3]]); { local $Data::Dumper::Indent = 1; print Dumper([{ a => [1, 2] }, 'x']) } { local $Data::Dumper::Terse = 1; local $Data::Dumper::Indent = 0; print Dumper({ k => [1, 2.5, "007", -3, 1e10, 12345678901] }), "\n" } my $o = bless { n => 1 }, 'Foo::Bar'; print Dumper($o); print Data::Dumper->Dump([[1, 2], 5], ['name', 'x']); print Data::Dumper->Dump([[1, 2], { q => 1 }], ['*name', '*h']); print Dumper([], {}, \[]), Dumper(undef); my $c = [1]; push @$c, $c; print Dumper($c); print Dumper(qr/a.b/i), Dumper("multi\nline"); print Data::Dumper->new([[1, 2]], ['r'])->Indent(0)->Dump, "\n"; { local $Data::Dumper::Useqq = 1; print Dumper("tab\t\n\x01\$") } { local $Data::Dumper::Maxdepth = 1; my $t = Dumper([[1]]); $t =~ s/0x[0-9a-f]+/ADDR/; print $t }
%%%
use Carp; sub f { carp "careful" } sub g { eval { croak "bad thing" }; print "E: $@" } f(1, "two"); g(1, undef, [1] ? "x" : 0); package Mod; use Carp; sub new { croak "need arg" unless $_[1]; } sub long { Carp::confess("trace") } package main; eval { Mod->new }; print $@; eval { Mod::long("a", 5) }; print $@; eval { Carp::croak("direct\n") }; print $@; print Carp::shortmess("short"), Carp::longmess("long"); croak "top";
%%%
use Time::Local; print timegm(0, 0, 0, 1, 0, 2000), " ", timegm(1, 2, 3, 4, 5, 110), "\n"; my @t = gmtime(0); print "@t\n"; print scalar(gmtime(0)), "\n"; my ($d, $m, $y) = (gmtime(1e9))[3, 4, 5]; print "$d $m $y\n"; use MIME::Base64; print encode_base64("Hello, World!"), decode_base64("SGVsbG8="), "\n"; print encode_base64("x" x 60); use Digest::MD5 qw(md5_hex); print md5_hex("abc"), "\n"; use Storable qw(dclone); my $x = { a => [1, 2] }; my $c = dclone($x); $c->{a}[0] = 9; print $x->{a}[0], "\n"; use Encode; my $s = "\x{e9}"; my $b = encode("UTF-8", $s); print length $b, length decode("UTF-8", $b), "\n"; use Text::ParseWords; print join("|", shellwords(q{a "b c" d\ e 'f g'})), "\n"; use File::Basename; print basename("/a/b.txt"), dirname("/a/b.txt"), " ", join(",", fileparse("/x/y.tar.gz", qr/\.[^.]*/)), "\n";
%%%
package My::Mod; use Exporter 'import'; our @EXPORT_OK = qw(foo $var @arr); our %EXPORT_TAGS = (all => \@EXPORT_OK); our $var = 5; our @arr = (1, 2); sub foo { "foo(@_)" } BEGIN { $INC{'My/Mod.pm'} = 1 } package main; BEGIN { My::Mod->import(qw(foo)) } print foo(1), "\n"; BEGIN { @My::Mod::EXPORT_OK = qw(foo $var @arr); %My::Mod::EXPORT_TAGS = (all => \@My::Mod::EXPORT_OK); My::Mod->import(':all') } print "$var @arr\n"; eval { My::Mod->import('nope') }; print $@ ? "failed\n" : "ok\n"; use parent -norequire, 'My::Mod'; print main->can('foo') ? 1 : 0, "\n"; eval { require No::Such }; print $@; eval "use No::Such2; 1" or print $@; print $INC{'strict.pm'} ? 1 : 0, "\n"; require strict; print "$]\n";
%%%
use strict; use warnings; use feature qw(say signatures); no warnings 'experimental'; sub add($x, $y = 10, @r) { return $x + $y + @r } say add(1); say add(1, 2); say add(1, 2, 3, 4); sub named(%o) { join ",", map { "$_$o{$_}" } sort keys %o } say named(a => 1, b => 2); eval { add() }; print $@; sub two($a, $b) { "$a$b" } eval { two(1) }; print $@; eval { two(1, 2, 3) }; print $@; my $anon = sub ($q) { $q * 2 }; say $anon->(4); sub none() { "none" } say none; sub slurp($first, @rest) { scalar @rest } say slurp(1, 2, 3); sub def($x, $y = $x * 2) { $y } say def(4); sub ign($, $b) { $b } say ign(1, 2);
%%%
printf "%s\n", join ",", map { sprintf "%.3g", $_ } 1234567, 0.00012345, 1.5, 100; printf "%-10s|%10s|%010.3f|%+.2e|% d\n", "left", "right", 3.14159, 12345.678, 5; printf "%s %s\n", "only"; printf "%d%%\n", 50.9; printf "%s\n", 1e9; printf "%d\n", "12abc"; printf "%5.1f|%-8.3s|%08b|%#o|%#b\n", 2.25, "abcdef", 10, 8, 5; printf "%2\$s-%1\$s\n", "a", "b"; printf "%v02x\n", "1.2.3"; printf "%.0f %.0f %.0f\n", 0.5, 1.5, 2.5; printf "%g %g %g\n", 1e-5, 123456789, 0.0001; printf "%x %X %o\n", -1, 3735928559, -1; printf "%s %s\n", 1.0, 1e-5; printf "%e\n", 0; printf "[%*s] [%-*s]\n", 6, "ab", 6, "cd"; printf "%c%c\n", 72, 105; printf "%.15g %.17g\n", 0.1, 0.1; printf "%i\n", -7.9; printf "%zzz\n"; printf "%s\n", -0.0;
%%%
my @a = (5, 3, 9); my ($min) = sort { $a <=> $b } @a; print "$min\n"; print "@{[sort @a]}\n"; my @u = do { my %s; grep { !$s{$_}++ } qw(a b a c b) }; print "@u\n"; my $x = do { 1; 2; 5 }; print "$x\n"; my $v = do { if (0) { "a" } else { "b" } }; print "$v\n"; my @l = do { (1, 2, 3) }; print "@l\n"; print "wa: ", (sub { wantarray ? "l" : "s" })->(), "\n"; my $s = (sub { wantarray ? "l" : "s" })->(); print "$s\n"; my @e = (1) x 3; print "@e[0..1]\n"; print "last: ", (1, 2, 3)[-1], "\n"; print join(",", (sort { $a <=> $b } 10, 9, 8)[0 .. 1]), "\n"; my ($q) = grep { $_ eq 'b' } @u; print $q, "\n"; print exists $a[1] ? 1 : 0, exists $a[9] ? 1 : 0, "\n"; my @d = (1, 2, 3); delete $d[2]; print scalar(@d), "\n"; print "ok\n" if (grep { $_ == 3 } @a); local $" = "-"; print "@a\n"; local $, = ","; print 1, 2; print "\n"; my @n = (1 .. 3, 'a' .. 'c'); print @n; print "\n"; $, = undef; my @srt = sort { $b <=> $a || $a cmp $b } (1, 2, 1); print "@srt\n"; print "$#{[1,2,3]}\n"; print lc "ABC" . "DEF", "\n"; my $i = 3; print "i$i--", $i--, "\n"; print "a" . ($i > 1 ? "b" : "c") . "d\n";
%%%
use Errno qw(ENOENT EACCES);
open(my $f, "<", "/nonexistent") or print "no: ", $!+0, " ", ENOENT, " ", ($!{ENOENT} ? "yes" : "no"), ($!{EACCES} ? "yes" : "no"), "\n";
print Errno::EPIPE(), " ", (exists $!{EINTR} ? 1 : 0), (exists $!{EFOO} ? 1 : 0), "\n";
%%%
use IO::Handle; 
our ($x, @x, %x) = (5); @x = (1,2); %x = (k => 'v'); sub x { "code" }
my $sx = *x{SCALAR}; print $$sx, "@{*x{ARRAY}}", *x{HASH}{k}, *x{CODE}->(), *x{NAME}, *x{PACKAGE}, "\n";
my $g = \*x; print ${*$g{ARRAY}}[1], ${*{$g}{HASH}}{k}, defined *nn{CODE} ? 1 : 0, defined *nn{ARRAY} ? 1 : 0, ref *nn{SCALAR}, ref *x{GLOB}, "\n";
print ref(*STDOUT{IO}), "\n"; print {*STDOUT{IO}} "hi\n"; my $io = *STDOUT{IO}; print $io "there\n"; print fileno(*STDOUT{IO}), "\n";
my $fh = \*STDOUT; print fileno($fh), *{$fh}{PACKAGE}, *{$fh}{NAME}, defined(*{$fh}{BAD}) ? 1 : 0, "\n";
*STDOUT{IO}->autoflush(1); *STDOUT{IO}->print("m\n"); my $q = "" . *STDOUT{IO}; $q =~ s/\(.*//; print "$q\n"; print *STDOUT{IO}->can("print") ? 1 : 0, UNIVERSAL::isa(*STDOUT{IO}, "IO::File") ? 1 : 0, "\n";
%%%
use IO::Handle; my $r = eval { STDOUT->autoflush(1) }; print defined $r ? "r=$r" : $@, "\n"; STDOUT->print("x\n"); STDOUT->printf("%d\n", 3); my $fh = \*STDOUT; $fh->print("y\n"); eval { $fh->say("z") }; print STDOUT->opened ? 1 : 0, STDOUT->fileno, "\n";
%%%
open(my $f, '>', "/dev/null"); $| = 5; my $o = select($f); print STDOUT $|, "\n"; $| = 1; select($o); print $|, "\n"; $| = 0; select($f); print STDOUT $|, "\n"; $|--; print STDOUT $|, "\n"; $|--; print STDOUT $|,"\n";
%%%
for my $e (split /\n/, <<'X') { print "$e => ", eval $e, "\n"; }
1e18+1e18
1e18+1
1+1e18
1e18+1e17
1e16+1e16
1e16+2e16
2e16+1
2e16+2
1e18-1e17
1e18*2
2*1e18
1e16*1e2
9007199254740993.0+1
9007199254740994.0+1
9007199254740992.0+9007199254740992.0
9007199254740991.0+1
9007199254740991.0+2
1e17+0
1e17-0
0+1e17
1e17*1
my $x=1e17; $x+1
my $x=1e17; my $y=1e17; $x+$y
my $x=1e17; my $y=3e17; $x+$y
my $x=1e17; my $y=3; $x*$y
my $x=-1e17; my $y=3; $x*$y
-1e17+1
-1e17-1e17
1e16+1e3
1e16+1e15
9e18+1e17
9.3e18+1e17
1e19+1e19
2**53
2**54
2**62+1e18
2**62*1
3**30+1
3**35+1
3**30
3**35
X
%%%
for my $e (split /\n/, <<'X') { print "$e => ", eval $e, "\n"; }
4e18+1e17
4.6e18+1e10
4.7e18+1e10
4.5e18+1e17
4.5e18+2e17
4e18-5e18
5e18-4e18
4.7e18-4.6e18
4.5e18-4.6e18
-4e18-5e18
1e17+0.5
2.3e18+2.3e18
2.3e18+2.4e18
X
%%%
use Data::Dumper; $Data::Dumper::Indent = 0;
my $n = 5; my $s = "$n"; my $i = "7"; my $z = $i + 0; my $f = 2.0; my $g = 6/2;
for my $u (0, 1) { $Data::Dumper::Useqq = $u; $Data::Dumper::Sortkeys = 1;
print Dumper("1", 1, 1.0, 1e3, -1, "-1", 0, "0", 1.5, "1.5", 12345678901, "12345678901", 123456789, 1234567890, -123456789, -1234567890, $n, $s, $f, $g, "01", "", undef, "a", 1e20, [1,"1",1.0], { 1 => "1", "01" => 1, a => 1.0, -1 => -1, 12345678901 => 1 }, 1==0, -0.0, "1e3", \1, \"1"), "\n"; }
$Data::Dumper::Useqq = 0; $Data::Dumper::Useperl = 1; print Dumper("1", 1, 1.0, "-1", 1.5, 1234567890);
%%%
use IO::Handle;
open(my $f, '>', "io2.out") or die; my $o = $f->autoflush; print "$o|", $f->autoflush(0), "|", $f->autoflush, "\n"; $f->print("l1\nl2\nl3"); $f->close; print $f->opened ? 1 : 0, "\n";
use IO::File; $f = IO::File->new("io2.out", "r"); print ref($f), $f->getline, $f->tell, join("|", $f->getlines), $f->eof ? 1 : 0, "\n"; $f->seek(0, 0); print $f->input_line_number, <$f>, "\n"; $f->binmode; $f->close;
print defined(IO::File->new("/nonexistent/x")) ? 1 : 0, "\n"; my $t = IO::File->new("io2.out", "a"); print $t->printf("%s", "zz"), $t->flush ? 1 : 0; undef $t; print -s "io2.out", "\n"; print $f->blocking, "\n" if 0;

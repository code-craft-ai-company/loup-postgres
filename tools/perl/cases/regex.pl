for my $t ("foobar", "barfoo", "FOO") { print $t =~ /foo/ ? 1 : 0, $t =~ /^foo/ ? 1 : 0, $t =~ /foo$/i ? 1 : 0, " " } print "\n";
%%%
if ("2024-01-15" =~ /^(\d{4})-(\d\d)-(\d\d)$/) { print "$1/$2/$3 @- @+\n" } if ("key=val" =~ /(?<k>\w+)=(?<v>\w+)/) { print "$+{k} $+{v}\n" } print join("|", "a,b;c" =~ /[^,;]+/g), "\n";
%%%
$_ = "aaa bbb"; my $n = tr/a//; print "$n\n"; (my $c = $_) =~ tr/a-z/A-Z/; print "$c\n"; tr/a-b//cd; print "$_\n"; $_ = "aabbcc"; tr/a-c//s; print "$_\n"; my $r = ($_ = "hello") =~ tr/a-y/b-z/r; print "$r\n"; $_ = "x\ty"; tr/\t/ /; print "$_\n"; y/x/z/; print "$_\n";
%%%
my $s = "The quick brown fox"; my @w = $s =~ /(\w+)/g; print scalar(@w), "@w\n"; $s =~ s/(\w+) (\w+)/$2 $1/; print "$s\n"; $s =~ s/(\w+)/\u$1/g; print "$s\n"; $s =~ s/\s+//g; print "$s\n"; (my $t = $s) =~ s/[A-Z]/lc $&/ge; print "$t\n";
%%%
my $re = qr/(\d+)/i; print "$re\n"; print "a12b" =~ $re ? $1 : "no", "\n"; print "x-5" =~ /x-$re/ ? $1 : "no", "\n"; my @l = map { qr/$_/ } qw(a b); print "b" =~ $l[1] ? "y" : "n", "\n"; my $x = qr/a.c/sx; print "$x", ref $x, "\n"; my $str = "a.c"; print "abc" =~ /^\Q$str\E$/ ? 1 : 0, "a.c" =~ /^\Q$str\E$/ ? 1 : 0, "\n";
%%%
print join("|", "aXbXc" =~ /^(.*?)X(.*)$/), "\n"; print "foobar" =~ /foo(?=bar)/ ? "$&" : "", "foobaz" =~ /foo(?!bar)/ ? "$&" : "", "\n"; print "price 100" =~ /(?<=price )\d+/ ? $& : "", "\n"; print "abab" =~ /^(ab)\1$/ ? "y" : "n", "\n"; print "aaa" =~ /a{2}/ ? "$&" : "", "aaaa" =~ /a{2,3}/ ? "$&" : "", "aaaa" =~ /a{2,}?/ ? "$&" : "", "\n";
%%%
my $t = "line1\nline2\nline3"; my @m = $t =~ /^(\w+)$/mg; print "@m\n"; print $t =~ /1.l/ ? 1 : 0, $t =~ /1.l/s ? 1 : 0, "\n"; print $t =~ /\Aline1$/m ? 1 : 0, $t =~ /line3\z/ ? 1 : 0, "a\n" =~ /a$/ ? 1 : 0, "a\n" =~ /a\z/ ? 1 : 0, "a\n" =~ /a\Z/ ? 1 : 0, "\n"; my $x = "a b # c"; print $x =~ / a \s b [ ] \# # comment
 /x ? "x ok" : "x no", "\n";
%%%
my $s = "aaa"; my $c = $s =~ s/a/b/; print "$c $s\n"; $c = $s =~ s/z/b/; print "[", $c, "] $s\n"; $c = ($s =~ s/./x/g); print "$c $s\n"; $s = "abc"; $s =~ s/(b)/[$1]/; print "$s\n"; $s =~ s{\[}{(}; $s =~ s!\]!)!; print "$s\n"; my $e = "3+4"; $e =~ s/(\d+)\+(\d+)/$1+$2/e; print "$e\n"; $e = '$x'; my $x = 5; $e =~ s/(\$\w+)/$1/ee; print "$e\n";
%%%
my $p = "aXbX"; while ($p =~ /X/g) { print pos($p), " " } print defined pos($p) ? 1 : 0, "\n"; $p =~ /b/g; print pos($p), "\n"; $p =~ /\GX/ and print "G ok\n"; pos($p) = 0; $p =~ /\Ga/gc and print "gc ", pos($p), "\n"; $p =~ /zzz/gc; print pos($p), "\n"; my $lex = "12 + 34"; { if ($lex =~ /\G\s+/gc) { redo } if ($lex =~ /\G(\d+)/gc) { print "N$1 "; redo } if ($lex =~ /\G(\+)/gc) { print "O$1 "; redo } } print "\n";
%%%
print join("|", split(/\s*,\s*/, "a , b,c ,d")), "\n"; print join("|", split(/(,)|(;)/, "a,b;c")), "\n" if 0; print join("|", split("x", "axbxc")), "|", join("|", split(/b/i, "aBcbd")), "\n"; print join("|", map { defined ? $_ : "u" } split(/(a)|b/, "xay b")), "\n"; my ($h, $t) = split /:/, "k:v:w", 2; print "$h $t\n"; print scalar(() = split(/,/, "a,b,c", -1)), "\n"; print join("|", split(/(?=b)/, "abab")), "\n"; print join("|", split(//, "abc", 2)), "\n"; print join("|", split(/,/, ",a,,b")), "\n";
%%%
my $nested = qr/\((?:[^()]++|(?R))*\)/; "x(a(b)c)y" =~ /(\((?:[^()]++|(?1))*\))/ and print "$1\n"; "aaab" =~ /^(a++)b/ and print "$1\n"; print "aaa" =~ /^a++a/ ? 1 : 0, "\n"; print "foo" =~ /^(?:f|fo)o$/ ? 1 : 0, "\n"; print "abcd" =~ /(?<first>a)(?:b)(c)/ ? "$1$2" : "", "\n"; "ab" =~ /(x)?(b)/; print defined $1 ? 1 : 0, $2, $+, "\n"; print "cat dog" =~ /(?|(cat)|(dog))/ ? $1 : "", "\n"; print "aB" =~ /a(?i)b/ ? 1 : 0, "AB" =~ /a(?i:b)/ ? 1 : 0, "\n";
%%%
my $u = "caf\x{e9} \x{3b1}"; print length $u, " ", $u =~ /\w+/ ? length $& : 0, "\n"; print "\x{3b1}" =~ /\x{391}/i ? 1 : 0, "é" =~ /^..$/ ? 2 : 1, "\n" if 0; print "a1_" =~ /^[[:alnum:]_]+$/ ? 1 : 0, "a b" =~ /^[[:alpha:][:space:]]+$/ ? 1 : 0, "12" =~ /^[[:^digit:]]/ ? 1 : 0, "\n"; print "tab\there" =~ /\t/ ? 1 : 0, "x" =~ /[^\W\d_]/ ? 1 : 0, "]" =~ /[]]/ ? 1 : 0, "-" =~ /[a-]/ ? 1 : 0, "\\" =~ /[\\]/ ? 1 : 0, "\n"; print "ab\x{100}" =~ /\x{100}/ ? 1 : 0, "a\x00b" =~ /\0/ ? 1 : 0, "\n";
%%%
"abc" =~ /b/; { "xyz" =~ /y/; print "$&\n" } print "$&\n"; sub m { "q" =~ /q/; } m(); print "$&\n"; if ("a" =~ /(a)/) { if ("b" =~ /c/) { } print "$1\n" } "first" =~ /(f)/; "second" =~ /nomatch/; print "$1\n"; for my $i (1 .. 2) { "n$i" =~ /(\d)/; print $1 } print "$1\n";
%%%
eval { "a" =~ /(/ }; print $@; my $bad = "a("; eval { "a" =~ /$bad/ }; print $@; $bad = "*a"; eval { "a" =~ /$bad/ }; print $@; $bad = "[a"; eval { "a" =~ /$bad/ }; print $@; $bad = "a{2,1}"; eval { "a" =~ /$bad/ }; print $@; $bad = "(?<n"; eval { "a" =~ /$bad/ }; print $@; $bad = "a)"; eval { "a" =~ /$bad/ }; print $@; $bad = "\\"; eval { "a" =~ /$bad/ }; print $@; $bad = "(?z)"; eval { "a" =~ /$bad/ }; print $@; $bad = "[z-a]"; eval { "a" =~ /$bad/ }; print $@; $bad = "\\1"; eval { "a" =~ /$bad/ }; print $@;
%%%
eval q{ "a" =~ /(/ }; print $@; eval q{ "a" =~ /a**/ }; print $@; eval q{ tr/a-z }; print $@; eval q{ s/a/b }; print $@; eval q{ "abc }; print $@; eval q{ q( }; print $@; eval q{ "a" =~ /b }; print $@; eval q{ <<EOT; }; print $@;
%%%
my @r = ("a=1, b=2" =~ /(\w)=(\d)/g); print "@r\n"; my %h = "a=1, b=2" =~ /(\w)=(\d)/g; print join(",", map { "$_$h{$_}" } sort keys %h), "\n"; my ($first) = "xyz" =~ /(y)/; print "$first\n"; my $b = () = "aaa" =~ /a/g; print "$b\n"; print "yes\n" if "foo" !~ /bar/; my $v = "abc" =~ /b/; print "$v\n"; my @none = "abc" =~ /z/; print scalar(@none), "\n"; my @one = "abc" =~ /b/; print "@one\n";
%%%
my $csv = 'a,"b,c",d'; my @f; push @f, defined $1 ? $1 : $2 while $csv =~ /"([^"]*)"|([^,]+)/g; print join("|", @f), "\n"; my $s = "a.b.c"; (my $q = $s) =~ s/\./::/g; print "$q\n"; my $num = "1234567"; 1 while $num =~ s/^(\d+)(\d{3})/$1,$2/; print "$num\n"; my $tr = "  trim  "; $tr =~ s/^\s+|\s+$//g; print "[$tr]\n"; my $tpl = "Hi {name}, {age}"; my %d = (name => "Bo", age => 5); $tpl =~ s/\{(\w+)\}/$d{$1}/g; print "$tpl\n"; my $fn = sub { uc shift }; $tpl =~ s/(\w+)/$fn->($1)/e; print "$tpl\n";
%%%
my $x = "aaa"; my $i = 0; $x =~ s/a/$i++/ge; print "$x\n"; my $y = "abc"; $y =~ s/(.)/ord($1) . ","/ge; print "$y\n"; $y = "a-b"; $y =~ s/(\w)-(\w)/$2-$1/; print "$y\n"; $y =~ s/-/\//; print "$y\n"; $y =~ s|/|\\|; print "$y\n"; $y = "xx"; $y =~ s/x/\$&/; print "$y\n"; $y = "path"; $y =~ s'path'$dir'; print "$y\n"; $_ = "global"; s/glob/loc/; print "$_\n"; my @a = ("a1", "b2"); s/\d// for @a; print "@a\n"; my ($z) = map { s/a/b/r } "aa"; print "$z\n";
%%%
print "a b c" =~ /(?<x>\w) (?<y>\w)/ ? join(",", map { "$_=$+{$_}" } sort keys %+) : "", "\n"; "zoo" =~ /(?<l>o)\k<l>/ and print "k ok\n"; "aa" =~ /(a)\g1/ and print "g ok\n"; "aa" =~ /(a)\g{-1}/ and print "g-1 ok\n"; print "foo.bar" =~ /^(?<base>.+)\.(?<ext>\w+)$/ ? "$+{base} $+{ext}\n" : ""; print "\N{U+41}", "\x41\x{42}\103", "\n"; print "a\nb" =~ /a\Rb/ ? 1 : 0, "a b" =~ /a\hb/ ? 1 : 0, "ab" =~ /a\Kb/ ? $& : "", "\n"; (my $k = "foobar") =~ s/foo\Kbar/X/; print "$k\n";
%%%
my $long = "x" x 50000; print $long =~ /^(x)*$/ ? "ok" : "no", "\n"; print $long =~ /^(?:x|y)*z/ ? "ok" : "no", "\n"; my $s = ("ab" x 1000) . "c"; print $s =~ /^(?:ab)+c$/ ? "ok" : "no", "\n"; $s =~ s/ab/b/g; print length $s, "\n"; my $words = join " ", map { "word$_" } 1 .. 2000; my %c; $c{$_}++ for $words =~ /\b(\w+)\b/g; print scalar(keys %c), "\n";

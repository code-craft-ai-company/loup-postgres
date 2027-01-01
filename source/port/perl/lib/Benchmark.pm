# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Benchmark;
require Exporter;
require Time::HiRes;
our @ISA = ('Exporter');
our @EXPORT = qw(timeit timethis timethese timediff timestr);
our @EXPORT_OK = qw(timesum cmpthese countit clearcache clearallcache disablecache enablecache);
sub new { bless [Time::HiRes::time(), 0], shift }
sub timediff { bless [$_[0][0] - $_[1][0], 0], 'Benchmark' }
sub timestr { sprintf '%2d wallclock secs', $_[0][0] }
sub timeit {
    my ($count, $code) = @_;
    my $from = Benchmark->new;
    if (ref $code) { &$code for 1 .. $count } else { eval "for (1 .. \$count) { $code }" }
    return timediff(Benchmark->new, $from);
}
1;

# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Text::Abbrev;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = ('abbrev');
sub abbrev {
    my (%table, %seen);
    my $to = ref $_[0] ? shift : undef;
    for my $word (@_) {
        for my $n (reverse 1 .. length($word) - 1) {
            my $short = substr $word, 0, $n;
            if (++$seen{$short} == 1) { $table{$short} = $word }
            else { delete $table{$short} }
        }
    }
    $table{$_} = $_ for @_;
    if (ref $to) { %$to = %table; return }
    return wantarray ? %table : \%table;
}
1;

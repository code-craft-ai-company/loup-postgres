# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Symbol;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = qw(gensym ungensym qualify qualify_to_ref);
our @EXPORT_OK = qw(delete_package geniosym);
my $count = 0;
sub gensym () { my $name = 'GEN' . $count++; my $ref = \*{"Symbol::$name"}; return $ref }
sub ungensym ($) { }
sub qualify ($;$) {
    my ($name, $pack) = @_;
    return $name if ref \$name eq 'GLOB' or ref $name or $name =~ /::|'/;
    $pack = caller unless defined $pack;
    $pack = 'main' if $name =~ /^(?:[^a-zA-Z_]|ENV$|INC$|ARGV|STDIN$|STDOUT$|STDERR$)/;
    return "${pack}::$name";
}
sub qualify_to_ref ($;$) { return \*{ qualify $_[0], @_ > 1 ? $_[1] : scalar caller } }
1;

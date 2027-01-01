# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package parent;
sub import {
    my ($self, @classes) = @_;
    my $target = caller;
    if (@classes and $classes[0] eq '-norequire') { shift @classes; }
    else {
        for my $class (@classes) {
            (my $file = "$class.pm") =~ s{::}{/}g;
            require $file;
        }
    }
    push @{"$target\::ISA"}, @classes;
}
1;

# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package base;
sub import {
    my ($self, @classes) = @_;
    my $target = caller;
    for my $class (@classes) {
        next if $target->isa($class);
        unless (%{"$class\::"}) {
            (my $file = "$class.pm") =~ s{::}{/}g;
            eval { require $file; 1 } or do {
                die $@ unless $@ =~ /^Can't locate \Q$file\E in \@INC/;
                require Carp;
                Carp::croak("Base class package \"$class\" is empty.\n    (Perhaps you need to 'use' the module which",
                    " defines that package first,\n    or make that module available in \@INC (\@INC contains: @INC).\n");
            };
        }
        push @{"$target\::ISA"}, $class;
    }
}
1;

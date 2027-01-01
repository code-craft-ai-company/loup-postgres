# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package IO::Handle;
sub new { my $class = shift; require Symbol; bless Symbol::gensym(), $class }
sub autoflush {
    my $old = select $_[0];
    my $was = $|;
    $| = @_ > 1 ? $_[1] : 1;
    select $old;
    return $was;
}
sub flush {
    my $old = select $_[0];
    my $was = $|;
    $| = 1;
    $| = $was;
    select $old;
    return '0 but true';
}
sub blocking { 1 }
sub print { my $self = shift; print $self @_ }
sub printf { my $self = shift; my $format = shift; printf $self $format, @_ }
sub say { my $self = shift; local $\ = "\n"; print $self @_ }
sub getline { my $self = shift; return scalar <$self> }
sub getlines { my $self = shift; return <$self> }
sub close { close $_[0] }
sub eof { eof $_[0] }
sub fileno { fileno $_[0] }
sub opened { defined fileno $_[0] }
sub binmode { @_ > 1 ? binmode $_[0], $_[1] : binmode $_[0] }
sub input_line_number { $. }
1;

# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package IO::File;
require IO::Handle;
our @ISA = ('IO::Handle');
sub new {
    my $class = shift;
    require Symbol;
    my $self = bless Symbol::gensym(), $class;
    if (@_) { $self->open(@_) or return undef }
    return $self;
}
sub open {
    my ($self, $file, $mode) = @_;
    return open $self, $file if !defined $mode;
    my %modes = (r => '<', w => '>', a => '>>', 'r+' => '+<', 'w+' => '+>', 'a+' => '+>>');
    return open $self, $modes{$mode} || $mode, $file;
}
sub seek { seek $_[0], $_[1], $_[2] }
sub tell { tell $_[0] }
1;

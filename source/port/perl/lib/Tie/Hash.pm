# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Tie::Hash;
sub new { my $class = shift; $class->TIEHASH(@_) }
sub TIEHASH {
    my $class = shift;
    return $class->new(@_) if $class->can('new') and $class->can('new') != \&Tie::Hash::new;
    die "$class doesn't define a TIEHASH method";
}
sub CLEAR {
    my $self = shift;
    my $key = $self->FIRSTKEY(@_);
    my @keys;
    while (defined $key) {
        push @keys, $key;
        $key = $self->NEXTKEY(@_, $key);
    }
    $self->DELETE(@_, $_) for @keys;
}
package Tie::StdHash;
our @ISA = ('Tie::Hash');
sub TIEHASH { bless {}, $_[0] }
sub STORE { $_[0]->{$_[1]} = $_[2] }
sub FETCH { $_[0]->{$_[1]} }
sub FIRSTKEY { my $a = scalar keys %{$_[0]}; each %{$_[0]} }
sub NEXTKEY { each %{$_[0]} }
sub EXISTS { exists $_[0]->{$_[1]} }
sub DELETE { delete $_[0]->{$_[1]} }
sub CLEAR { %{$_[0]} = () }
sub SCALAR { scalar %{$_[0]} }
package Tie::ExtraHash;
our @ISA = ('Tie::Hash');
sub TIEHASH { my $p = shift; bless [{}, @_], $p }
sub STORE { $_[0][0]{$_[1]} = $_[2] }
sub FETCH { $_[0][0]{$_[1]} }
sub FIRSTKEY { my $a = scalar keys %{$_[0][0]}; each %{$_[0][0]} }
sub NEXTKEY { each %{$_[0][0]} }
sub EXISTS { exists $_[0][0]->{$_[1]} }
sub DELETE { delete $_[0][0]->{$_[1]} }
sub CLEAR { %{$_[0][0]} = () }
1;

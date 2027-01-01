# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Tie::Scalar;
sub new { my $class = shift; $class->TIESCALAR(@_) }
package Tie::StdScalar;
our @ISA = ('Tie::Scalar');
sub TIESCALAR { my $class = shift; my $value = @_ ? shift : undef; bless \$value, $class }
sub FETCH { ${$_[0]} }
sub STORE { ${$_[0]} = $_[1] }
1;

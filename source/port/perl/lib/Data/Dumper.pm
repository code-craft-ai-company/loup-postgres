# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Data::Dumper;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = ('Dumper');
our @EXPORT_OK = ('DumperX');
our $VERSION = '2.188';
our $Indent = 2;
our $Terse = 0;
our $Useqq = 0;
our $Sortkeys = 0;
our $Maxdepth = 0;
our $Pad = '';
our $Varname = 'VAR';
our $Quotekeys = 1;
our $Pair = ' => ';
our $Trailingcomma = 0;
our $Deepcopy = 0;
our $Purity = 0;
our $Useperl = 0;
our $Deparse = 0;
our $Sparseseen = 0;
sub new {
    my ($class, $values, $names) = @_;
    die "Usage:  PACKAGE->new(ARRAYREF [, ARRAYREF])" unless defined $values and ref $values eq 'ARRAY';
    bless {
        values => $values, names => $names || [], Indent => $Indent, Terse => $Terse, Useqq => $Useqq, Pad => $Pad,
        Sortkeys => $Sortkeys, Maxdepth => $Maxdepth, Varname => $Varname, Quotekeys => $Quotekeys, Pair => $Pair,
        Trailingcomma => $Trailingcomma, Deepcopy => $Deepcopy, Purity => $Purity, Useperl => $Useperl, Deparse => 0,
        Sparseseen => 0,
    }, $class;
}
for my $name (qw(Indent Terse Useqq Pad Sortkeys Maxdepth Varname Quotekeys Pair Trailingcomma Deepcopy Purity Useperl
    Deparse Sparseseen)) {
    *{$name} = sub { my $self = shift; return $self->{$name} unless @_; $self->{$name} = shift; $self };
}
sub Values { my $self = shift; return @{$self->{values}} unless @_; $self->{values} = shift || []; $self }
sub Names { my $self = shift; return @{$self->{names}} unless @_; $self->{names} = shift || []; $self }
sub Reset { $_[0] }
sub Dump {
    my $self = shift;
    $self = $self->new(@_) unless ref $self;
    my @out;
    my $i = 0;
    for my $value (@{$self->{values}}) {
        my $name = $self->{names}[$i++];
        $name = '' unless defined $name;
        if ($name =~ /^\*(.*)/) {
            $name = ref $value eq 'ARRAY' ? "\@$1" : ref $value eq 'HASH' ? "%$1" : "\$$1";
        } elsif ($name eq '') {
            $name = "\$$self->{Varname}$i";
        } elsif ($name !~ /^\$/) {
            $name = "\$$name";
        }
        my $text = _dump($value, $name, @$self{qw(Indent Terse Useqq Sortkeys Maxdepth Quotekeys Pair Trailingcomma
            Useperl)});
        $text =~ s/^/$self->{Pad}/gm if length $self->{Pad};
        push @out, $text;
    }
    return wantarray ? @out : join '', @out;
}
sub Dumper { return Data::Dumper->Dump([@_]) }
sub DumperX { return Data::Dumper->Dump([@_]) }
1;

# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Tie::Array;
sub DESTROY { }
sub EXTEND { }
sub UNSHIFT { scalar shift->SPLICE(0, 0, @_) }
sub SHIFT { shift->SPLICE(0, 1) }
sub CLEAR { shift->STORESIZE(0) }
sub PUSH {
    my $self = shift;
    my $i = $self->FETCHSIZE;
    $self->STORE($i++, shift) while @_;
    $i;
}
sub POP {
    my $self = shift;
    my $last = $self->FETCHSIZE - 1;
    return if $last < 0;
    my $value = $self->FETCH($last);
    $self->STORESIZE($last);
    $value;
}
sub SPLICE {
    my $self = shift;
    my $size = $self->FETCHSIZE;
    my $from = @_ ? shift : 0;
    $from += $size if $from < 0;
    my $count = @_ ? shift : $size - $from;
    my @all = map { $self->FETCH($_) } 0 .. $size - 1;
    my @gone = splice @all, $from, $count, @_;
    $self->STORESIZE(scalar @all);
    $self->STORE($_, $all[$_]) for 0 .. $#all;
    return wantarray ? @gone : pop @gone;
}
package Tie::StdArray;
our @ISA = ('Tie::Array');
sub TIEARRAY { bless [], $_[0] }
sub FETCHSIZE { scalar @{$_[0]} }
sub STORESIZE { $#{$_[0]} = $_[1] - 1 }
sub STORE { $_[0]->[$_[1]] = $_[2] }
sub FETCH { $_[0]->[$_[1]] }
sub CLEAR { @{$_[0]} = () }
sub POP { pop @{$_[0]} }
sub PUSH { my $o = shift; push @$o, @_ }
sub SHIFT { shift @{$_[0]} }
sub UNSHIFT { my $o = shift; unshift @$o, @_ }
sub EXISTS { exists $_[0]->[$_[1]] }
sub DELETE { delete $_[0]->[$_[1]] }
1;

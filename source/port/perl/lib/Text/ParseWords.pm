# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Text::ParseWords;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = qw(shellwords quotewords nested_quotewords parse_line);
our @EXPORT_OK = qw(old_shellwords);
sub shellwords {
    my @lines = @_ ? @_ : $_;
    my @all;
    for my $line (@lines) {
        $line =~ s/^\s+//;
        my @words = parse_line('\s+', 0, $line);
        pop @words if @words and !defined $words[-1];
        return () unless @words || !length $line;
        push @all, @words;
    }
    return @all;
}
sub quotewords {
    my ($delim, $keep, @lines) = @_;
    my @all;
    for my $line (@lines) {
        my @words = parse_line($delim, $keep, $line);
        return () unless @words || !length $line;
        push @all, @words;
    }
    return @all;
}
sub nested_quotewords {
    my ($delim, $keep, @lines) = @_;
    my @all;
    for my $i (0 .. $#lines) {
        @{$all[$i]} = parse_line($delim, $keep, $lines[$i]);
        return () unless @{$all[$i]} || !length $lines[$i];
    }
    return @all;
}
sub parse_line {
    my ($delim, $keep, $line) = @_;
    my ($word, @pieces);
    while (length $line) {
        if ($line =~ s/^"((?:[^"\\]|\\.)*)"//s) {
            my $t = $1;
            if ($keep) { $t = "\"$t\"" } else { $t =~ s/\\(.)/$1/sg }
            $word = defined $word ? $word . $t : $t;
        } elsif ($line =~ s/^'((?:[^'\\]|\\.)*)'//s) {
            my $t = $1;
            if ($keep) { $t = "'$t'" }
            $word = defined $word ? $word . $t : $t;
        } elsif ($line =~ /^["']/) {
            return ();
        } elsif ($line =~ s/^($delim)//s) {
            push @pieces, $word;
            push @pieces, $1 if $keep eq 'delimiters';
            undef $word;
            push @pieces, $word unless length $line;
        } else {
            $line =~ s/^(\\.|.)//s;
            my $t = $1;
            $t =~ s/^\\(.)/$1/s unless $keep;
            $word = defined $word ? $word . $t : $t;
        }
        push @pieces, $word if !length $line and defined $word;
    }
    return @pieces;
}
1;

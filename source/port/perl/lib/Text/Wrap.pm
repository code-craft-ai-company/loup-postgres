# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package Text::Wrap;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = qw(wrap fill);
our @EXPORT_OK = qw($columns $break $huge);
our ($columns, $break, $huge, $separator) = (76, '(?=\s)(?:\r\n|\s)', 'wrap', "\n");
sub wrap {
    my ($first, $next, @text) = @_;
    my $text = join ' ', map { my $t = $_; $t =~ s/\s+\z//; $t } @text;
    my $tail = @text && $text[-1] =~ /\n\z/ ? "\n" : '';
    my @lines;
    my $lead = $first;
    while (length $text) {
        my $room = $columns - length($lead) - 1;
        $room = 1 if $room < 1;
        if ($text =~ s/^([^\n]{0,$room})(?:$break|\n+|\z)//) { push @lines, $lead . $1 }
        elsif ($text =~ s/^([^\n]{$room})//) { push @lines, $lead . $1 }
        else { push @lines, $lead . $text; last }
        $lead = $next;
        $text =~ s/^[ \t]+//;
    }
    return join($separator, @lines) . $tail;
}
sub fill {
    my ($first, $next, @text) = @_;
    my @paras;
    for my $p (split /\n\s+/, join "\n", @text) {
        $p =~ s/\s+/ /g;
        push @paras, wrap($first, $next, $p);
    }
    return join $first eq $next ? "\n\n" : "\n", @paras;
}
1;

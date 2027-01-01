# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package File::Basename;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = qw(fileparse fileparse_set_fstype basename dirname);
sub fileparse {
    my ($full, @suffixes) = @_;
    my ($dir, $name) = $full =~ m{^(.*/)?(.*)}s;
    $dir = './' unless defined $dir and length $dir;
    my $tail = '';
    for my $s (@suffixes) {
        my $pattern = ref $s ? qr/($s)$/s : qr/($s)$/s;
        if ($name =~ s/$pattern//s) { $tail = $1 . $tail }
    }
    return wantarray ? ($name, $dir, $tail) : $name;
}
sub basename {
    my ($path, @suffixes) = @_;
    $path =~ s{(.)/+\z}{$1}s;
    my ($name, $dir, $tail) = fileparse($path, map { "\Q$_\E" } @suffixes);
    $name = $tail if length $tail and !length $name;
    $name = $dir unless length $name;
    return $name;
}
sub dirname {
    my ($path) = @_;
    my ($name, $dir) = fileparse($path);
    $dir =~ s{(.)/+\z}{$1}s;
    if (!length $name) {
        ($name, $dir) = fileparse($dir);
        $dir =~ s{(.)/+\z}{$1}s;
    }
    return $dir;
}
1;

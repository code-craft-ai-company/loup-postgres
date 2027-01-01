# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package File::Spec;
sub canonpath {
    my ($self, $path) = @_;
    return unless defined $path;
    $path =~ s{/{2,}}{/}g;
    $path =~ s{(?:/\.)+(?:/|\z)}{/}g;
    $path =~ s{^(?:\./)+}{}s unless $path eq './';
    $path =~ s{^/(?:\.\./)*\.\.\z}{/};
    $path =~ s{^/(?:\.\./)+}{/};
    $path =~ s{/\z}{} unless $path eq '/';
    return $path;
}
sub catdir { my $self = shift; $self->canonpath(join '/', @_, '') }
sub catfile {
    my $self = shift;
    my $file = $self->canonpath(pop @_);
    return $file unless @_;
    my $dir = $self->catdir(@_);
    $dir .= '/' unless substr($dir, -1) eq '/';
    return $dir . $file;
}
sub curdir { '.' }
sub updir { '..' }
sub rootdir { '/' }
sub devnull { '/dev/null' }
sub tmpdir { '/tmp' }
sub file_name_is_absolute { $_[1] =~ m{^/}s }
sub splitdir { split m{/}, $_[1], -1 }
sub splitpath {
    my ($self, $path, $nofile) = @_;
    return ('', $path, '') if $nofile;
    my ($dir, $file) = $path =~ m{^((?:.*/(?:\.\.?\z)?)?)([^/]*)}s;
    return ('', $dir, $file);
}
sub catpath { my ($self, $volume, $dir, $file) = @_; $dir ne '' && $file ne '' && $dir !~ m{/\z} ? "$dir/$file" : $dir . $file }
package File::Spec::Functions;
require Exporter;
our @ISA = ('Exporter');
our @EXPORT = qw(canonpath curdir rootdir updir file_name_is_absolute catdir catfile);
our @EXPORT_OK = qw(devnull tmpdir splitpath splitdir catpath);
for my $name (@EXPORT, @EXPORT_OK) { *{$name} = sub { File::Spec->$name(@_) } }
1;

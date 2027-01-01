# Of PL/Perl's interpreter, written from the module's documentation. tools/perl/gen_modtexts.py puts it into
# source/port/perl/perl_modtexts.loup.
package English;
sub import {
    my $to = caller;
    my %names = (ARG => '_', EVAL_ERROR => '@', OS_ERROR => '!', ERRNO => '!', PROGRAM_NAME => '0', PROCESS_ID => '$',
        PID => '$', INPUT_RECORD_SEPARATOR => '/', RS => '/', OUTPUT_FIELD_SEPARATOR => ',', OFS => ',',
        OUTPUT_RECORD_SEPARATOR => '\\', ORS => '\\', LIST_SEPARATOR => '"', SUBSCRIPT_SEPARATOR => ';', SUBSEP => ';',
        INPUT_LINE_NUMBER => '.', NR => '.', BASETIME => '^T', OSNAME => '^O', PERL_VERSION => '^V');
    *{"$to\::$_"} = *{"main::$names{$_}"} for keys %names;
}
1;

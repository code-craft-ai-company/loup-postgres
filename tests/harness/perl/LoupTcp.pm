# Loaded before an upstream TAP test (perl -MLoupTcp): its clusters listen on TCP, as on Windows, because the Loup
# server has no Unix-domain sockets yet.
package LoupTcp;
use strict;
use warnings;
use PostgreSQL::Test::Utils;

$PostgreSQL::Test::Utils::use_unix_sockets = 0;

1;

#!/bin/bash
# Option and error cases of pg_createsubscriber and pg_rewind against upstream's programs. As an unprivileged user:
#   tests/native/standby_tools.sh UPSTREAM_BINDIR BINDIR [WORKDIR [BACKUP_DIR [PORT1 PORT2]]]
# BINDIR also needs postgres, pg_ctl and pg_resetwal. BACKUP_DIR is a plain base backup of a reference cluster, PORT1 and
# PORT2 are running reference servers (without them those cases only compare connection errors).
R=$1; M=$2; W0=${3:-/tmp/standby_tools}; B=${4:-/nonexistent}; P1=${5:-1}; P2=${6:-1}
mkdir -p "$W0" && cd "$W0" || exit 1
D=$W0/ndir; rm -rf "$D"; mkdir "$D"; echo 18 > $D/PG_VERSION
n=0; bad=0
t() { n=$((n+1)); local p=$1; shift
  a=$($R/$p "$@" 2>&1 </dev/null; echo "rc $?"); b=$($M/$p "$@" 2>&1 </dev/null; echo "rc $?")
  a=${a//$R/BIN}; b=${b//$M/BIN}
  if [ "$a" != "$b" ]; then bad=$((bad+1)); echo "=== $p $*"; diff <(echo "$a") <(echo "$b"); fi; }
C=pg_createsubscriber
t $C; t $C x; t $C -Z; t $C --foo; t $C -D; t $C -D $D; t $C -D $D x; t $C -a -d a -D $D -P x; t $C -a --publication p; t $C -a --subscription p
t $C -a --replication-slot p; t $C -d a -d a; t $C --replication-slot a --replication-slot a; t $C --subscription a --subscription a
t $C --clean a --clean a; t $C -D $D -P "foo"; t $C -D $D -P "host=/tmp" ; t $C -v -D $D -P "host=/tmp port=1"
t $C -v -D $D -P "host=/tmp port=1 dbname='a b'" --publication x --publication y; t $C -D $D -d a -P "host=/tmp" --subscription x --subscription y
t $C -D $D -d a -P "host=/tmp" --replication-slot x --replication-slot y; t $C -D $D -d a -P "host=/tmp" --clean foo; t $C -D $D -d a -P "host=/tmp" --clean Publications
t $C -v -D /nonex -d a -P "host=/tmp"; t $C -v -v -n -D $D -d a -P "host=/tmp"; t $C -v -v -n -D $B -d a -d 'b c' -T --subscription x --subscription y -U me -s /tmp/ -p 77 -P "host=/tmp port=1 application_name='q\\'r'"
t $C -a -D $B -P "host=/tmp port=1"; t $C -a -D $B -P "host=/tmp port=1 dbname=z"
t $C -v -v -n -D $B -d postgres -P "host=127.0.0.1 port=$P1"
t $C -v -v -n -D $B -d postgres -P "host=127.0.0.1 port=$P2"
t $C -l /nonex/a -D $D -d a -P "host=/tmp"
W=pg_rewind
t $W; t $W x; t $W -Z; t $W -D; t $W -D $D; t $W --source-pgdata=x --source-server=y; t $W --source-pgdata=x; t $W -D $D --source-pgdata=x -R; t $W -D $D --source-pgdata=x y
t $W -D /nonex --source-pgdata=x; t $W -D $D --source-pgdata=x; t $W -D $D --source-pgdata=x -n -P; t $W -D $D --source-server="host=/tmp port=1"; t $W -D $D --source-server="foo"
t $W -D $D --source-server="host=127.0.0.1 port=$P1 dbname=postgres" -P -n; t $W -D $D --source-server=x --sync-method=zz; t $W -D $D -c --source-pgdata=x; t $W -D $D --debug --source-pgdata=x
mkdir -p $D/global; head -c 100 /dev/zero > $D/global/pg_control; t $W -D $D --source-pgdata=$D; head -c 8192 /dev/zero > $D/global/pg_control; t $W -D $D --source-pgdata=$D
cp $B/global/pg_control $D/global/ 2>/dev/null; t $W -D $D --source-pgdata=$D --no-ensure-shutdown; t $W -D $D --source-pgdata=/nonex --no-ensure-shutdown
printf X | dd of=$D/global/pg_control bs=1 seek=10 conv=notrunc 2>/dev/null; t $W -D $D --source-pgdata=$D
echo "$n cases, $bad differ"

# Node support: gen_node_support.py and the Loup node representation

Upstream generates its node support with `src/backend/nodes/gen_node_support.pl`. The script reads
the node headers (`nodes/*.h`, `utils/rel.h`, ...) and writes `nodetags.h` and the copy, equal, out, read and
queryjumble `*.funcs.c` / `*.switch.c` files. Here, `gen_node_support.py` reads the same headers and writes Loup.

| file | what |
| --- | --- |
| `node_model.py` | The port of gen_node_support.pl's header parser and bookkeeping (node types, fields, `pg_node_attr`s, abstract / nodetag_only / no_copy / ... sets). `NodeModel.c_outputs()` reproduces all 11 C outputs. |
| `gen_node_support.py` | Writes `source/backend/nodes/generated/*.loup` from the model. `--verify` compares the C outputs byte for byte with the reference build (`third_party/pg-ref-build/src/backend/nodes/`). `--check` fails if the committed Loup files are stale. `--c-outputs DIR` writes the C files. |
| `capture_corpus.py` | Captures node trees from a running reference server, for `tests/unit/nodes/data/`. |
| `corpus_objects.sql`, `corpus_statements.sql` | Objects and statements whose trees the corpus captures. |
| `roundtrip/` | A native program that round-trips a corpus file (all of it; the unit tests take the small trees). |

```
python3 -I tools/nodes/gen_node_support.py            # regenerate source/backend/nodes/generated/
python3 -I tools/nodes/gen_node_support.py --check    # committed files up to date?
python3 -I tools/nodes/gen_node_support.py --verify   # the 11 C outputs byte-identical to the reference build?
```

## Upstream to here

| upstream | here |
| --- | --- |
| `nodes/nodetags.h` (generated) | `source/backend/nodes/generated/nodetags.loup`: `T_<Name>` constants with the same numbers, plus `T_Invalid = 0` and `T_MAX_TAG` |
| node structs of `nodes/primnodes.h`, `parsenodes.h`, `pathnodes.h`, `plannodes.h`, `value.h`, `extensible.h`, `utils/rel.h` | one class per struct in `generated/primnodes.loup`, `parsenodes.loup`, ... (same module split as the headers) |
| enums those headers use | `generated/node_enums.loup` (int constants with upstream's values) |
| `copyfuncs.funcs.c` / `equalfuncs.funcs.c` / `outfuncs.funcs.c` / `readfuncs.funcs.c` | each class's generated `walk` method, driven by the walkers below |
| `*.switch.c`, `makeNode()` | `generated/nodefactory.loup`: `makeNodeOfTag`, `nodeTagName`, `nodeTagOfLabel`, `nodeSupport` |
| `nodes/nodes.h`, `pg_list.h`, `bitmapset.h` | `source/backend/nodes/nodes.loup` (`Node`, `NodeList`, `Bitmapset`, `QualCost`, `NodeWalker`), `list.loup`, `bitmapset.loup` |
| `value.c` | `value.loup` (`makeInteger`, `makeFloat`, `makeBoolean`, `makeString`, `makeBitString`) |
| `outfuncs.c` | `outfuncs.loup`: `OutWalker`, `nodeToString`, `nodeToStringWithLocations`, `outToken`, `outChar`, `outDouble`, `outDatum`, `bmsToString`, the custom writers (Const, BoolExpr, A_Expr, A_Const, RangeTblEntry, ForeignKeyOptInfo, EquivalenceClass, ExtensibleNode) |
| `read.c` + `readfuncs.c` | `readfuncs.loup`: `ReadWalker` (pg_strtok, debackslash, nodeTokenType, nodeRead, parseNodeString, readDatum, the custom readers), `stringToNode`, `stringToNodeWithLocations`. They are one module because nodeRead and parseNodeString call each other. |
| `copyfuncs.c` | `copyfuncs.loup`: `CopyWalker`, `copyObject` (custom: Const, A_Const, List, Bitmapset, ExtensibleNode) |
| `equalfuncs.c` | `equalfuncs.loup`: `EqualWalker`, `equal` (custom: Const, A_Const, List, Bitmapset, ExtensibleNode) |
| `common/d2s.c` (outDouble) | `source/common/d2s.loup` (from main's E09.2 Ryu port) |
| `queryjumblefuncs.c` (generated part) | `queryjumble_fields.loup`: the fields `nodes/queryjumble.loup` hashes |

Not generated: node support for the types the headers mark `nodetag_only` or `no_copy_equal`/`no_read` (they have tags and classes but no walker
support, as upstream).

## Representation

- Every node is an instance of a class derived from `Node`. Its `tag` is its NodeTag. A NULL pointer is
  `None` in a `Node?`.
- A struct whose first field embeds its supertype (`Expr xpr`, `Plan plan`, `Scan scan`, `Path path`, `JoinPath
  jpath`, ...) extends that supertype's class, so it inherits the supertype's fields. Abstract supertypes
  (`Expr`, `Plan`, `Scan`, `Join`, `Path`, ...) are abstract classes. Fields keep upstream's names. A name that
  is a Loup reserved word gets a trailing `_`: `type_`, `func_`, `unique_`, `override_`, `constructor_`. So
  does a field that would hide an inherited one (`CreateForeignTableStmt.options_`). The text format still
  uses upstream's labels, including the dotted ones of embedded supertypes (`:scan.plan.startup_cost`).
- Field types:

  | C | Loup | default |
  | --- | --- | --- |
  | `int`, `int16`, `int32`, `Oid`, `Index`, `AttrNumber`, the other integer typedefs, enums | `int` | `0` |
  | `uint64`, `AclMode` | `int` (the same 64 bits; negative for >= 2^63, printed unsigned) | `0` |
  | `bool` | `bool` | `false` |
  | `char` | `int` (the byte) | `0` |
  | `double`, `Cost`, `Cardinality`, `Selectivity` | `float` | `0.0` |
  | `QualCost` | struct `QualCost {startup, per_tuple}` | |
  | `char *` | `string?` | `None` |
  | `List *` (also IntList / OidList / XidList) | `NodeList?`. NIL is `None`; `elems: list[Node?]` or `ints: list[int]` by tag | `None` |
  | `Bitmapset *`, `Relids` | `Bitmapset?`. The empty set is `None`; `members` ascending | `None` |
  | any other node pointer | `Node?` | `None` |
  | scalar array (`AttrNumber *`, `Oid *`, `bool *`, inline `[INDEX_MAX_KEYS]`) | `list[int]?` / `list[bool]?` with the C length taken from the size field | `None` |
  | node pointer array (`struct EquivalenceClass *eclass[...]`) | `list[Node?]?` | `None` |
  | `Datum` (Const.constvalue) | `list[int]`: the datum's memory image as unsigned bytes (8 for a by-value type, `constlen` or the varlena's length otherwise), as `outDatum` / `readDatum` see it | `[]` |
  | `const struct CustomScanMethods *` etc. | `string?` (the methods' name, which is what the text format holds) | `None` |
  | anything else (back pointers such as `RelOptInfo *parent` that are never written) | `Any?`, not walked | `None` |

- `walk(edits w: NodeWalker)` hands each field, in upstream's order, to the walker method for its type
  (`intF`, `locF`, `boolF`, `charF`, `floatF`, `qualCostF`, `strF`, `listF`, `nodeF`, `bmsF`, `intArrF`,
  `boolArrF`, `nodeArrF`) with its label and flags. It stores what the method returns. The flags carry the
  field's `pg_node_attr`s: `WF_EQ_IGNORE` (equal_ignore, and every CoercionForm), `WF_EQ_IF_ZERO`,
  `WF_EQ_SCALAR`, `WF_COPY_SCALAR`, `WF_COPY_NIL`, `WF_READ_AS_ZERO`, `WF_RW_IGNORE`, `WF_U64` and
  `WF_INLINE`. OutWalker appends ` :label value`. ReadWalker reads the label and value back. CopyWalker walks
  the source and replays the copied values into `makeNodeOfTag(tag)`. EqualWalker collects one node's values
  and compares them while walking the other. One generated method per node instead of four keeps the native
  build smaller: in the prototype, 4 functions per node peaked at 1.15 GB, 1 function at 907 MB, against a
  751 MB empty build.
- Behaviour kept from upstream: `ParseLoc` fields are written as -1 and read as -1, except through the
  `WithLocations` pair. Copying a zero-length `COPY_POINTER_FIELD` array gives NULL, so the copy prints `<>`
  where the original printed `()`. `equal` on a node type without equal support (PlannedStmt, ...) raises
  "unrecognized node type". Errors carry upstream's message, SQLSTATE, file, line and routine. The scalar-array
  errors report `readIntCols` for every integer array, where upstream also has `readAttrNumberCols` and
  `readOidCols`.

## The corpus (tests/unit/nodes/data/)

Reference cluster: `third_party/pg-ref/bin`. A private cluster is started on 127.0.0.1:55070 with no Unix
socket and is stopped when done:

```
initdb -D tests/harness/tmp_check/noderef --no-locale -E UTF8 -A trust
# postgresql.conf: listen_addresses='127.0.0.1', port=55070, unix_socket_directories=''
pg_ctl -D tests/harness/tmp_check/noderef -w start
psql -h 127.0.0.1 -p 55070 -d postgres -f tools/nodes/corpus_objects.sql
createdb regr; in tests/upstream/src/test/regress: psql -d regr -f sql/<t>.sql for test_setup create_function_c
  create_view with window sqljson sqljson_queryfuncs sqljson_jsontable merge create_function_sql triggers rules
  collate domain generated_stored generated_virtual inherit returning updatable_views xml json jsonb arrays
  rowtypes case subselect aggregates groupingsets create_index create_table alter_table polymorphism rangefuncs
  plpgsql publication   (-v abs_srcdir=$PWD -v abs_builddir=$PWD -v libdir=<pg-ref-build>/src/test/regress)
python3 -I tools/nodes/capture_corpus.py --db postgres --db regr -o tests/unit/nodes/data/catalog_trees.txt
# then: logging_collector=on, log_destination='jsonlog', debug_pretty_print=off; restart
psql -d postgres -f tools/nodes/corpus_statements.sql   (it sets debug_print_parse/rewritten/plan)
PGOPTIONS="-c debug_print_plan=on -c debug_print_parse=on" psql -d regr -f sql/<t>.sql for join aggregates
  window subselect partition_prune select_parallel tidscan memoize incremental_sort
python3 -I tools/nodes/capture_corpus.py --log 'tests/harness/tmp_check/noderef/log/*.json' \
    -o tests/unit/nodes/data/logged_trees.txt
pg_ctl -D tests/harness/tmp_check/noderef -w stop
```

- `catalog_trees.txt`: every distinct pg_node_tree value of 16 catalog columns. That is 492 trees, 4.08 MB, 66
  node types. The columns are pg_rewrite ev_action/ev_qual, pg_proc proargdefaults/prosqlbody, pg_attrdef
  adbin, pg_constraint conbin, pg_index indexprs/indpred, pg_class relpartbound, pg_partitioned_table
  partexprs, pg_statistic_ext stxexprs, pg_trigger tgqual, pg_policy polqual/polwithcheck,
  pg_publication_rel prqual and pg_type typdefaultbin.
- `logged_trees.txt`: parse, rewritten and plan trees from `debug_print_*`. The server logs
  `nodeToStringWithLocations` text wrapped by print.c's `format_node_dump`. The script undoes the wrapping and
  checks the result by redoing it; 24 logged trees could not be recovered and are skipped. Of the 6,079
  distinct trees left, 382 are kept: the smallest ones that together show every node type, field name, float
  shape and bitmapset of the log. That is 3.32 MB and 182 node types, including PlannedStmt and the plan nodes.
- `float8_out.txt`: 1,963 float8 values as the reference prints them, for outDouble.

## Loup 1.36.0 issues met here

- A class named `List` (also `Array`, `Dict`, `Tuple`, `Map`) is miscompiled natively, so upstream's List is
  `NodeList`. Repro: status/loup-asks/native-class-named-list.md.
- A cast used directly as a stored value is not retained natively (status/loup-asks/native-downcast-not-retained.md,
  on main). Every `x as T` in the node code is bound to a `let` first.
- `byteLength()` on a match-bound Option string does not lower natively
  (status/loup-asks/native-unlowered-list-string-methods.md, on main). `outToken` passes the string to a
  helper that takes a plain string.
- `loup build` keeps a stale binary when only modules outside the package directory changed
  (status/loup-asks/build-cache-external-imports.md). Delete `.temp/` and `*.loupbuild.fp` before rebuilding
  `roundtrip/`.

Running `roundtrip/` (from a copy of the directory outside the repository, or delete its build output afterwards):

```
cd <copy of tools/nodes/roundtrip> && LOUPPATH=<repo>/source loup build --runtime libos -o roundtrip
./roundtrip <repo>/tests/unit/nodes/data/catalog_trees.txt
```

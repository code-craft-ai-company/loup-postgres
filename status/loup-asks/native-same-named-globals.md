# Two module globals of one name (fixed in both compilers, 2027-01-01, commit 951383ff8d of Loup)

Two modules each had a `var ACTIVE: list[C] = [];`. The merge renames both (`__qg<N>_ACTIVE`), but most of the lowering
looked a global's type up by the name in the source and found nothing. loup-llvm then counted every pushed object
twice (each statement of the server left its snapshot behind, 355 bytes); Stage0 refused the program (`pop` "on a managed
receiver"). Loup's test: `tests/programs/lang/colliding_global_lists.d`.

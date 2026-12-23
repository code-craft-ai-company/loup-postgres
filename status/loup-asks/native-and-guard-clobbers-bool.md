# Native: `if (res and (a or b)) { res = f(); }` leaves `res` wrong when the guard is false

Found 2026-12-13 on Loup Lite 1.36.1, `loup build --runtime libos` (wave 14e). Interpreted is correct. Looks
like the family of native-and-guard-clobbers-var.md (a local assigned only inside an `and`-guarded branch
changes value though the branch does not run). Not reduced further: each native build takes 1-2.5 hours.

Cause and fix (2026-12-23): see native-and-guard-clobbers-var.md.

## Symptom

`evalIsJson` (source/backend/executor/execExprJson.loup, ExecEvalJsonIsPredicate), as it was on main:

```
var res = false;
if (exprtype == TEXTOID or exprtype == JSONOID) {
    let js = datumText(st.regref[r]);
    if (itemType == JS_TYPE_ANY) {
        res = true;
    } else {
        let tok = json_get_first_token(js);
        if (tok == JSON_TOKEN_OBJECT_START) {
            res = itemType == JS_TYPE_OBJECT;
        } else if (tok == JSON_TOKEN_ARRAY_START) {
            res = itemType == JS_TYPE_ARRAY;
        } else if (...) {
            res = itemType == JS_TYPE_SCALAR;
        }
    }
    if (res and (uniqueKeys or exprtype == TEXTOID)) { res = json_validate(js, uniqueKeys, false); }
} else if (exprtype == JSONBOID) { ... }
...
if (res) { st.regs[r] = 1; } else { st.regs[r] = 0; }
```

For json-typed input (`exprtype == JSONOID`, so the guard's second operand is false unless WITH UNIQUE KEYS) the
native server answered `x IS JSON` / `x IS JSON VALUE` false for most values and `x IS NOT JSON` true, while
text and jsonb input and `WITH UNIQUE KEYS` (guard true) were right. `loup test` of the same function, and the
raw parse tree (item_type, unique_keys), were correct.

## Workaround in the tree

The decision moved into helpers that return it (`isJsonText`, `isJsonJsonb`), and the step stores an `int`
set once: `var res = 0; if (isJsonText(...)) { res = 1; }`. Native results now match 19.0
(tests/compat/wire/json-records.cases, the IS JSON line).

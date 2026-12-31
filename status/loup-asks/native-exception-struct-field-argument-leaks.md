# Natively one `f(e.edata.message)` keeps every thrown exception of that class for good

Found on the libOS lane of loup's `main` (1.36.3). An exception class with a struct field, as the server's
`PgError { edata: ErrorData }`:

    class PgE : Exception { pub let edata: ED; pub func constructor(edata: ED) { super(edata.message); self.edata = edata; } }

    func a(n: int): int { try { return bad(n); } catch (PgE as e) { return e.edata.message.length(); } }   # frees
    func b(n: int): int { try { return bad(n); } catch (PgE as e) { return slen(e.edata.message); } }      # does not

With `b` in the program (called or not) neither function frees what it caught: the exception and its struct, about 900
bytes for each error of the server. The same for `let m = e.edata.message;` followed by a use of `m`. All of these are
fine: `let d = e.edata; f(d, d.context)`, `"a" + e.edata.message`, `e.edata.message.endsWith("x")`, `c = e.edata.context`,
`return e.edata.context`, and a string field of the exception itself (`f(e.message)`).

What the compiler could do: a string read out of a value block and lent to a call is counted for the call
(`vb_str_read_consumed` in loup-llvm accepts only runtime calls as a use), or the refusal stays with the function it is in.

The struct itself as a method's argument is the same case: `self.show(e.edata)` keeps the error, `let ed = e.edata;
self.show(ed)` does not. So is a field read straight off a call that answers the struct (`let x = make().edata`).

Here `tools/lint/edata_fields.py` finds such places.

# `Option[bytes]` from a call, rendered

    match (opt(s)) { Some(b) => { n = n + b.toString().length(); } None => {} }

keeps the list of `b` (also through `let r = opt(s); match (r)`); with `b.length()` it is freed. Both compilers.

#!/usr/bin/env python3
"""Generate the LALR(1) parse tables of the SQL grammar (upstream src/backend/parser/gram.y).

The tables the Loup parser runs are bison's own: the packed yy* arrays of the yacc.c parser that the
vendored bison 3.8.2 generates from the upstream gram.y (the reference server's gram.c is the same
file, see --ref-gram-c). They are taken rather than recomputed because the parser must behave exactly
as upstream's, including when it reads a lookahead token (states with only a default reduction do
not) and which token a syntax error blames, and the packed arrays are exactly what upstream's yyparse
executes. Before emitting them the generator proves them, three ways:

  1. its own LALR(1) construction (tools/gram/lalr.py over tools/gram/gramreader.py, independent of
     bison) gives the same automaton as bison's XML report: same symbols, rules, states (closures, in
     the same order), transitions, LALR(1) lookaheads as resolved into actions, precedence and
     associativity resolutions, default reductions and need-a-lookahead flags;
  2. the packed yy* arrays decode, state by state and goto by goto, to that same automaton;
  3. rule lengths, left-hand sides, source lines and token codes agree across all three.

Output (committed; regenerate after an upstream bump):
  source/backend/parser/gram_tables.loup

Usage:  python3 -I tools/gram/gen_gram_tables.py [--check] [--bison-out DIR] [--ref-gram-c FILE]
        python3 -I tools/gram/gen_gram_tables.py --list-rules FILE   (rule number, gram.y line, rule, action)
--check regenerates into memory and fails if the committed file differs.
"""
import argparse
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bisontables as bt  # noqa: E402
import gramreader  # noqa: E402
import lalr  # noqa: E402

ROOT = bt.ROOT
OUT = os.path.join(ROOT, "source", "backend", "parser", "gram_tables.loup")

# Base-92 digits: the printable ASCII characters '#' (35) .. '~' (126); '\\' is escaped in the literal.
BASE = 92
DIGIT0 = 35

# Rules the driver names (statement splitting, parse modes): constant name -> rule text.
NAMED_RULES = {
    "RULE_PARSE_TOPLEVEL_STMTMULTI": "parse_toplevel: stmtmulti",
    "RULE_PARSE_TOPLEVEL_TYPE_NAME": "parse_toplevel: MODE_TYPE_NAME Typename",
    "RULE_PARSE_TOPLEVEL_PLPGSQL_EXPR": "parse_toplevel: MODE_PLPGSQL_EXPR PLpgSQL_Expr",
    "RULE_PARSE_TOPLEVEL_PLPGSQL_ASSIGN1": "parse_toplevel: MODE_PLPGSQL_ASSIGN1 PLAssignStmt",
    "RULE_PARSE_TOPLEVEL_PLPGSQL_ASSIGN2": "parse_toplevel: MODE_PLPGSQL_ASSIGN2 PLAssignStmt",
    "RULE_PARSE_TOPLEVEL_PLPGSQL_ASSIGN3": "parse_toplevel: MODE_PLPGSQL_ASSIGN3 PLAssignStmt",
    "RULE_STMTMULTI_APPEND": "stmtmulti: stmtmulti ';' toplevel_stmt",
    "RULE_STMTMULTI_FIRST": "stmtmulti: toplevel_stmt",
    "RULE_STMT_EMPTY": "stmt: %empty",
}


def verify(g, auto, x, c, log):
    """Cross-check own automaton, XML report and packed C tables. Returns a list of problems."""
    problems = []
    nt = len(g.terminals)
    # Symbols.
    for s in g.symbols:
        if s.number == 2:
            continue        # $undefined: bison's report does not list it
        if x.symbol_names.get(s.number) != s.name:
            problems.append("symbol %d: gram.y %s, bison %s" % (s.number, s.name, x.symbol_names.get(s.number)))
        if s.terminal and s.number > 2:
            num, code, prec, assoc = x.terminals[s.name]
            if code != s.code or c.yytranslate[s.code] != s.number or prec != s.prec or (assoc or None) != s.assoc:
                problems.append("terminal %s: code/prec/assoc differ" % s.name)
    if (c.YYNTOKENS, c.YYNNTS, c.YYNRULES, c.YYNSTATES) != (nt, len(g.nonterminals), len(g.rules), auto.nstates):
        problems.append("table sizes differ")
    # Rules.
    for r in g.rules:
        lhs, rhs = x.rules[r.number]
        if lhs != r.lhs.name or rhs != [s.name for s in r.rhs]:
            problems.append("rule %d: %s vs %s: %s" % (r.number, gramreader.rule_text(r), lhs, rhs))
        if c.yyr1[r.number + 1] != r.lhs.number or c.yyr2[r.number + 1] != len(r.rhs):
            problems.append("rule %d: yyr1/yyr2 differ" % r.number)
        if r.number > 0 and c.yyrline[r.number + 1] != r.line:
            problems.append("rule %d: yyrline %d, gram.y line %d" % (r.number, c.yyrline[r.number + 1], r.line))
    # States.
    if len(x.states) != auto.nstates:
        problems.append("state count: own %d, bison %d" % (auto.nstates, len(x.states)))
    if auto.final != c.YYFINAL:
        problems.append("final state: own %d, bison %d" % (auto.final, c.YYFINAL))
    shifts = gotos = reds = errs = 0
    for k in range(min(len(x.states), auto.nstates)):
        st = x.states[k]
        mine = [(auto.item_rule[it], it - auto.rule_item[auto.item_rule[it]]) for it in auto.closure(auto.kernels[k])]
        if mine != st["kernel"]:
            problems.append("state %d: item sets differ" % k)
        row_o, def_o, need_o = auto.rows[k]
        row_x, def_x, need_x = x.logical(k)
        row_c, def_c, need_c = c.logical(k)
        full_o = bt.normalize(row_o, def_o, nt)
        if full_o != bt.normalize(row_x, def_x, nt) or need_o != need_x:
            problems.append("state %d: actions differ (own vs bison report)" % k)
        if full_o != bt.normalize(row_c, def_c, nt) or need_o != need_c:
            problems.append("state %d: actions differ (own vs packed tables)" % k)
        own_gotos = {sym: to for sym, to in auto.trans[k].items() if sym >= nt}
        if own_gotos != {x.number[n]: to for n, to in st["gotos"].items()}:
            problems.append("state %d: gotos differ (own vs bison report)" % k)
        for sym, to in own_gotos.items():
            if c.goto(k, sym) != to:
                problems.append("state %d: goto on %s differs in the packed tables" % (k, g.symbols[sym].name))
        shifts += sum(1 for a in row_o.values() if a[0] == "s")
        reds += sum(1 for a in row_o.values() if a[0] == "r")
        errs += sum(1 for a in row_o.values() if a[0] == "e")
        gotos += len(own_gotos)
    solved_x = sorted((k, r, x.number[sym], typ) for k, st in enumerate(x.states) for (r, sym, typ) in st["solved"])
    if sorted(auto.solved) != solved_x:
        problems.append("precedence resolutions differ")
    if auto.sr_conflicts or auto.rr_conflicts:
        problems.append("unresolved conflicts: %d S/R, %d R/R" % (auto.sr_conflicts, auto.rr_conflicts))
    if g.expect is not None and auto.sr_conflicts != g.expect:
        problems.append("%%expect %d but %d S/R conflicts" % (g.expect, auto.sr_conflicts))
    consistent = sum(1 for k in range(auto.nstates) if not auto.rows[k][2])
    log("automaton: %d states (%d without a lookahead), %d terminals, %d nonterminals, %d rules"
        % (auto.nstates, consistent, nt, len(g.nonterminals), len(g.rules)))
    log("  explicit actions: %d shifts, %d reductions, %d %%nonassoc errors; %d gotos; %d precedence resolutions"
        % (shifts, reds, errs, gotos, len(auto.solved)))
    return problems


def encode(values):
    lo = min(values)
    hi = max(values)
    width = 1
    while BASE ** width <= hi - lo:
        width += 1
    out = []
    for v in values:
        v -= lo
        digits = []
        for _ in range(width):
            digits.append(v % BASE)
            v //= BASE
        for d in reversed(digits):
            ch = chr(DIGIT0 + d)
            out.append("\\\\" if ch == "\\" else ch)
    return "".join(out), lo, width


def accessor(name, const, lo, width, doc, index_expr="i", param="i"):
    terms = []
    for k in range(width):
        mult = BASE ** (width - 1 - k)
        at = "p" if k == 0 else "p + %d" % k
        term = "(%s.byteAt(%s) - %d)" % (const, at, DIGIT0)
        terms.append(term if mult == 1 else "%s * %d" % (term, mult))
    body = " + ".join(terms)
    if lo:
        body += " %s %d" % ("+" if lo > 0 else "-", abs(lo))
    pos = index_expr if width == 1 else "(%s) * %d" % (index_expr, width)
    return ("## %s\npub func %s(%s: int): int {\n    let p = %s;\n    return %s;\n}\n"
            % (doc, name, param, pos, body))


def emit(g, c, x):
    nt = len(g.terminals)
    rules = g.rules
    nrules = len(rules)
    tables = [
        ("yypact", "YYPACT", c.yypact, "state", "state",
         "yypact[state]: base index into yytable/yycheck of the state's action row; YYPACT_NINF: the state "
         "performs its default reduction without reading a lookahead token."),
        ("yydefact", "YYDEFACT", c.yydefact, "state", "state",
         "yydefact[state]: bison's number (rule + 1) of the state's default reduction; 0: the default is an error."),
        ("yypgoto", "YYPGOTO", c.yypgoto, "nt", "nt",
         "yypgoto[nt]: base index into yytable/yycheck of nonterminal `nt`'s goto column (nt = symbol - YYNTOKENS)."),
        ("yydefgoto", "YYDEFGOTO", c.yydefgoto, "nt", "nt", "yydefgoto[nt]: the default goto state of nonterminal `nt`."),
        ("yytable", "YYTABLE", c.yytable, "i", "i",
         "yytable[i]: > 0 shift to that state; YYTABLE_NINF error; otherwise reduce by bison's rule -value (rule + 1)."),
        ("yycheck", "YYCHECK", c.yycheck, "i", "i", "yycheck[i]: the symbol (action rows) or state (goto columns) yytable[i] is for."),
        ("yytranslate", "YYTRANSLATE", c.yytranslate, "code", "code",
         "yytranslate[code]: the grammar symbol of token code `code` (0 .. YYMAXUTOK)."),
        ("yyr1", "YYR1", c.yyr1[1:], "rule", "rule", "The left-hand side symbol of `rule`."),
        ("yyr2", "YYR2", c.yyr2[1:], "rule", "rule", "The length of `rule`'s right-hand side."),
        ("yyrline", "YYRLINE", c.yyrline[1:], "rule", "rule", "The gram.y line of `rule` (0 for rule 0)."),
    ]
    rhs_start = []
    rhs = []
    for r in rules:
        rhs_start.append(len(rhs))
        rhs.extend(s.number for s in r.rhs)
    tables.append(("yyprhs", "YYPRHS", rhs_start, "rule", "rule", "Index into yyrhs of `rule`'s first right-hand side symbol."))
    tables.append(("yyrhs", "YYRHS", rhs, "i", "i", "The right-hand side symbols of all rules, rule after rule."))

    names = [s.name for s in g.symbols]
    assert all(" " not in n and '"' not in n and "\\" not in n for n in names)
    by_text = {gramreader.rule_text(r): r.number for r in rules}

    o = []
    o.append("@mode(host.dual)\n\n")
    o.append("# GENERATED by tools/gram/gen_gram_tables.py from PostgreSQL 19.0 src/backend/parser/gram.y. Do not edit;\n")
    o.append("# regenerate (and check with --check).\n")
    o.append("# Upstream: gram.c, the yacc.c parser bison %s generates from gram.y: its packed LALR(1) tables\n" % c.version)
    o.append("# (yypact, yydefact, yypgoto, yydefgoto, yytable, yycheck, yytranslate, yyr1, yyr2, yyrline), verified\n")
    o.append("# state by state against bison's automaton and against the generator's own LALR(1) construction.\n#\n")
    o.append("# Rule numbers are those of bison's report (gram.output): rule 0 is `$accept: parse_toplevel $end`,\n")
    o.append("# rule r is `case r + 1` of gram.c's yyreduce. Symbols: terminals 0 .. YYNTOKENS-1 (0 = $end),\n")
    o.append("# nonterminals YYNTOKENS .. YYNTOKENS+YYNNTS-1. Each table is one string of fixed-width base-%d numbers\n" % BASE)
    o.append("# (digits '#' .. '~'), read in place: nothing is decoded when the module loads.\n\n")
    for name in bt.CTables.DEFINES:
        o.append("pub const %s: int = %d;\n" % (name, c.d[name]))
    o.append("## bison's YYMAXDEPTH: the parser stack holds at most this many states (\"memory exhausted\").\n")
    o.append("pub const YYMAXDEPTH: int = 10000;\n\n")
    o.append("## Rules the parser driver names.\n")
    for const, text in NAMED_RULES.items():
        o.append("pub const %s: int = %d;  # %s\n" % (const, by_text[text], text))
    o.append("\n## The symbols' names (gram.y's spelling; `$end`, `error`, `$undefined` first), space-separated, by number.\n")
    o.append('pub const SYMBOL_NAMES: string = "%s";\n\n' % " ".join(names))
    for (fname, const, values, idx, param, doc) in tables:
        s, lo, width = encode(values)
        o.append("const %s: string = \"%s\";\n\n" % (const, s))
        o.append(accessor(fname, const, lo, width, doc, idx, param))
        o.append("\n")
    return "".join(o)


def list_rules(g, path):
    with open(path, "w", encoding="utf-8") as f:
        for r in g.rules:
            f.write("%d\tline %d\t%s\n" % (r.number, r.line, gramreader.rule_text(r)))
            if r.action:
                f.write("\t" + r.action.replace("\n", "\n\t") + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="fail if the committed output is stale")
    ap.add_argument("--gram-y", default=os.path.join(bt.third_party_dir(), "postgresql-19.0", "src", "backend",
                                                       "parser", "gram.y"))
    ap.add_argument("--bison-out", help="directory with bison's gram.c and gram.xml for --gram-y (default: run bison)")
    ap.add_argument("--ref-gram-c", default=os.path.join(bt.third_party_dir(), "pg-ref-build", "src", "backend",
                                                           "parser", "gram.c"),
                    help="the reference build's gram.c; its tables must equal the ones generated here")
    ap.add_argument("--list-rules", metavar="FILE", help="write every rule with its gram.y line and action, then exit")
    args = ap.parse_args()
    log = print
    t0 = time.time()
    g = gramreader.read_grammar(args.gram_y)
    if args.list_rules:
        list_rules(g, args.list_rules)
        return
    auto = lalr.Automaton(g)
    auto.build_lr0()
    auto.build_lalr()
    auto.build_actions()
    log("own LALR(1) construction: %.1fs" % (time.time() - t0))
    with tempfile.TemporaryDirectory() as tmp:
        if args.bison_out:
            gram_c = os.path.join(args.bison_out, "gram.c")
            gram_xml = os.path.join(args.bison_out, "gram.xml")
        else:
            gram_c, gram_xml = bt.run_bison(args.gram_y, tmp)
        c = bt.CTables(gram_c)
        x = bt.XmlReport(gram_xml)
    log("bison %s: tables and report read" % c.version)
    problems = verify(g, auto, x, c, log)
    if os.path.exists(args.ref_gram_c):
        ref = bt.CTables(args.ref_gram_c)
        if ref.a != c.a or ref.d != c.d:
            problems.append("the reference build's gram.c has different tables")
        else:
            log("reference build's gram.c: identical tables")
    else:
        log("reference build's gram.c not found: skipped")
    if problems:
        for p in problems[:50]:
            log("MISMATCH: " + p)
        sys.exit("gen_gram_tables: %d problems" % len(problems))
    log("verified: own automaton == bison's report == packed tables")
    text = emit(g, c, x)
    if args.check:
        with open(OUT, encoding="utf-8") as f:
            if f.read() != text:
                sys.exit("gen_gram_tables: %s is stale; regenerate" % os.path.relpath(OUT, ROOT))
        log("%s is up to date" % os.path.relpath(OUT, ROOT))
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    log("wrote %s (%d bytes)" % (os.path.relpath(OUT, ROOT), len(text)))


if __name__ == "__main__":
    main()

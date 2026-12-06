"""An LALR(1) parser generator following bison 3.8 (LR0.c, lalr.c, conflicts.c, tables.c action_row).

It is independent of bison and is used to cross-check bison's automaton for gram.y: same LR(0) states in
the same order, same LALR(1) lookaheads, same precedence/associativity resolution, same default
reductions (`%define lr.default-reduction most`).

  * States are created breadth first: a state's successors are made in increasing symbol number, a
    successor kernel is the parent's closure items (in item order) advanced over the symbol.
  * Lookaheads by DeRemer & Pennello (reads / includes / lookback, digraph over Tarjan SCCs). Only
    states that need them get them: two or more reductions, or a reduction beside a shift.
  * Shift/reduce conflicts are resolved by the precedence of the rule (its %prec or last terminal)
    against the lookahead token's; equal levels by the token's associativity (%left reduce, %right
    shift, %nonassoc explicit error). Unresolved conflicts are counted (gram.y has %expect 0).
  * Default reduction: in a consistent state its only reduction; otherwise the reduction on the most
    lookahead tokens after shifts and errors are placed (first such rule on ties).
"""


class Automaton:
    def __init__(self, g):
        self.g = g
        self.nt = len(g.terminals)
        self.nsym = len(g.symbols)
        # Items: ritem as bison lays it out: each rule's rhs symbol numbers followed by -1-rule.
        self.ritem = []
        self.rule_item = []
        for r in g.rules:
            self.rule_item.append(len(self.ritem))
            self.ritem.extend(s.number for s in r.rhs)
            self.ritem.append(-1 - r.number)
        self.item_rule = [0] * len(self.ritem)
        for r in g.rules:
            for k in range(len(r.rhs) + 1):
                self.item_rule[self.rule_item[r.number] + k] = r.number
        self.rules_of = [[] for _ in range(self.nsym)]
        for r in g.rules:
            self.rules_of[r.lhs.number].append(r.number)
        self._closure_items()

    def _closure_items(self):
        # For each nonterminal A, the rule-start items of every rule derivable leftmost from A (incl. A's).
        nt = self.nt
        first_nt = {}
        for A in range(nt, self.nsym):
            first_nt[A] = {self.ritem[self.rule_item[r]] for r in self.rules_of[A]
                           if self.ritem[self.rule_item[r]] >= nt}
        derives = {}
        for A in range(nt, self.nsym):
            seen = {A}
            stack = [A]
            while stack:
                B = stack.pop()
                for C in first_nt[B]:
                    if C not in seen:
                        seen.add(C)
                        stack.append(C)
            items = []
            for B in seen:
                items.extend(self.rule_item[r] for r in self.rules_of[B])
            derives[A] = sorted(items)
        self.derives_items = derives

    def closure(self, kernel):
        nt = self.nt
        extra = set()
        for it in kernel:
            s = self.ritem[it]
            if s >= nt:
                extra.update(self.derives_items[s])
        return sorted(set(kernel) | extra)

    def build_lr0(self):
        nt = self.nt
        self.kernels = [(self.rule_item[0],)]
        index = {self.kernels[0]: 0}
        self.trans = []         # per state: {symbol: state}
        self.reds = []          # per state: [rule] in rule order
        k = 0
        while k < len(self.kernels):
            items = self.closure(self.kernels[k])
            succ = {}
            order = []
            reds = []
            for it in items:
                s = self.ritem[it]
                if s >= 0:
                    if s not in succ:
                        succ[s] = []
                        order.append(s)
                    succ[s].append(it + 1)
                else:
                    reds.append(-1 - s)
            tr = {}
            for s in sorted(order):
                ker = tuple(succ[s])
                to = index.get(ker)
                if to is None:
                    to = len(self.kernels)
                    index[ker] = to
                    self.kernels.append(ker)
                tr[s] = to
            self.trans.append(tr)
            self.reds.append(sorted(reds))
            k += 1
        self.nstates = len(self.kernels)
        # bison's final state: the one reached from state 0 over the start symbol, then over $end.
        self.final = self.trans[self.trans[0][self.g.start_symbol.number]][0]

    def needs_lookahead(self, s):
        reds = self.reds[s]
        if not reds:
            return False
        has_shift = any(sym < self.nt for sym in self.trans[s])
        return len(reds) > 1 or has_shift

    def build_lalr(self):
        """DeRemer & Pennello: Follow sets of nonterminal transitions, then lookaheads of reductions."""
        nt = self.nt
        g = self.g
        nullable = [False] * self.nsym
        for sym in g.nonterminals:
            nullable[sym.number] = sym.nullable
        # Nonterminal transitions (p, A) numbered.
        gotos = {}
        glist = []
        for p in range(self.nstates):
            for A, q in self.trans[p].items():
                if A >= nt:
                    gotos[(p, A)] = len(glist)
                    glist.append((p, A))
        n = len(glist)
        DR = [0] * n
        reads = [[] for _ in range(n)]
        for x, (p, A) in enumerate(glist):
            q = self.trans[p][A]
            bits = 0
            for sym, r in self.trans[q].items():
                if sym < nt:
                    bits |= 1 << sym
                elif nullable[sym]:
                    reads[x].append(gotos[(q, sym)])
            DR[x] = bits
        Read = _digraph(n, reads, DR)
        includes = [[] for _ in range(n)]
        lookback = {}       # (state, rule) -> [goto index]
        for x, (p, B) in enumerate(glist):
            for r in self.rules_of[B]:
                rhs = [s.number for s in g.rules[r].rhs]
                path = [p]
                st = p
                for sym in rhs:
                    st = self.trans[st][sym]
                    path.append(st)
                lookback.setdefault((st, r), []).append(x)
                # (path[i], rhs[i]) includes (p, B) when rhs[i+1:] is nullable.
                for i in range(len(rhs) - 1, -1, -1):
                    sym = rhs[i]
                    if sym >= nt:
                        includes[gotos[(path[i], sym)]].append(x)
                    if sym < nt or not nullable[sym]:
                        break
        Follow = _digraph(n, includes, Read)
        self.la = {}
        for s in range(self.nstates):
            if self.needs_lookahead(s):
                for r in self.reds[s]:
                    bits = 0
                    for x in lookback.get((s, r), ()):
                        bits |= Follow[x]
                    self.la[(s, r)] = bits

    def build_actions(self):
        """Conflict resolution and default reductions: per state (row {terminal: action}, default, needs)."""
        nt = self.nt
        g = self.g
        self.rows = []
        self.solved = []
        self.sr_conflicts = 0
        self.rr_conflicts = 0
        for s in range(self.nstates):
            shifts = {sym: to for sym, to in self.trans[s].items() if sym < nt}
            reds = self.reds[s]
            errors = set()
            la = {r: self.la.get((s, r), 0) for r in reds}
            if self.needs_lookahead(s):
                lookaheadset = 0
                for sym in shifts:
                    lookaheadset |= 1 << sym
                for r in reds:
                    prec = g.rules[r].prec
                    if prec is None or not prec.prec or not (la[r] & lookaheadset):
                        continue
                    for t in range(nt):
                        bit = 1 << t
                        if not (la[r] & bit & lookaheadset):
                            continue
                        tok = g.terminals[t]
                        if not tok.prec:
                            continue
                        if tok.prec < prec.prec:
                            how = "reduce"
                        elif tok.prec > prec.prec:
                            how = "shift"
                        elif tok.assoc == "right":
                            how = "shift"
                        elif tok.assoc == "left":
                            how = "reduce"
                        elif tok.assoc == "nonassoc":
                            how = "error"
                        else:
                            raise ValueError("%precedence token in an associativity conflict")
                        if how in ("reduce", "error"):
                            lookaheadset &= ~bit
                            del shifts[t]
                        if how in ("shift", "error"):
                            la[r] &= ~bit
                        if how == "error":
                            errors.add(t)
                        self.solved.append((s, r, t, how))
                seen = 0
                for sym in shifts:
                    seen |= 1 << sym
                for r in reds:
                    if la[r] & seen:
                        c = la[r] & seen
                        sh = sum(1 for sym in shifts if (c >> sym) & 1)
                        self.sr_conflicts += sh
                        self.rr_conflicts += bin(c).count("1") - sh
                    seen |= la[r]
            # tables.c action_row
            actrow = {}
            for r in reds:
                bits = la[r]
                t = 0
                while bits:
                    if bits & 1 and t not in actrow:
                        actrow[t] = ("r", r)
                    bits >>= 1
                    t += 1
            for sym, to in shifts.items():
                actrow[sym] = ("s", to)
            for t in errors:
                actrow[t] = ("e",)
            default = None
            if reds:
                if not self.needs_lookahead(s):
                    default = ("r", reds[0])
                else:
                    best = 0
                    for r in reds:
                        cnt = sum(1 for a in actrow.values() if a == ("r", r))
                        if cnt > best:
                            best = cnt
                            default = ("r", r)
                    if best > 0:
                        actrow = {t: a for t, a in actrow.items() if a != default}
            if default is None:
                actrow = {t: a for t, a in actrow.items() if a != ("e",)}
                default = ("e",)
            if s == self.final:
                default = ("acc",)
            self.rows.append((actrow, default, bool(actrow)))


def _digraph(n, edges, init):
    """F(x) = init(x) | union of F(y) for x -> y (DeRemer & Pennello's digraph, iterative)."""
    F = list(init)
    N = [0] * n
    INF = n + 2
    stack = []
    for start in range(n):
        if N[start]:
            continue
        stack.append(start)
        N[start] = len(stack)
        frames = [[start, 0, len(stack)]]
        while frames:
            fr = frames[-1]
            x = fr[0]
            ex = edges[x]
            if fr[1] < len(ex):
                y = ex[fr[1]]
                fr[1] += 1
                if N[y] == 0:
                    stack.append(y)
                    N[y] = len(stack)
                    frames.append([y, 0, len(stack)])
                    continue
                if N[y] < N[x]:
                    N[x] = N[y]
                F[x] |= F[y]
                continue
            frames.pop()
            if N[x] == fr[2]:
                while True:
                    top = stack.pop()
                    N[top] = INF
                    F[top] = F[x]
                    if top == x:
                        break
            if frames:
                p = frames[-1][0]
                if N[x] < N[p]:
                    N[p] = N[x]
                F[p] |= F[x]
    return F

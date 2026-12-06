"""Hand-written Loup for the gram.y actions gen_actions.py does not translate.

OVERRIDES maps a rule's text (gramreader.rule_text: "lhs: rhs ...") to (body, imports): `body` is the Loup body
of the rule's function (parameters rhs, at, lloc, ctx as in the generated functions; it returns $$ as a
GramNode), `imports` maps a module to the names the body uses from it.
"""

OVERRIDES = {
}

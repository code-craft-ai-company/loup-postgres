#!/usr/bin/env python3
"""Methods named `finalize`.

In Loup that is an object's finalizer: it runs when the object dies, and loup-llvm assumes that every release in the
program may do what it does. One that writes much makes the compiler copy the list of every `o.xs!` in the server.

Fields and globals named like a method that the standard library calls on its own objects in an operator or a finalizer
(`Duration`'s `-` calls `this.minus(other)`) do the same harm: the may-write summary takes such a field for a function
value, so an arithmetic `-` may run any function that is used as a value, and the runtime's allocator and every release
with it. A field `minus` in format()'s parser kept 18 lists of reference lanes from releasing what a store replaces.
A method or a top-level function of such a name is called outright by the same summary: the `repr` of the Python
runtime, which can run any Python code, did the same to six lists of `Datum`; its `toInt` did it again (finalize ->
toString -> encodeComponent -> toInt), and so did the `octets`, `unwrap`, `of` and `on` of the Kerberos code. `LOUP_MAYWRITE_PATH="M:finalize,V"` makes loup-llvm print such a way.

Prints both; exit status 1 when there are any.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source")
LIBRARY_CALLS = ("minus|plus|multipliedBy|dividedBy|durationSince|negated|compareTo|hashCode|totalSeconds|"
                 "totalNanoseconds|toMillis|to_string|toString|render|repr|toInt|to_int|toFloat|to_float|"
                 "encodeComponent|decodeComponent")
# a field of these names does no harm
ONLY_CALLED = "|unwrap|of|on|octets"
FIELD = re.compile(r"^(?:    )?(?:pub )?(?:var|let|const) (?:%s)\s*[:=]" % LIBRARY_CALLS)
TYPE = re.compile(r"^(?:pub |sealed |abstract )*(?:class|struct) ")
CALLED = re.compile(r"^(?:    )?(?:(?:pub|safe|override|modifier|async) )*func (?:%s)\(" % (LIBRARY_CALLS + ONLY_CALLED))
METHOD = re.compile(r"^\s+(?:pub |safe |override |modifier |async )*func finalize\(")


def main():
    found = 0
    for folder, _, names in os.walk(ROOT):
        for name in names:
            if not name.endswith(".loup"):
                continue
            path = os.path.join(folder, name)
            in_type = False
            with open(path, encoding="utf-8") as file:
                for number, line in enumerate(file, 1):
                    if line[0].isalpha():
                        in_type = TYPE.match(line) is not None
                    if METHOD.match(line):
                        found += 1
                        print("%s:%d: a method named finalize is the class's finalizer"
                              % (os.path.relpath(path, ROOT), number))
                    elif CALLED.match(line):
                        found += 1
                        print("%s:%d: a function with the name of a method that the standard library calls"
                              % (os.path.relpath(path, ROOT), number))
                    elif FIELD.match(line) and (line[0] != " " or in_type):
                        found += 1
                        print("%s:%d: a field or global with the name of a method that the standard library calls"
                              % (os.path.relpath(path, ROOT), number))
    print("%d finalizers" % found)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

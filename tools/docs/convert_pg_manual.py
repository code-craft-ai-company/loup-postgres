#!/usr/bin/env python3
"""
convert_pg_manual.py — turn the PostgreSQL DocBook manual into GitHub-flavoured markdown.

Usage (run with python3 -I, from outside the source tree):
    convert_pg_manual.py --sgml DIR --out DIR --pandoc PATH

--sgml is a copy of doc/src/sgml with its generated files present (version.sgml,
features-*.sgml, errcodes-table.sgml, keywords-table.sgml, wait_event_types.sgml,
targets-meson.sgml); tools/docs/build-manual-md.sh prepares it.

Pipeline:
  1. Assemble: resolve the SYSTEM entities declared in postgres.sgml's internal subset
     (version.sgml, filelist.sgml, ref/allfiles.sgml, func/allfiles.sgml) into one XML
     document, like upstream's `xmllint --noent` postgres-full.xml target. Named character
     entities from the DocBook DTD become numeric references.
  2. Split like the upstream HTML chunking: one file per sect1, refentry, and per
     chapter/appendix/part/reference introduction; file name = the element's id.
  3. Resolve <xref linkend> to <link linkend>TITLE</link> using a global id table, since a
     split unit cannot see the titles of other units.
  4. pandoc -f docbook -t gfm on each unit, with a Lua filter that keeps section ids as
     <a id> anchors.
  5. Rewrite (#id) links to the relative file holding that id.
"""

import argparse
import copy
import html.entities
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

ENTITY_DECL = re.compile(r'<!ENTITY\s+(%\s+)?([\w.-]+)\s+(SYSTEM\s+"([^"]*)"|"([^"]*)")\s*>', re.S)
ENTITY_REF = re.compile(r'&([A-Za-z][\w.-]*);')
XML_BUILTIN = {"lt", "gt", "amp", "quot", "apos"}

LUA_FILTER = r'''
local function anchor(id) return pandoc.RawBlock("html", '<a id="' .. id .. '"></a>') end

function Header(h)
  if h.identifier ~= "" then
    local id = h.identifier
    h.identifier = ""
    return {anchor(id), h}
  end
end

-- Empty spans with an id come from <anchor> (varlistentry, table and example ids).
function Span(s)
  if s.identifier ~= "" and #s.content == 0 then
    return pandoc.RawInline("html", '<a id="' .. s.identifier .. '"></a>')
  end
end

-- GFM has no definition lists: a bullet list with a bold term keeps the nesting.
function DefinitionList(dl)
  local items = {}
  for _, item in ipairs(dl.content) do
    local blocks = {pandoc.Para({pandoc.Strong(item[1])})}
    for _, def in ipairs(item[2]) do
      for _, b in ipairs(def) do table.insert(blocks, b) end
    end
    table.insert(items, blocks)
  end
  return pandoc.BulletList(items)
end

-- GFM tables have no caption: put the caption above the table as a bold line.
function Table(t)
  local out = {}
  if t.identifier ~= "" then table.insert(out, anchor(t.identifier)); t.identifier = "" end
  local cap = pandoc.utils.blocks_to_inlines(t.caption.long or {})
  if #cap > 0 then
    table.insert(out, pandoc.Para({pandoc.Strong(cap)}))
    t.caption = pandoc.Caption()
  end
  table.insert(out, t)
  return out
end
'''

# ---------------------------------------------------------------- DocBook normalisation
#
# pandoc's DocBook reader covers the common subset; these rewrites map PostgreSQL's
# richer markup onto it without losing text.

AS_CODE = {"structname", "structfield", "varname", "command", "option", "filename", "envar", "symbol",
           "constant", "returnvalue", "function", "type", "classname", "sgmltag", "token", "systemitem",
           "parameter", "property", "computeroutput", "userinput", "prompt", "errorcode", "errorname",
           "markup", "uri", "keycode", "keycap", "methodname", "interfacename", "database", "msgtext"}
AS_EMPHASIS = {"replaceable", "firstterm", "foreignphrase", "citetitle", "wordasword"}
VERBATIM = {"programlisting", "screen", "synopsis", "literallayout"}
DROP = {"indexterm", "refmeta", "remark", "titleabbrev"}


def remove_keep_tail(parent, child):
    """ Remove child from parent, keeping its tail text in place. """
    index = list(parent).index(child)
    if child.tail:
        if index > 0:
            prev = parent[index - 1]
            prev.tail = (prev.tail or "") + child.tail
        else:
            parent.text = (parent.text or "") + child.tail
    parent.remove(child)


def render_arg(elem):
    """ Plain-text rendering of cmdsynopsis arg/group, as the DocBook stylesheets do. """
    if elem.tag == "sbr":
        return "\n    "
    if elem.tag not in ("arg", "group"):
        inner = (elem.text or "") + "".join(render_arg(c) + (c.tail or "") for c in elem)
        return inner
    parts = [(elem.text or "").strip()] if (elem.text or "").strip() else []
    for child in elem:
        parts.append(render_arg(child).strip())
        if (child.tail or "").strip():
            parts.append(child.tail.strip())
    if elem.tag == "group":
        body = " | ".join(p for p in parts if p)
    else:
        body = " ".join(p for p in parts if p)
    choice = elem.get("choice", "opt")
    text = "[ %s ]" % body if choice == "opt" else ("{ %s }" % body if elem.tag == "group" else body)
    if elem.get("rep") == "repeat":
        text += "..."
    return text


def flatten(elem, text):
    for child in list(elem):
        elem.remove(child)
    elem.text = text


def normalise(root):
    # An indexterm with an id is a link target: keep it as an anchor.
    for elem in root.iter("indexterm"):
        if elem.get("id"):
            ident_ = elem.get("id")
            elem.clear()
            elem.tag = "anchor"
            elem.set("id", ident_)
    for elem in list(root.iter()):
        if elem.tag in ("glossentry", "biblioentry", "biblioset", "bibliomixed") and elem.get("id"):
            holder = ET.Element("para")
            ET.SubElement(holder, "anchor", {"id": elem.get("id")})
            elem.insert(0, holder)
        elif elem.tag in ("entry", "term", "function", "phrase", "glossterm") and elem.get("id"):
            a = ET.Element("anchor", {"id": elem.get("id")})
            a.tail = elem.text
            elem.text = None
            elem.insert(0, a)
            del elem.attrib["id"]

    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag in DROP:
                remove_keep_tail(parent, child)

    for elem in list(root.iter("cmdsynopsis")):
        words = []
        for child in elem:
            words.append(render_arg(child).strip())
        elem.tag = "synopsis"
        flatten(elem, " ".join(w for w in words if w).replace("\n     ", "\n    "))

    for elem in list(root.iter("funcsynopsis")):
        lines = []
        for proto in elem.iter("funcprototype"):
            funcdef = proto.find("funcdef")
            params = [re.sub(r'\s+', ' ', "".join(p.itertext())).strip() for p in proto.findall("paramdef")]
            if proto.find("void") is not None:
                params = ["void"]
            lines.append("%s(%s);" % (re.sub(r'\s+', ' ', "".join(funcdef.itertext())).strip(), ", ".join(params)))
        info = elem.find("funcsynopsisinfo")
        if info is not None:
            lines.insert(0, "".join(info.itertext()).strip())
        elem.tag = "synopsis"
        flatten(elem, "\n".join(lines))

    for elem in root.iter():
        if elem.tag in VERBATIM:
            if len(elem):
                flatten(elem, "".join(elem.itertext()))
            elem.tag = "programlisting"   # pandoc reflows synopsis/screen/literallayout
            elem.attrib.clear()

    # The stylesheets print "→ " before every returnvalue (function signatures, examples).
    for parent in root.iter():
        for index, child in enumerate(list(parent)):
            if child.tag == "returnvalue":
                if index > 0:
                    prev = parent[index - 1]
                    prev.tail = (prev.tail or "").rstrip() + " → "
                else:
                    parent.text = (parent.text or "").rstrip() + " → "

    for elem in root.iter():
        if elem.tag in AS_CODE:
            elem.tag = "literal"
            elem.attrib.clear()
        elif elem.tag in AS_EMPHASIS:
            elem.tag = "emphasis"
            elem.attrib.clear()
        elif elem.tag == "optional":
            elem.tag = "phrase"
            elem.text = "[" + (elem.text or "")
            if len(elem):
                elem[-1].tail = (elem[-1].tail or "") + "]"
            else:
                elem.text += "]"

    # Reference pages: refentry/refsect* become ordinary sections.
    for elem in root.iter():
        if elem.tag == "refentry":
            elem.tag = "section"
            namediv = elem.find("refnamediv")
            title = ET.Element("title")
            names = [text_of(n) for n in namediv.findall("refname")] if namediv is not None else []
            title.text = names[0] if names else (elem.get("id") or "")
            elem.insert(0, title)
            if namediv is not None:
                purpose = namediv.find("refpurpose")
                namediv.tag = "para"
                namediv.attrib.clear()
                flatten(namediv, "%s — %s" % (", ".join(names), text_of(purpose)))
        elif elem.tag == "refsynopsisdiv":
            elem.tag = "section"
            if elem.find("title") is None:
                title = ET.Element("title")
                title.text = "Synopsis"
                elem.insert(0, title)
        elif elem.tag in ("refsect1", "refsect2", "refsect3", "refsection", "simplesect"):
            elem.tag = "section"

    # Ids that pandoc drops (varlistentry, table, example, figure, step...): add <anchor>.
    for elem in root.iter():
        if elem.tag == "varlistentry" and elem.get("id"):
            term = elem.find("term")
            if term is not None:
                a = ET.Element("anchor", {"id": elem.get("id")})
                a.tail = term.text
                term.text = None
                term.insert(0, a)
        elif elem.tag in ("para", "simpara") and elem.get("id"):
            a = ET.Element("anchor", {"id": elem.get("id")})
            a.tail = elem.text
            elem.text = None
            elem.insert(0, a)
        elif elem.tag in ("example", "figure", "procedure", "step", "listitem", "note", "tip",
                          "warning", "caution", "important", "sidebar", "formalpara") and elem.get("id"):
            holder = ET.Element("para")
            ET.SubElement(holder, "anchor", {"id": elem.get("id")})
            first = list(elem)[:1]
            elem.insert(1 if first and first[0].tag == "title" else 0, holder)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def strip_comments(text):
    return re.sub(r'<!--.*?-->', '', text, flags=re.S)


class Assembler:
    def __init__(self, root):
        self.root = root
        self.files = {}   # entity -> absolute path
        self.texts = {}   # entity -> replacement text

    def declare(self, text, base):
        """ Read <!ENTITY> declarations, following parameter entities that name files. """
        for match in ENTITY_DECL.finditer(strip_comments(text)):
            param, name, _, system, value = match.groups()
            if system is not None:
                path = os.path.normpath(os.path.join(base, system))
                if param:
                    self.declare(read(path), os.path.dirname(path))
                else:
                    self.files.setdefault(name, path)
            else:
                self.texts.setdefault(name, value)

    def expand(self, text, depth=0):
        if depth > 20:
            raise RuntimeError("entity nesting too deep")

        def one(match):
            name = match.group(1)
            if name in XML_BUILTIN:
                return match.group(0)
            if name in self.files:
                return self.expand(read(self.files[name]), depth + 1)
            if name in self.texts:
                return self.expand(self.texts[name], depth + 1)
            char = html.entities.html5.get(name + ";")
            if char is not None:
                return "".join("&#x%X;" % ord(c) for c in char)
            raise KeyError("undefined entity &%s;" % name)
        # Entities are not recognised inside CDATA sections and comments.
        pieces = re.split(r'(<!\[CDATA\[.*?\]\]>|<!--.*?-->)', text, flags=re.S)
        return "".join(piece if n % 2 else ENTITY_REF.sub(one, piece) for n, piece in enumerate(pieces))

    def assemble(self):
        main = read(os.path.join(self.root, "postgres.sgml"))
        doctype = re.search(r'<!DOCTYPE\s+book.*?\[(.*?)\]>', main, re.S)
        self.declare(doctype.group(1), self.root)
        body = main[doctype.end():]
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + self.expand(body)


# ---------------------------------------------------------------- splitting

CHUNK_CONTAINERS = {"chapter", "appendix", "preface"}   # split at their sect1 children
SLUG = re.compile(r'[^a-z0-9]+')


def text_of(elem):
    return re.sub(r'\s+', ' ', "".join(elem.itertext())).strip() if elem is not None else ""


def title_of(elem):
    if elem.get("xreflabel"):
        return elem.get("xreflabel")
    for path in ("title", "refmeta/refentrytitle", "refnamediv/refname", "term", "info/title"):
        found = elem.find(path)
        if found is not None and text_of(found):
            return text_of(found)
    return None


class Unit:
    def __init__(self, elem, relpath, title, children=None):
        self.elem, self.relpath, self.title = elem, relpath, title
        self.children = children or []   # list of Unit, for index pages


def ident(elem, fallback):
    return elem.get("id") or SLUG.sub("-", (title_of(elem) or fallback).lower()).strip("-")


def detach(parent, tags):
    """ Remove children with the given tags from a copy of parent; :returns: (copy, removed originals). """
    removed = [child for child in parent if child.tag in tags]
    clone = copy.copy(parent)
    clone[:] = [copy.deepcopy(child) for child in parent if child.tag not in tags]
    return clone, removed


def split_container(elem, folder, units):
    """ A chapter/appendix/preface: an index page plus one unit per sect1. """
    name = ident(elem, elem.tag)
    base = os.path.join(folder, name)
    intro, sections = detach(elem, {"sect1"})
    unit = Unit(intro, os.path.join(base, "README.md"), title_of(elem) or name)
    units.append(unit)
    for sect in sections:
        child = Unit(sect, os.path.join(base, ident(sect, "section") + ".md"), title_of(sect) or "section")
        units.append(child)
        unit.children.append(child)
    return unit


def split_reference(elem, folder, units):
    name = ident(elem, "reference")
    base = os.path.join(folder, name)
    intro, entries = detach(elem, {"refentry"})
    unit = Unit(intro, os.path.join(base, "README.md"), title_of(elem) or name)
    units.append(unit)
    for entry in entries:
        child = Unit(entry, os.path.join(base, ident(entry, "refentry") + ".md"), title_of(entry) or "page")
        units.append(child)
        unit.children.append(child)
    return unit


def split_book(book):
    units, top = [], []
    for elem in book:
        if elem.tag in ("title", "bookinfo", "index"):
            continue
        if elem.tag == "part":
            name = ident(elem, "part")
            intro, kids = detach(elem, {"chapter", "appendix", "reference"})
            part = Unit(intro, os.path.join(name, "README.md"), title_of(elem) or name)
            units.append(part)
            top.append(part)
            for kid in kids:
                if kid.tag == "reference":
                    part.children.append(split_reference(kid, name, units))
                else:
                    part.children.append(split_container(kid, name, units))
        elif elem.tag in CHUNK_CONTAINERS:
            top.append(split_container(elem, "", units))
        else:   # bibliography, standalone sections
            unit = Unit(copy.deepcopy(elem), ident(elem, elem.tag) + ".md", title_of(elem) or elem.tag)
            units.append(unit)
            top.append(unit)
    return units, top


# ---------------------------------------------------------------- links

def build_id_table(units):
    owner, titles = {}, {}
    for unit in units:
        for elem in unit.elem.iter():
            if elem.get("id"):
                owner.setdefault(elem.get("id"), unit.relpath)
                titles.setdefault(elem.get("id"), title_of(elem) or elem.get("id"))
    return owner, titles


def resolve_xrefs(elem, titles):
    for xref in elem.iter("xref"):
        target = xref.get("linkend")
        xref.tag = "link"
        xref.text = titles.get(target, target)


def rewrite_links(markdown, here, owner, unit_ids):
    def fix(match):
        target = match.group(1)
        dest = owner.get(target)
        if dest is None:
            return match.group(0)
        anchor = "" if target in unit_ids.get(dest, ()) else "#" + target
        if dest == here:
            return "(#%s)" % target
        rel = os.path.relpath(dest, os.path.dirname(here) or ".")
        return "(%s%s)" % (rel, anchor)
    def fix_href(match):
        if match.group(1) not in owner:
            return match.group(0)
        return 'href="%s"' % fix(match)[1:-1]
    markdown = re.sub(r'\(#([\w.:-]+)\)', fix, markdown)
    return re.sub(r'href="#([\w.:-]+)"', fix_href, markdown)


# ---------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sgml", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--pandoc", required=True)
    parser.add_argument("--keep-xml", help="also write the assembled XML here")
    args = parser.parse_args()

    xml = Assembler(os.path.abspath(args.sgml)).assemble()
    if args.keep_xml:
        with open(args.keep_xml, "w", encoding="utf-8") as fh:
            fh.write(xml)
    book = ET.fromstring(xml.encode("utf-8"))
    del xml
    units, top = split_book(book)
    owner, titles = build_id_table(units)
    unit_ids = {}
    for unit in units:
        if unit.elem.get("id"):
            unit_ids.setdefault(unit.relpath, set()).add(unit.elem.get("id"))

    out = os.path.abspath(args.out)
    lua = os.path.join(out, ".anchors.lua")
    os.makedirs(out, exist_ok=True)
    with open(lua, "w") as fh:
        fh.write(LUA_FILTER)

    failed = []
    for n, unit in enumerate(units, 1):
        resolve_xrefs(unit.elem, titles)
        normalise(unit.elem)
        source = ET.tostring(unit.elem, encoding="unicode")
        run = subprocess.run([args.pandoc, "-f", "docbook", "-t", "gfm", "--wrap=none", "--lua-filter", lua],
                             input=source, capture_output=True, text=True)
        if run.returncode != 0:
            failed.append((unit.relpath, run.stderr.strip()[:300]))
            continue
        body = rewrite_links(run.stdout, unit.relpath, owner, unit_ids)
        body = body.replace("](images/", "](%s/" % os.path.relpath("images", os.path.dirname(unit.relpath) or "."))
        if unit.children:
            body += "\n\n## Contents\n\n" + "".join(
                "- [%s](%s)\n" % (child.title, os.path.relpath(child.relpath, os.path.dirname(unit.relpath)))
                for child in unit.children)
        path = os.path.join(out, unit.relpath)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body.strip() + "\n")
        if n % 200 == 0:
            print("converted %d/%d" % (n, len(units)), file=sys.stderr)
    os.remove(lua)

    images = os.path.join(args.sgml, "images")
    if os.path.isdir(images):
        shutil.copytree(images, os.path.join(out, "images"), dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("*.gv", "*.xsl", "Makefile", "README", "meson.build"))

    def toc(unit, depth):
        lines = ["%s- [%s](%s)\n" % ("  " * depth, unit.title, unit.relpath)]
        for child in unit.children:
            lines.extend(toc(child, depth + 1))
        return lines
    index = ["# PostgreSQL 19.0 Documentation\n\n",
             "The PostgreSQL 19.0 manual converted from its DocBook sources (`doc/src/sgml`) to markdown by\n",
             "`tools/docs/build-manual-md.sh`. Files are named by the upstream element id, as in the\n",
             "upstream HTML (e.g. `sql-select.md` is `sql-select.html`). License: [COPYRIGHT.md](COPYRIGHT.md).\n\n"]
    for unit in top:
        index.extend(toc(unit, 0))
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(index))

    print("units %d, failed %d" % (len(units), len(failed)))
    for relpath, error in failed:
        print("FAILED %s: %s" % (relpath, error))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

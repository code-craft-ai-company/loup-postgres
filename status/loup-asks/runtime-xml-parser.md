# The runtime needs a conforming XML parser and an HTML parser

Found on Loup 1.36.1 (`loup run`). Status (2026-12-23): written and pushed to the Loup repository as the packages
`loup.xml` (the library of `source/port/xml`, with XPath and XSLT) and `loup.html` (new: the HTML standard's parser), on
its branch `claude/upbeat-fermat-kkbd4s`; not on its `main` and in no release yet. Until a toolchain ships them, this
repository keeps its copy. No C is involved: libxml2 is only the reference in tests.

`data.xml` is the runtime's only XML module. PostgreSQL's `xml` type cannot be built on it:

| input | `data.xml` 1.36.1 | XML 1.0 |
|---|---|---|
| `<a><![CDATA[<x>]]></a>` | `<a>]]&gt;</a>`: the content is lost | text `<x>` |
| `<a>&#233;&#x41;&amp;</a>` | text `&#233;&#x41;&` | text `éA&` |
| `<!DOCTYPE a [<!ENTITY e "v">]><a>&e;</a>` | `XmlParseError` | text `v` |
| `<a>&nope;</a>` | accepted as text | not well-formed: undeclared entity |
| `<a x="1" x="2"/>` | accepted, `x="2"` | not well-formed |
| `<a/><b/>` | `<a/>`, the rest is dropped | not well-formed |
| `<a x="<"/>` | accepted | not well-formed |
| `<a><!--c--><?p d?></a>` | `<a/>`: comment and PI are lost | both belong to the document |

It also has no namespaces, no XPath, no parsing of fragments, and reports one error without its line.

## What is offered

`source/port/xml` (about 15,400 lines, `@mode(host.dual)`): a parser for documents and for content with DTDs,
entities, namespaces and encodings; a tree; a writer; error reports with lines and context; XPath 1.0; XSLT 1.0 with
XML, HTML and text output. It gives the answers of libxml2 2.9.14: 72,000 generated documents (8 differ, all from
Ubuntu's patches to its libxml2) and 65,000 XPath cases (none differ). XSLT is a port of libxslt 1.1.39: its own 550
test stylesheets and 31,000 generated ones agree.

- It depends only on `source/port/libm.loup` and one function of `source/port/snprintf.loup` (floats as text).
- It is a port of libxml2, so its MIT notice (`source/port/xml/LICENSE.md`) has to go with it.
- Known limits: notations are written in the order they are declared; UTF-16 documents are written as UTF-8.

## What is left

1. Landing the branch on Loup's `main`, and a release with it. `loup.xml` then replaces `source/port/xml` here: the module
   names lose their `xml_` prefix (`port.xml.xml_tree` is `loup.xml.tree`), and `loup.xml.num` stands for `port.libm`.
2. `data.xml` still loses data without an error (the CDATA, character reference and second root rows).

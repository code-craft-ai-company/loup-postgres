# The runtime needs a conforming XML parser (and has no HTML parser)

Found on Loup 1.36.1 (`loup run`). Status: loup-postgresql has its own XML and XPath library in Loup,
`source/port/xml`, offered here for the runtime. No C is involved: libxml2 is only the reference in tests.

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

## Ask

1. Take this library into the runtime, for example as `data.xml` with a simple `parse(text): Element` on top, so that
   every Loup program has it. loup-postgresql then imports it from there and drops its copy.
2. Until then, fix `data.xml` where it loses data without an error (the CDATA, character reference and second root rows).
3. HTML: the runtime has no HTML parser at all. PostgreSQL does not need one, so none exists here. The writer
   for HTML does (`html_save.loup`).

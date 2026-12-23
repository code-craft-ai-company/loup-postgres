# XML, XPath and XSLT

Upstream uses the C libraries libxml2 and libxslt. Here everything is Loup, in `source/port/xml/` (licence notices in its
`LICENSE.md`); the C libraries are only what the results are compared with. The library knows nothing of PostgreSQL.

| Files | Contents |
|---|---|
| `xml_chars`, `xml_scanner`, `xml_parser`, `xml_content`, `xml_uri`, `xml_error` | the parser, with libxml2's error texts and codes |
| `xml_tree` | documents: nodes are numbers into parallel lists; a stylesheet and its results stand in the tree of the document |
| `xml_save`, `html_save` | writing as XML, XHTML and HTML |
| `xpath_compile`, `xpath_eval`, `xpath_stream` | XPath 1.0; `XPathHost` gives an expression variables and further functions |
| `xslt_stylesheet`, `xslt_pattern`, `xslt_format`, `xslt_tree`, `xslt_run`, `xslt` | XSLT 1.0; `xslt` has the entry points |

Users: `backend/utils/adt/xml*.loup` (the xml type, XMLTABLE, table_to_xml) and `contrib/xml2`.

## Differences from libxml2 2.9.14 and libxslt 1.1.39
- An error's excerpt of the document leaves out the bytes of a character that libxml2 cut in half: a text value here
  holds only whole characters.
- A document with a UTF-16 declaration is written as UTF-8, and a stylesheet's output in ISO-8859-1 keeps its characters
  as UTF-8 (upstream returns bytes that are not valid in the database's encoding).
- Notations of a DTD are written in the order of their declarations.
- XSLT: global variables are evaluated in the order of the stylesheet (libxslt: a hash table's), `lang` of `xsl:sort`
  is ignored (order by bytes), `document()` does not evaluate a fragment of the stylesheet itself.
- Files and the network are never read, so `xsl:import`, `xsl:include` and `xsl:document` are errors, as they are in
  upstream's `xslt_process()`.

## Tests
`tests/unit/port/xml_test.lpscr`, `tests/unit/contrib/xml2_test.lpscr`. Compared with the C libraries natively: 65000
XPath expressions, 90000 documents, libxslt's 550 test stylesheets and 31000 generated ones.

# Message translations (roadmap E17.6)

The server's messages come in the language of `lc_messages`, with upstream's own catalogs and its wording.

## Catalogs

`tools/nls/build_mo.py` compiles upstream's `po/LANG.po` files into `<share>/locale/LANG/LC_MESSAGES/DOMAIN-19.mo`, the files that
`make install` of an `--enable-nls` build installs (`tools/build.sh` runs it when they are missing). Two kinds of files are ours:

- `<share>/locale/DOMAIN-19.mo`: every format in the C sources, as its own translation.
- `<share>/locale/places-19.mo`: `file:line` of each `ereport()`/`elog()` -> the formats in the call, and whether upstream translates
  them (`elog()` and `errmsg_internal()` are not translated).

Without the directory messages stay English, as in an upstream build without NLS.

## How a message is translated

Upstream translates the format in `errmsg()` before it is filled in. Our code makes the finished English text, and nothing changes in the
places that report errors. `source/port/gettext.loup` finds the format of a finished text, takes the values out of it, and fills
in the translated format:

1. The report's `file` and `line` (they are upstream's, see CLAUDE.md) give the formats it can have been printed with.
2. For anything else (contexts, details put together from pieces) all formats are searched; the one with the most fixed
   text wins, and one whose values would be several words that are no message themselves loses.
3. A value that is itself a message (the description of an object, an object's kind) is translated too, unless it is quoted.
4. A text of several lines that is no message as a whole is translated run by run.

English is the only language that costs nothing: a session with `lc_messages = C` never opens a catalog.

## Where

`backend/utils/error/nls.loup` has the server's side. A report stays English inside of the server and is translated where it
leaves it: to the client (`errorMessageToClient`, `serverErrorMessage` before there is a session), to the server log
(`emitLog`; also the labels and severities), to PL/pgSQL's `SQLERRM` and `GET STACKED DIAGNOSTICS`, and to
`pg_input_error_info`. The texts of `RAISE` and those from other servers (dblink, postgres_fdw) are left alone. `pg_settings`,
`pg_get_keywords` and `pg_describe_object` translate their own texts.

`SET lc_messages` accepts the locales that the operating system has (`source/port/system_locales.loup` reads
`/usr/lib/locale`), as `setlocale()` does.

## Differences

- Errors of libpq inside of the server (a subscription's connection string) stay English. Upstream prints them in ASCII
  there ("n?mero de puerto no v?lido"), because the server's `LC_CTYPE` is C.
- The operating system's error texts (`%m`) stay English; upstream's come from the C library's catalogs.
- `lc_monetary`, `lc_numeric` and `lc_time` still accept C only.
- Client programs translate only where `LC_CTYPE` is a UTF-8 locale; upstream converts to any encoding.

## Client programs

`common/program_text.loup` is what `_()` and `ngettext()` are upstream. A program names its catalog when it starts
(`setProgramDomain`; `ToolLog` does it) and the language comes from `LC_ALL`, `LC_MESSAGES`, `LANG`. `programText` takes a
finished message, `helpText` what several `printf(_())` print one after the other, `programWord` a msgid as it stands (a
heading, a value of `translate_columns`), `libpqText` what libpq made. The syntax texts of `\h` have the words to translate
between backquotes (`tools/psql/gen_help.py`).

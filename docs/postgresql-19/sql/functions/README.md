<a id="functions"></a>

# Functions and Operators

PostgreSQL provides a large number of functions and operators for the built-in data types. This chapter describes most of them, although additional special-purpose functions appear in relevant sections of the manual. Users can also define their own functions and operators, as described in [Server Programming](../../server-programming/README.md). The psql commands `\df` and `\do` can be used to list all available functions and operators, respectively.

The notation used throughout this chapter to describe the argument and result data types of a function or operator is like this:

    repeat ( text, integer ) text

which says that the function `repeat` takes one text and one integer argument and returns a result of type text. The right arrow is also used to indicate the result of an example, thus:

    repeat('Pg', 4) PgPgPgPg

If you are concerned about portability then note that most of the functions and operators described in this chapter, with the exception of the most trivial arithmetic and comparison operators and some explicitly marked functions, are not specified by the SQL standard. Some of this extended functionality is present in other SQL database management systems, and in many cases this functionality is compatible and consistent between the various implementations.


## Contents

- [Logical Operators](functions-logical.md)
- [Comparison Functions and Operators](functions-comparison.md)
- [Mathematical Functions and Operators](functions-math.md)
- [String Functions and Operators](functions-string.md)
- [Binary String Functions and Operators](functions-binarystring.md)
- [Bit String Functions and Operators](functions-bitstring.md)
- [Pattern Matching](functions-matching.md)
- [Data Type Formatting Functions](functions-formatting.md)
- [Date/Time Functions and Operators](functions-datetime.md)
- [Enum Support Functions](functions-enum.md)
- [Geometric Functions and Operators](functions-geometry.md)
- [Network Address Functions and Operators](functions-net.md)
- [Text Search Functions and Operators](functions-textsearch.md)
- [TID Functions](functions-tid.md)
- [UUID Functions](functions-uuid.md)
- [XML Functions](functions-xml.md)
- [JSON Functions and Operators](functions-json.md)
- [Sequence Manipulation Functions](functions-sequence.md)
- [Conditional Expressions](functions-conditional.md)
- [Array Functions and Operators](functions-array.md)
- [Range/Multirange Functions and Operators](functions-range.md)
- [Aggregate Functions](functions-aggregate.md)
- [Window Functions](functions-window.md)
- [Merge Support Functions](functions-merge-support.md)
- [Subquery Expressions](functions-subquery.md)
- [Row and Array Comparisons](functions-comparisons.md)
- [Set Returning Functions](functions-srf.md)
- [System Information Functions and Operators](functions-info.md)
- [System Administration Functions](functions-admin.md)
- [Trigger Functions](functions-trigger.md)
- [Event Trigger Functions](functions-event-triggers.md)
- [Statistics Information Functions](functions-statistics.md)

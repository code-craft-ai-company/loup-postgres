<a id="functions-aggregate"></a>

# Aggregate Functions

*Aggregate functions* compute a single result from a set of input values. The built-in general-purpose aggregate functions are listed in [General-Purpose Aggregate Functions](#functions-aggregate-table) while statistical aggregates are in [Aggregate Functions for Statistics](#functions-aggregate-statistics-table). The built-in within-group ordered-set aggregate functions are listed in [Ordered-Set Aggregate Functions](#functions-orderedset-table) while the built-in within-group hypothetical-set ones are in [Hypothetical-Set Aggregate Functions](#functions-hypothetical-table). Grouping operations, which are closely related to aggregate functions, are listed in [Grouping Operations](#functions-grouping-table). The special syntax considerations for aggregate functions are explained in [Aggregate Expressions](../sql-syntax/sql-expressions.md#syntax-aggregates). Consult [Aggregate Functions](../../tutorial/tutorial-sql/tutorial-agg.md) for additional introductory information.

Aggregate functions that support *Partial Mode* are eligible to participate in various optimizations, such as parallel aggregation.

While all aggregates below accept an optional `ORDER BY` clause (as outlined in [Aggregate Expressions](../sql-syntax/sql-expressions.md#syntax-aggregates)), the clause has only been added to aggregates whose output is affected by ordering.

<a id="functions-aggregate-table"></a>

**General-Purpose Aggregate Functions**

<table>
<colgroup>
<col style="width: 90%" />
<col style="width: 9%" />
</colgroup>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p></th>
<th>Partial Mode</th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>any_value</code> ( <code>anyelement</code> ) → <code>same as input type</code></p>
<p>Returns an arbitrary value from the non-null input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>array_agg</code> ( <code>anynonarray</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>anyarray</code></p>
<p>Collects all the input values, including nulls, into an array.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>array_agg</code> ( <code>anyarray</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>anyarray</code></p>
<p>Concatenates all the input arrays into an array of one higher dimension. (The inputs must all have the same dimensionality, and cannot be empty or null.)</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>avg</code> ( <code>smallint</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>avg</code> ( <code>integer</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>avg</code> ( <code>bigint</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>avg</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>avg</code> ( <code>real</code> ) → <code>double precision</code></p>
<p role="func_signature"><code>avg</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p role="func_signature"><code>avg</code> ( <code>interval</code> ) → <code>interval</code></p>
<p>Computes the average (arithmetic mean) of all the non-null input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>bit_and</code> ( <code>smallint</code> ) → <code>smallint</code></p>
<p role="func_signature"><code>bit_and</code> ( <code>integer</code> ) → <code>integer</code></p>
<p role="func_signature"><code>bit_and</code> ( <code>bigint</code> ) → <code>bigint</code></p>
<p role="func_signature"><code>bit_and</code> ( <code>bit</code> ) → <code>bit</code></p>
<p>Computes the bitwise AND of all non-null input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>bit_or</code> ( <code>smallint</code> ) → <code>smallint</code></p>
<p role="func_signature"><code>bit_or</code> ( <code>integer</code> ) → <code>integer</code></p>
<p role="func_signature"><code>bit_or</code> ( <code>bigint</code> ) → <code>bigint</code></p>
<p role="func_signature"><code>bit_or</code> ( <code>bit</code> ) → <code>bit</code></p>
<p>Computes the bitwise OR of all non-null input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>bit_xor</code> ( <code>smallint</code> ) → <code>smallint</code></p>
<p role="func_signature"><code>bit_xor</code> ( <code>integer</code> ) → <code>integer</code></p>
<p role="func_signature"><code>bit_xor</code> ( <code>bigint</code> ) → <code>bigint</code></p>
<p role="func_signature"><code>bit_xor</code> ( <code>bit</code> ) → <code>bit</code></p>
<p>Computes the bitwise exclusive OR of all non-null input values. Can be useful as a checksum for an unordered set of values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>bool_and</code> ( <code>boolean</code> ) → <code>boolean</code></p>
<p>Returns true if all non-null input values are true, otherwise false.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>bool_or</code> ( <code>boolean</code> ) → <code>boolean</code></p>
<p>Returns true if any non-null input value is true, otherwise false.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>count</code> ( <code>*</code> ) → <code>bigint</code></p>
<p>Computes the number of input rows.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>count</code> ( <code>"any"</code> ) → <code>bigint</code></p>
<p>Computes the number of input rows in which the input value is not null.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>every</code> ( <code>boolean</code> ) → <code>boolean</code></p>
<p>This is the SQL standard's equivalent to <code>bool_and</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_agg</code> ( <code>anyelement</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>json</code></p>
<p role="func_signature"><code>jsonb_agg</code> ( <code>anyelement</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>jsonb</code></p>
<p>Collects all the input values, including nulls, into a JSON array. Values are converted to JSON as per <code>to_json</code> or <code>to_jsonb</code>.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_agg_strict</code> ( <code>anyelement</code> ) → <code>json</code></p>
<p role="func_signature"><code>jsonb_agg_strict</code> ( <code>anyelement</code> ) → <code>jsonb</code></p>
<p>Collects all the input values, skipping nulls, into a JSON array. Values are converted to JSON as per <code>to_json</code> or <code>to_jsonb</code>.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_arrayagg</code> ( [ <em>value_expression</em> ] [ <code>ORDER BY</code> <em>sort_expression</em> ] [ { <code>NULL</code> | <code>ABSENT</code> } <code>ON NULL</code> ] [ <code>RETURNING</code> <em>data_type</em> [ <code>FORMAT JSON</code> [ <code>ENCODING UTF8</code> ] ] ])</p>
<p>Behaves in the same way as <code>json_array</code> but as an aggregate function so it only takes one <em>value_expression</em> parameter. If <code>ABSENT ON NULL</code> is specified, any NULL values are omitted. If <code>ORDER BY</code> is specified, the elements will appear in the array in that order rather than in the input order.</p>
<p><code>SELECT json_arrayagg(v) FROM (VALUES(2),(1)) t(v)</code> → <code>[2, 1]</code></p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_objectagg</code> ( [ { <em>key_expression</em> { <code>VALUE</code> | ':' } <em>value_expression</em> } ] [ { <code>NULL</code> | <code>ABSENT</code> } <code>ON NULL</code> ] [ { <code>WITH</code> | <code>WITHOUT</code> } <code>UNIQUE</code> [ <code>KEYS</code> ] ] [ <code>RETURNING</code> <em>data_type</em> [ <code>FORMAT JSON</code> [ <code>ENCODING UTF8</code> ] ] ])</p>
<p>Behaves like <code>json_object</code>, but as an aggregate function, so it only takes one <em>key_expression</em> and one <em>value_expression</em> parameter.</p>
<p><code>SELECT json_objectagg(k:v) FROM (VALUES ('a'::text,current_date),('b',current_date + 1)) AS t(k,v)</code> → <code>{ "a" : "2022-05-10", "b" : "2022-05-11" }</code></p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_object_agg</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>json</code></p>
<p role="func_signature"><code>jsonb_object_agg</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>jsonb</code></p>
<p>Collects all the key/value pairs into a JSON object. Key arguments are coerced to text; value arguments are converted as per <code>to_json</code> or <code>to_jsonb</code>. Values can be null, but keys cannot. If a key appears more than once, the <code>json</code> result keeps every pair, while the <code>jsonb</code> result keeps only the last value for that key.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_object_agg_strict</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> ) → <code>json</code></p>
<p role="func_signature"><code>jsonb_object_agg_strict</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> ) → <code>jsonb</code></p>
<p>Collects all the key/value pairs into a JSON object. Key arguments are coerced to text; value arguments are converted as per <code>to_json</code> or <code>to_jsonb</code>. The <code>key</code> cannot be null. If the <code>value</code> is null then the pair is skipped. Duplicate keys are handled as for <code>json_object_agg</code> and <code>jsonb_object_agg</code>, after removing any pairs with null values.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_object_agg_unique</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> ) → <code>json</code></p>
<p role="func_signature"><code>jsonb_object_agg_unique</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> ) → <code>jsonb</code></p>
<p>Collects all the key/value pairs into a JSON object. Key arguments are coerced to text; value arguments are converted as per <code>to_json</code> or <code>to_jsonb</code>. Values can be null, but keys cannot. If there is a duplicate key an error is thrown.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>json_object_agg_unique_strict</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> ) → <code>json</code></p>
<p role="func_signature"><code>jsonb_object_agg_unique_strict</code> ( <code>key</code> <code>"any"</code>, <code>value</code> <code>"any"</code> ) → <code>jsonb</code></p>
<p>Collects all the key/value pairs into a JSON object. Key arguments are coerced to text; value arguments are converted as per <code>to_json</code> or <code>to_jsonb</code>. The <code>key</code> cannot be null. If the <code>value</code> is null then the pair is skipped. If there is a duplicate key (including pairs with null values) an error is thrown.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>max</code> ( <em>see text</em> ) → <code>same as input type</code></p>
<p>Computes the maximum of the non-null input values. Available for any numeric, string, date/time, or enum type, as well as <code>bytea</code>, <code>inet</code>, <code>interval</code>, <code>money</code>, <code>oid</code>, <code>oid8</code>, <code>pg_lsn</code>, <code>tid</code>, <code>xid8</code>, and also arrays and composite types containing sortable data types.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>min</code> ( <em>see text</em> ) → <code>same as input type</code></p>
<p>Computes the minimum of the non-null input values. Available for any numeric, string, date/time, or enum type, as well as <code>bytea</code>, <code>inet</code>, <code>interval</code>, <code>money</code>, <code>oid</code>, <code>oid8</code>, <code>pg_lsn</code>, <code>tid</code>, <code>xid8</code>, and also arrays and composite types containing sortable data types.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>range_agg</code> ( <code>value</code> <code>anyrange</code> ) → <code>anymultirange</code></p>
<p role="func_signature"><code>range_agg</code> ( <code>value</code> <code>anymultirange</code> ) → <code>anymultirange</code></p>
<p>Computes the union of the non-null input values.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>range_intersect_agg</code> ( <code>value</code> <code>anyrange</code> ) → <code>anyrange</code></p>
<p role="func_signature"><code>range_intersect_agg</code> ( <code>value</code> <code>anymultirange</code> ) → <code>anymultirange</code></p>
<p>Computes the intersection of the non-null input values.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>string_agg</code> ( <code>value</code> <code>text</code>, <code>delimiter</code> <code>text</code> ) → <code>text</code></p>
<p role="func_signature"><code>string_agg</code> ( <code>value</code> <code>bytea</code>, <code>delimiter</code> <code>bytea</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>bytea</code></p>
<p>Concatenates the non-null input values into a string. Each value after the first is preceded by the corresponding <code>delimiter</code> (if it's not null).</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>sum</code> ( <code>smallint</code> ) → <code>bigint</code></p>
<p role="func_signature"><code>sum</code> ( <code>integer</code> ) → <code>bigint</code></p>
<p role="func_signature"><code>sum</code> ( <code>bigint</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>sum</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>sum</code> ( <code>real</code> ) → <code>real</code></p>
<p role="func_signature"><code>sum</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p role="func_signature"><code>sum</code> ( <code>interval</code> ) → <code>interval</code></p>
<p role="func_signature"><code>sum</code> ( <code>money</code> ) → <code>money</code></p>
<p>Computes the sum of the non-null input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>xmlagg</code> ( <code>xml</code> <code>ORDER BY</code> <code>input_sort_columns</code> ) → <code>xml</code></p>
<p>Concatenates the non-null XML input values (see <a href="functions-xml.md#functions-xml-xmlagg">xmlagg</a>).</p></td>
<td>No</td>
</tr>
</tbody>
</table>

It should be noted that except for `count`, these functions return a null value when no rows are selected. In particular, `sum` of no rows returns null, not zero as one might expect, and `array_agg` returns null rather than an empty array when there are no input rows. The `coalesce` function can be used to substitute zero or an empty array for null when necessary.

The aggregate functions `array_agg`, `json_agg`, `jsonb_agg`, `json_agg_strict`, `jsonb_agg_strict`, `json_object_agg`, `jsonb_object_agg`, `json_object_agg_strict`, `jsonb_object_agg_strict`, `json_object_agg_unique`, `jsonb_object_agg_unique`, `json_object_agg_unique_strict`, `jsonb_object_agg_unique_strict`, `string_agg`, and `xmlagg`, as well as similar user-defined aggregate functions, produce meaningfully different result values depending on the order of the input values. This ordering is unspecified by default, but can be controlled by writing an `ORDER BY` clause within the aggregate call, as shown in [Aggregate Expressions](../sql-syntax/sql-expressions.md#syntax-aggregates). Alternatively, supplying the input values from a sorted subquery will usually work. For example:

    SELECT xmlagg(x) FROM (SELECT x FROM test ORDER BY y DESC) AS tab;

Beware that this approach can fail if the outer query level contains additional processing, such as a join, because that might cause the subquery's output to be reordered before the aggregate is computed.

> [!NOTE]
> The boolean aggregates `bool_and` and `bool_or` correspond to the standard SQL aggregates `every` and `any` or `some`. PostgreSQL supports `every`, but not `any` or `some`, because there is an ambiguity built into the standard syntax:
>
>     SELECT b1 = ANY((SELECT b2 FROM t2 ...)) FROM t1 ...;
>
> Here `ANY` can be considered either as introducing a subquery, or as being an aggregate function, if the subquery returns one row with a Boolean value. Thus the standard name cannot be given to these aggregates.

> [!NOTE]
> Users accustomed to working with other SQL database management systems might be disappointed by the performance of the `count` aggregate when it is applied to the entire table. A query like:
>
>     SELECT count(*) FROM sometable;
>
> will require effort proportional to the size of the table: PostgreSQL will need to scan either the entire table or the entirety of an index that includes all rows in the table.

[Aggregate Functions for Statistics](#functions-aggregate-statistics-table) shows aggregate functions typically used in statistical analysis. (These are separated out merely to avoid cluttering the listing of more-commonly-used aggregates.) Functions shown as accepting *numeric_type* are available for all the types `smallint`, `integer`, `bigint`, `numeric`, `real`, and `double precision`. Where the description mentions `N`, it means the number of input rows for which all the input expressions are non-null. In all cases, null is returned if the computation is meaningless, for example when `N` is zero.

<a id="functions-aggregate-statistics-table"></a>

**Aggregate Functions for Statistics**

<table>
<colgroup>
<col style="width: 90%" />
<col style="width: 9%" />
</colgroup>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p></th>
<th>Partial Mode</th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>corr</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the correlation coefficient.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>covar_pop</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the population covariance.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>covar_samp</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the sample covariance.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_avgx</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the average of the independent variable, <code>sum(X)/N</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_avgy</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the average of the dependent variable, <code>sum(Y)/N</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_count</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>bigint</code></p>
<p>Computes the number of rows in which both inputs are non-null.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_intercept</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the y-intercept of the least-squares-fit linear equation determined by the (<code>X</code>, <code>Y</code>) pairs.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_r2</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the square of the correlation coefficient.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_slope</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the slope of the least-squares-fit linear equation determined by the (<code>X</code>, <code>Y</code>) pairs.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_sxx</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the “sum of squares” of the independent variable, <code>sum(X^2) - sum(X)^2/N</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_sxy</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the “sum of products” of independent times dependent variables, <code>sum(X*Y) - sum(X) * sum(Y)/N</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>regr_syy</code> ( <code>Y</code> <code>double precision</code>, <code>X</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Computes the “sum of squares” of the dependent variable, <code>sum(Y^2) - sum(Y)^2/N</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>stddev</code> ( <em>numeric_type</em> ) → <code></code> <code>double precision</code> for <code>real</code> or <code>double precision</code>, otherwise <code>numeric</code></p>
<p>This is a historical alias for <code>stddev_samp</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>stddev_pop</code> ( <em>numeric_type</em> ) → <code></code> <code>double precision</code> for <code>real</code> or <code>double precision</code>, otherwise <code>numeric</code></p>
<p>Computes the population standard deviation of the input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>stddev_samp</code> ( <em>numeric_type</em> ) → <code></code> <code>double precision</code> for <code>real</code> or <code>double precision</code>, otherwise <code>numeric</code></p>
<p>Computes the sample standard deviation of the input values.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>variance</code> ( <em>numeric_type</em> ) → <code></code> <code>double precision</code> for <code>real</code> or <code>double precision</code>, otherwise <code>numeric</code></p>
<p>This is a historical alias for <code>var_samp</code>.</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>var_pop</code> ( <em>numeric_type</em> ) → <code></code> <code>double precision</code> for <code>real</code> or <code>double precision</code>, otherwise <code>numeric</code></p>
<p>Computes the population variance of the input values (square of the population standard deviation).</p></td>
<td>Yes</td>
</tr>
<tr>
<td><p role="func_signature"><code>var_samp</code> ( <em>numeric_type</em> ) → <code></code> <code>double precision</code> for <code>real</code> or <code>double precision</code>, otherwise <code>numeric</code></p>
<p>Computes the sample variance of the input values (square of the sample standard deviation).</p></td>
<td>Yes</td>
</tr>
</tbody>
</table>

[Ordered-Set Aggregate Functions](#functions-orderedset-table) shows some aggregate functions that use the *ordered-set aggregate* syntax. These functions are sometimes referred to as “inverse distribution” functions. Their aggregated input is introduced by `ORDER BY`, and they may also take a *direct argument* that is not aggregated, but is computed only once. All these functions ignore null values in their aggregated input. For those that take a `fraction` parameter, the fraction value must be between 0 and 1; an error is thrown if not. However, a null `fraction` value simply produces a null result.

<a id="functions-orderedset-table"></a>

**Ordered-Set Aggregate Functions**

<table>
<colgroup>
<col style="width: 90%" />
<col style="width: 9%" />
</colgroup>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p></th>
<th>Partial Mode</th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>mode</code> () <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>anyelement</code> ) → <code>anyelement</code></p>
<p>Computes the <em>mode</em>, the most frequent value of the aggregated argument (arbitrarily choosing the first one if there are multiple equally-frequent values). The aggregated argument must be of a sortable type.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>percentile_cont</code> ( <code>fraction</code> <code>double precision</code> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>double precision</code> ) → <code>double precision</code></p>
<p role="func_signature"><code>percentile_cont</code> ( <code>fraction</code> <code>double precision</code> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>interval</code> ) → <code>interval</code></p>
<p>Computes the <em>continuous percentile</em>, a value corresponding to the specified <code>fraction</code> within the ordered set of aggregated argument values. This will interpolate between adjacent input items if needed.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>percentile_cont</code> ( <code>fractions</code> <code>double precision[]</code> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>double precision</code> ) → <code>double precision[]</code></p>
<p role="func_signature"><code>percentile_cont</code> ( <code>fractions</code> <code>double precision[]</code> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>interval</code> ) → <code>interval[]</code></p>
<p>Computes multiple continuous percentiles. The result is an array of the same dimensions as the <code>fractions</code> parameter, with each non-null element replaced by the (possibly interpolated) value corresponding to that percentile.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>percentile_disc</code> ( <code>fraction</code> <code>double precision</code> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>anyelement</code> ) → <code>anyelement</code></p>
<p>Computes the <em>discrete percentile</em>, the first value within the ordered set of aggregated argument values whose position in the ordering equals or exceeds the specified <code>fraction</code>. The aggregated argument must be of a sortable type.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>percentile_disc</code> ( <code>fractions</code> <code>double precision[]</code> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <code>anyelement</code> ) → <code>anyarray</code></p>
<p>Computes multiple discrete percentiles. The result is an array of the same dimensions as the <code>fractions</code> parameter, with each non-null element replaced by the input value corresponding to that percentile. The aggregated argument must be of a sortable type.</p></td>
<td>No</td>
</tr>
</tbody>
</table>

Each of the “hypothetical-set” aggregates listed in [Hypothetical-Set Aggregate Functions](#functions-hypothetical-table) is associated with a window function of the same name defined in [Window Functions](functions-window.md). In each case, the aggregate's result is the value that the associated window function would have returned for the “hypothetical” row constructed from *args*, if such a row had been added to the sorted group of rows represented by the *sorted_args*. For each of these functions, the list of direct arguments given in *args* must match the number and types of the aggregated arguments given in *sorted_args*. Unlike most built-in aggregates, these aggregates are not strict, that is they do not drop input rows containing nulls. Null values sort according to the rule specified in the `ORDER BY` clause.

<a id="functions-hypothetical-table"></a>

**Hypothetical-Set Aggregate Functions**

<table>
<colgroup>
<col style="width: 90%" />
<col style="width: 9%" />
</colgroup>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p></th>
<th>Partial Mode</th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>rank</code> ( <em>args</em> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <em>sorted_args</em> ) → <code>bigint</code></p>
<p>Computes the rank of the hypothetical row, with gaps; that is, the row number of the first row in its peer group.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>dense_rank</code> ( <em>args</em> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <em>sorted_args</em> ) → <code>bigint</code></p>
<p>Computes the rank of the hypothetical row, without gaps; this function effectively counts peer groups.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>percent_rank</code> ( <em>args</em> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <em>sorted_args</em> ) → <code>double precision</code></p>
<p>Computes the relative rank of the hypothetical row, that is (<code>rank</code> - 1) / (total rows - 1). The value thus ranges from 0 to 1 inclusive.</p></td>
<td>No</td>
</tr>
<tr>
<td><p role="func_signature"><code>cume_dist</code> ( <em>args</em> ) <code>WITHIN GROUP</code> ( <code>ORDER BY</code> <em>sorted_args</em> ) → <code>double precision</code></p>
<p>Computes the cumulative distribution, that is (number of rows preceding or peers with hypothetical row) / (total rows). The value thus ranges from 1/<code>N</code> to 1.</p></td>
<td>No</td>
</tr>
</tbody>
</table>

<a id="functions-grouping-table"></a>

**Grouping Operations**

<table>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>GROUPING</code> ( <em>group_by_expression(s)</em> ) → <code>integer</code></p>
<p>Returns a bit mask indicating which <code>GROUP BY</code> expressions are not included in the current grouping set. Bits are assigned with the rightmost argument corresponding to the least-significant bit; each bit is 0 if the corresponding expression is included in the grouping criteria of the grouping set generating the current result row, and 1 if it is not included.</p></td>
</tr>
</tbody>
</table>

The grouping operations shown in [Grouping Operations](#functions-grouping-table) are used in conjunction with grouping sets (see [GROUPING SETS, CUBE, and ROLLUP](../queries/queries-table-expressions.md#queries-grouping-sets)) to distinguish result rows. The arguments to the `GROUPING` function are not actually evaluated, but they must exactly match expressions given in the `GROUP BY` clause of the associated query level. For example:

    => SELECT * FROM items_sold;
     make  | model | sales
    -------+-------+-------
     Foo   | GT    |  10
     Foo   | Tour  |  20
     Bar   | City  |  15
     Bar   | Sport |  5
    (4 rows)

    => SELECT make, model, GROUPING(make,model), sum(sales) FROM items_sold GROUP BY ROLLUP(make,model);
     make  | model | grouping | sum
    -------+-------+----------+-----
     Foo   | GT    |        0 | 10
     Foo   | Tour  |        0 | 20
     Bar   | City  |        0 | 15
     Bar   | Sport |        0 | 5
     Foo   |       |        1 | 30
     Bar   |       |        1 | 20
           |       |        3 | 50
    (7 rows)

Here, the `grouping` value `0` in the first four rows shows that those have been grouped normally, over both the grouping columns. The value `1` indicates that `model` was not grouped by in the next-to-last two rows, and the value `3` indicates that neither `make` nor `model` was grouped by in the last row (which therefore is an aggregate over all the input rows).

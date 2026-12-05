<a id="functions-math"></a>

# Mathematical Functions and Operators

Mathematical operators are provided for many PostgreSQL types. For types without standard mathematical conventions (e.g., date/time types) we describe the actual behavior in subsequent sections.

[Mathematical Operators](#functions-math-op-table) shows the mathematical operators that are available for the standard numeric types. Unless otherwise noted, operators shown as accepting *numeric_type* are available for all the types `smallint`, `integer`, `bigint`, `numeric`, `real`, and `double precision`. Operators shown as accepting *integral_type* are available for the types `smallint`, `integer`, and `bigint`. Except where noted, each form of an operator returns the same data type as its argument(s). Calls involving multiple argument data types, such as `integer` `+` `numeric`, are resolved by using the type appearing later in these lists.

The behavior of bitwise shifting, both left and right, has platform-dependent behavior both in cases of left shifting that results in a signed overflow and in cases of the results of shifting by more bits than exist in the type or from shifting by a negative value.

<a id="functions-math-op-table"></a>

**Mathematical Operators**

<table>
<thead>
<tr>
<th><p role="func_signature">Operator</p>
<p>Description</p>
<p>Example(s)</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><em>numeric_type</em> <code>+</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Addition</p>
<p><code>2 + 3</code> → <code>5</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>+</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Unary plus (no operation)</p>
<p><code>+ 3.5</code> → <code>3.5</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>numeric_type</em> <code>-</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Subtraction</p>
<p><code>2 - 3</code> → <code>-1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>-</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Negation</p>
<p><code>- (-4)</code> → <code>4</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>numeric_type</em> <code>*</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Multiplication</p>
<p><code>2 * 3</code> → <code>6</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>numeric_type</em> <code>/</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Division (for integral types, division truncates the result towards zero)</p>
<p><code>5.0 / 2</code> → <code>2.5000000000000000</code></p>
<p><code>5 / 2</code> → <code>2</code></p>
<p><code>(-5) / 2</code> → <code>-2</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>numeric_type</em> <code>%</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Modulo (remainder); available for <code>smallint</code>, <code>integer</code>, <code>bigint</code>, and <code>numeric</code></p>
<p><code>5 % 4</code> → <code>1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>numeric</code> <code>^</code> <code>numeric</code> → <code>numeric</code></p>
<p role="func_signature"><code>double precision</code> <code>^</code> <code>double precision</code> → <code>double precision</code></p>
<p>Exponentiation</p>
<p><code>2 ^ 3</code> → <code>8</code></p>
<p>Unlike typical mathematical practice, multiple uses of <code>^</code> will associate left to right by default:</p>
<p><code>2 ^ 3 ^ 3</code> → <code>512</code></p>
<p><code>2 ^ (3 ^ 3)</code> → <code>134217728</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>|/</code> <code>double precision</code> → <code>double precision</code></p>
<p>Square root</p>
<p><code>|/ 25.0</code> → <code>5</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>||/</code> <code>double precision</code> → <code>double precision</code></p>
<p>Cube root</p>
<p><code>||/ 64.0</code> → <code>4</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>@</code> <em>numeric_type</em> → <code>numeric_type</code></p>
<p>Absolute value</p>
<p><code>@ -5.0</code> → <code>5.0</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>integral_type</em> <code>&amp;</code> <em>integral_type</em> → <code>integral_type</code></p>
<p>Bitwise AND</p>
<p><code>91 &amp; 15</code> → <code>11</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>integral_type</em> <code>|</code> <em>integral_type</em> → <code>integral_type</code></p>
<p>Bitwise OR</p>
<p><code>32 | 3</code> → <code>35</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>integral_type</em> <code>#</code> <em>integral_type</em> → <code>integral_type</code></p>
<p>Bitwise exclusive OR</p>
<p><code>17 # 5</code> → <code>20</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>~</code> <em>integral_type</em> → <code>integral_type</code></p>
<p>Bitwise NOT</p>
<p><code>~1</code> → <code>-2</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>integral_type</em> <code>&lt;&lt;</code> <code>integer</code> → <code>integral_type</code></p>
<p>Bitwise shift left</p>
<p><code>1 &lt;&lt; 4</code> → <code>16</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><em>integral_type</em> <code>&gt;&gt;</code> <code>integer</code> → <code>integral_type</code></p>
<p>Bitwise shift right</p>
<p><code>8 &gt;&gt; 2</code> → <code>2</code></p></td>
</tr>
</tbody>
</table>

[Mathematical Functions](#functions-math-func-table) shows the available mathematical functions. Many of these functions are provided in multiple forms with different argument types. Except where noted, any given form of a function returns the same data type as its argument(s); cross-type cases are resolved in the same way as explained above for operators. The functions working with `double precision` data are mostly implemented on top of the host system's C library; accuracy and behavior in boundary cases can therefore vary depending on the host system.

<a id="functions-math-func-table"></a>

**Mathematical Functions**

<table>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p>
<p>Example(s)</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>abs</code> ( <em>numeric_type</em> ) → <code>numeric_type</code></p>
<p>Absolute value</p>
<p><code>abs(-17.4)</code> → <code>17.4</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>cbrt</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Cube root</p>
<p><code>cbrt(64.0)</code> → <code>4</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>ceil</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>ceil</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Nearest integer greater than or equal to argument</p>
<p><code>ceil(42.2)</code> → <code>43</code></p>
<p><code>ceil(-42.8)</code> → <code>-42</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>ceiling</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>ceiling</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Nearest integer greater than or equal to argument (same as <code>ceil</code>)</p>
<p><code>ceiling(95.3)</code> → <code>96</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>degrees</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Converts radians to degrees</p>
<p><code>degrees(0.5)</code> → <code>28.64788975654116</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>div</code> ( <code>y</code> <code>numeric</code>, <code>x</code> <code>numeric</code> ) → <code>numeric</code></p>
<p>Integer quotient of <code>y</code>/<code>x</code> (truncates towards zero)</p>
<p><code>div(9, 4)</code> → <code>2</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>erf</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Error function</p>
<p><code>erf(1.0)</code> → <code>0.8427007929497149</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>erfc</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Complementary error function (<code>1 - erf(x)</code>, without loss of precision for large inputs)</p>
<p><code>erfc(1.0)</code> → <code>0.15729920705028513</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>exp</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>exp</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Exponential (<code>e</code> raised to the given power)</p>
<p><code>exp(1.0)</code> → <code>2.7182818284590452</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><a id="function-factorial"></a><code>factorial</code> ( <code>bigint</code> ) → <code>numeric</code></p>
<p>Factorial</p>
<p><code>factorial(5)</code> → <code>120</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>floor</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>floor</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Nearest integer less than or equal to argument</p>
<p><code>floor(42.8)</code> → <code>42</code></p>
<p><code>floor(-42.8)</code> → <code>-43</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>gamma</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Gamma function</p>
<p><code>gamma(0.5)</code> → <code>1.772453850905516</code></p>
<p><code>gamma(6)</code> → <code>120</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>gcd</code> ( <em>numeric_type</em>, <em>numeric_type</em> ) → <code>numeric_type</code></p>
<p>Greatest common divisor (the largest positive number that divides both inputs with no remainder); returns <code>0</code> if both inputs are zero; available for <code>integer</code>, <code>bigint</code>, and <code>numeric</code></p>
<p><code>gcd(1071, 462)</code> → <code>21</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>lcm</code> ( <em>numeric_type</em>, <em>numeric_type</em> ) → <code>numeric_type</code></p>
<p>Least common multiple (the smallest strictly positive number that is an integral multiple of both inputs); returns <code>0</code> if either input is zero; available for <code>integer</code>, <code>bigint</code>, and <code>numeric</code></p>
<p><code>lcm(1071, 462)</code> → <code>23562</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>lgamma</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Natural logarithm of the absolute value of the gamma function</p>
<p><code>lgamma(1000)</code> → <code>5905.220423209181</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>ln</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>ln</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Natural logarithm</p>
<p><code>ln(2.0)</code> → <code>0.6931471805599453</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>log</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>log</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Base 10 logarithm</p>
<p><code>log(100)</code> → <code>2</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>log10</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>log10</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Base 10 logarithm (same as <code>log</code>)</p>
<p><code>log10(1000)</code> → <code>3</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>log</code> ( <code>b</code> <code>numeric</code>, <code>x</code> <code>numeric</code> ) → <code>numeric</code></p>
<p>Logarithm of <code>x</code> to base <code>b</code></p>
<p><code>log(2.0, 64.0)</code> → <code>6.0000000000000000</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>min_scale</code> ( <code>numeric</code> ) → <code>integer</code></p>
<p>Minimum scale (number of fractional decimal digits) needed to represent the supplied value precisely</p>
<p><code>min_scale(8.4100)</code> → <code>2</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>mod</code> ( <code>y</code> <em>numeric_type</em>, <code>x</code> <em>numeric_type</em> ) → <code>numeric_type</code></p>
<p>Remainder of <code>y</code>/<code>x</code>; available for <code>smallint</code>, <code>integer</code>, <code>bigint</code>, and <code>numeric</code></p>
<p><code>mod(9, 4)</code> → <code>1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>pi</code> ( ) → <code>double precision</code></p>
<p>Approximate value of <span class="symbol_font" role="symbol_font">π</span></p>
<p><code>pi()</code> → <code>3.141592653589793</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>power</code> ( <code>a</code> <code>numeric</code>, <code>b</code> <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>power</code> ( <code>a</code> <code>double precision</code>, <code>b</code> <code>double precision</code> ) → <code>double precision</code></p>
<p><code>a</code> raised to the power of <code>b</code></p>
<p><code>power(9, 3)</code> → <code>729</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>radians</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Converts degrees to radians</p>
<p><code>radians(45.0)</code> → <code>0.7853981633974483</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>round</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>round</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Rounds to nearest integer. For <code>numeric</code>, ties are broken by rounding away from zero. For <code>double precision</code>, the tie-breaking behavior is platform dependent, but “round to nearest even” is the most common rule.</p>
<p><code>round(42.4)</code> → <code>42</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>round</code> ( <code>v</code> <code>numeric</code>, <code>s</code> <code>integer</code> ) → <code>numeric</code></p>
<p>Rounds <code>v</code> to <code>s</code> decimal places. Ties are broken by rounding away from zero.</p>
<p><code>round(42.4382, 2)</code> → <code>42.44</code></p>
<p><code>round(1234.56, -1)</code> → <code>1230</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>scale</code> ( <code>numeric</code> ) → <code>integer</code></p>
<p>Scale of the argument (the number of decimal digits in the fractional part)</p>
<p><code>scale(8.4100)</code> → <code>4</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>sign</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>sign</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Sign of the argument (-1, 0, or +1)</p>
<p><code>sign(-8.4)</code> → <code>-1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>sqrt</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>sqrt</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Square root</p>
<p><code>sqrt(2)</code> → <code>1.4142135623730951</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>trim_scale</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p>Reduces the value's scale (number of fractional decimal digits) by removing trailing zeroes</p>
<p><code>trim_scale(8.4100)</code> → <code>8.41</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>trunc</code> ( <code>numeric</code> ) → <code>numeric</code></p>
<p role="func_signature"><code>trunc</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Truncates to integer (towards zero)</p>
<p><code>trunc(42.8)</code> → <code>42</code></p>
<p><code>trunc(-42.8)</code> → <code>-42</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>trunc</code> ( <code>v</code> <code>numeric</code>, <code>s</code> <code>integer</code> ) → <code>numeric</code></p>
<p>Truncates <code>v</code> to <code>s</code> decimal places</p>
<p><code>trunc(42.4382, 2)</code> → <code>42.43</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>width_bucket</code> ( <code>operand</code> <code>numeric</code>, <code>low</code> <code>numeric</code>, <code>high</code> <code>numeric</code>, <code>count</code> <code>integer</code> ) → <code>integer</code></p>
<p role="func_signature"><code>width_bucket</code> ( <code>operand</code> <code>double precision</code>, <code>low</code> <code>double precision</code>, <code>high</code> <code>double precision</code>, <code>count</code> <code>integer</code> ) → <code>integer</code></p>
<p>Returns the number of the bucket in which <code>operand</code> falls in a histogram having <code>count</code> equal-width buckets spanning the range <code>low</code> to <code>high</code>. The buckets have inclusive lower bounds and exclusive upper bounds. Returns <code>0</code> for an input less than <code>low</code>, or <code>count+1</code> for an input greater than or equal to <code>high</code>. If <code>low</code> &gt; <code>high</code>, the behavior is mirror-reversed, with bucket <code>1</code> now being the one just below <code>low</code>, and the inclusive bounds now being on the upper side.</p>
<p><code>width_bucket(5.35, 0.024, 10.06, 5)</code> → <code>3</code></p>
<p><code>width_bucket(9, 10, 0, 10)</code> → <code>2</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>width_bucket</code> ( <code>operand</code> <code>anycompatible</code>, <code>thresholds</code> <code>anycompatiblearray</code> ) → <code>integer</code></p>
<p>Returns the number of the bucket in which <code>operand</code> falls given an array listing the inclusive lower bounds of the buckets. Returns <code>0</code> for an input less than the first lower bound. <code>operand</code> and the array elements can be of any type having standard comparison operators. The <code>thresholds</code> array <em>must be sorted</em>, smallest first, or unexpected results will be obtained.</p>
<p><code>width_bucket(now(), array['yesterday', 'today', 'tomorrow']::timestamptz[])</code> → <code>2</code></p></td>
</tr>
</tbody>
</table>

[Random Functions](#functions-math-random-table) shows functions for generating random numbers.

<a id="functions-math-random-table"></a>

**Random Functions**

<table>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p>
<p>Example(s)</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>random</code> ( ) → <code>double precision</code></p>
<p>Returns a random value in the range 0.0 &lt;= x &lt; 1.0</p>
<p><code>random()</code> → <code>0.897124072839091</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>random</code> ( <code>min</code> <code>integer</code>, <code>max</code> <code>integer</code> ) → <code>integer</code></p>
<p role="func_signature"><code>random</code> ( <code>min</code> <code>bigint</code>, <code>max</code> <code>bigint</code> ) → <code>bigint</code></p>
<p role="func_signature"><code>random</code> ( <code>min</code> <code>numeric</code>, <code>max</code> <code>numeric</code> ) → <code>numeric</code></p>
<p>Returns a random value in the range <code>min</code> &lt;= x &lt;= <code>max</code>. For type <code>numeric</code>, the result will have the same number of fractional decimal digits as <code>min</code> or <code>max</code>, whichever has more.</p>
<p><code>random(1, 10)</code> → <code>7</code></p>
<p><code>random(-0.499, 0.499)</code> → <code>0.347</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>random_normal</code> ( [ <code>mean</code> <code>double precision</code> [, <code>stddev</code> <code>double precision</code> ]] ) → <code>double precision</code></p>
<p>Returns a random value from the normal distribution with the given parameters; <code>mean</code> defaults to 0.0 and <code>stddev</code> defaults to 1.0</p>
<p><code>random_normal(0.0, 1.0)</code> → <code>0.051285419</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><a id="function-setseed"></a><code>setseed</code> ( <code>double precision</code> ) → <code>void</code></p>
<p>Sets the seed for subsequent <code>random()</code> and <code>random_normal()</code> calls; argument must be between -1.0 and 1.0, inclusive</p>
<p><code>setseed(0.12345)</code></p></td>
</tr>
</tbody>
</table>

The `random()` and `random_normal()` functions listed in [Random Functions](#functions-math-random-table) and [Date/Time Functions](functions-datetime.md#functions-datetime-table) use a deterministic pseudo-random number generator. It is fast but not suitable for cryptographic applications; see the [pgcrypto](../../appendixes/contrib/pgcrypto.md) module for a more secure alternative. If `setseed()` is called, the series of results of subsequent calls to these functions in the current session can be repeated by re-issuing `setseed()` with the same argument. Without any prior `setseed()` call in the same session, the first call to any of these functions obtains a seed from a platform-dependent source of random bits.

[Trigonometric Functions](#functions-math-trig-table) shows the available trigonometric functions. Each of these functions comes in two variants, one that measures angles in radians and one that measures angles in degrees.

<a id="functions-math-trig-table"></a>

**Trigonometric Functions**

<table>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p>
<p>Example(s)</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>acos</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse cosine, result in radians</p>
<p><code>acos(1)</code> → <code>0</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>acosd</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse cosine, result in degrees</p>
<p><code>acosd(0.5)</code> → <code>60</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>asin</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse sine, result in radians</p>
<p><code>asin(1)</code> → <code>1.5707963267948966</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>asind</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse sine, result in degrees</p>
<p><code>asind(0.5)</code> → <code>30</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>atan</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse tangent, result in radians</p>
<p><code>atan(1)</code> → <code>0.7853981633974483</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>atand</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse tangent, result in degrees</p>
<p><code>atand(1)</code> → <code>45</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>atan2</code> ( <code>y</code> <code>double precision</code>, <code>x</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse tangent of <code>y</code>/<code>x</code>, result in radians</p>
<p><code>atan2(1, 0)</code> → <code>1.5707963267948966</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>atan2d</code> ( <code>y</code> <code>double precision</code>, <code>x</code> <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse tangent of <code>y</code>/<code>x</code>, result in degrees</p>
<p><code>atan2d(1, 0)</code> → <code>90</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>cos</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Cosine, argument in radians</p>
<p><code>cos(0)</code> → <code>1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>cosd</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Cosine, argument in degrees</p>
<p><code>cosd(60)</code> → <code>0.5</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>cot</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Cotangent, argument in radians</p>
<p><code>cot(0.5)</code> → <code>1.830487721712452</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>cotd</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Cotangent, argument in degrees</p>
<p><code>cotd(45)</code> → <code>1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>sin</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Sine, argument in radians</p>
<p><code>sin(1)</code> → <code>0.8414709848078965</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>sind</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Sine, argument in degrees</p>
<p><code>sind(30)</code> → <code>0.5</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>tan</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Tangent, argument in radians</p>
<p><code>tan(1)</code> → <code>1.5574077246549023</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>tand</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Tangent, argument in degrees</p>
<p><code>tand(45)</code> → <code>1</code></p></td>
</tr>
</tbody>
</table>

> [!NOTE]
> Another way to work with angles measured in degrees is to use the unit transformation functions `radians()` and `degrees()` shown earlier. However, using the degree-based trigonometric functions is preferred, as that way avoids round-off error for special cases such as `sind(30)`.

[Hyperbolic Functions](#functions-math-hyp-table) shows the available hyperbolic functions.

<a id="functions-math-hyp-table"></a>

**Hyperbolic Functions**

<table>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p>
<p>Example(s)</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>sinh</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Hyperbolic sine</p>
<p><code>sinh(1)</code> → <code>1.1752011936438014</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>cosh</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Hyperbolic cosine</p>
<p><code>cosh(0)</code> → <code>1</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>tanh</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Hyperbolic tangent</p>
<p><code>tanh(1)</code> → <code>0.7615941559557649</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>asinh</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse hyperbolic sine</p>
<p><code>asinh(1)</code> → <code>0.881373587019543</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>acosh</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse hyperbolic cosine</p>
<p><code>acosh(1)</code> → <code>0</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>atanh</code> ( <code>double precision</code> ) → <code>double precision</code></p>
<p>Inverse hyperbolic tangent</p>
<p><code>atanh(0.5)</code> → <code>0.5493061443340548</code></p></td>
</tr>
</tbody>
</table>

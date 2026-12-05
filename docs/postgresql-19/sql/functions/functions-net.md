<a id="functions-net"></a>

# Network Address Functions and Operators

The IP network address types, `cidr` and `inet`, support the usual comparison operators shown in [Comparison Operators](functions-comparison.md#functions-comparison-op-table) as well as the specialized operators and functions shown in [IP Address Operators](#cidr-inet-operators-table) and [IP Address Functions](#cidr-inet-functions-table).

Any `cidr` value can be cast to `inet` implicitly; therefore, the operators and functions shown below as operating on `inet` also work on `cidr` values. (Where there are separate functions for `inet` and `cidr`, it is because the behavior should be different for the two cases.) Also, it is permitted to cast an `inet` value to `cidr`. When this is done, any bits to the right of the netmask are silently zeroed to create a valid `cidr` value.

<a id="cidr-inet-operators-table"></a>

**IP Address Operators**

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
<td><p role="func_signature"><code>inet</code> <code>&lt;&lt;</code> <code>inet</code> → <code>boolean</code></p>
<p>Is subnet strictly contained by subnet? This operator, and the next four, test for subnet inclusion. They consider only the network parts of the two addresses (ignoring any bits to the right of the netmasks) and determine whether one network is identical to or a subnet of the other.</p>
<p><code>inet '192.168.1.5' &lt;&lt; inet '192.168.1/24'</code> → <code>t</code></p>
<p><code>inet '192.168.0.5' &lt;&lt; inet '192.168.1/24'</code> → <code>f</code></p>
<p><code>inet '192.168.1/24' &lt;&lt; inet '192.168.1/24'</code> → <code>f</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>&lt;&lt;=</code> <code>inet</code> → <code>boolean</code></p>
<p>Is subnet contained by or equal to subnet?</p>
<p><code>inet '192.168.1/24' &lt;&lt;= inet '192.168.1/24'</code> → <code>t</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>&gt;&gt;</code> <code>inet</code> → <code>boolean</code></p>
<p>Does subnet strictly contain subnet?</p>
<p><code>inet '192.168.1/24' &gt;&gt; inet '192.168.1.5'</code> → <code>t</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>&gt;&gt;=</code> <code>inet</code> → <code>boolean</code></p>
<p>Does subnet contain or equal subnet?</p>
<p><code>inet '192.168.1/24' &gt;&gt;= inet '192.168.1/24'</code> → <code>t</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>&amp;&amp;</code> <code>inet</code> → <code>boolean</code></p>
<p>Does either subnet contain or equal the other?</p>
<p><code>inet '192.168.1/24' &amp;&amp; inet '192.168.1.80/28'</code> → <code>t</code></p>
<p><code>inet '192.168.1/24' &amp;&amp; inet '192.168.2.0/28'</code> → <code>f</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>~</code> <code>inet</code> → <code>inet</code></p>
<p>Computes bitwise NOT.</p>
<p><code>~ inet '192.168.1.6'</code> → <code>63.87.254.249</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>&amp;</code> <code>inet</code> → <code>inet</code></p>
<p>Computes bitwise AND.</p>
<p><code>inet '192.168.1.6' &amp; inet '0.0.0.255'</code> → <code>0.0.0.6</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>|</code> <code>inet</code> → <code>inet</code></p>
<p>Computes bitwise OR.</p>
<p><code>inet '192.168.1.6' | inet '0.0.0.255'</code> → <code>192.168.1.255</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>+</code> <code>bigint</code> → <code>inet</code></p>
<p>Adds an offset to an address.</p>
<p><code>inet '192.168.1.6' + 25</code> → <code>192.168.1.31</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>bigint</code> <code>+</code> <code>inet</code> → <code>inet</code></p>
<p>Adds an offset to an address.</p>
<p><code>200 + inet '::ffff:fff0:1'</code> → <code>::ffff:255.240.0.201</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>-</code> <code>bigint</code> → <code>inet</code></p>
<p>Subtracts an offset from an address.</p>
<p><code>inet '192.168.1.43' - 36</code> → <code>192.168.1.7</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet</code> <code>-</code> <code>inet</code> → <code>bigint</code></p>
<p>Computes the difference of two addresses.</p>
<p><code>inet '192.168.1.43' - inet '192.168.1.19'</code> → <code>24</code></p>
<p><code>inet '::1' - inet '::ffff:1'</code> → <code>-4294901760</code></p></td>
</tr>
</tbody>
</table>

<a id="cidr-inet-functions-table"></a>

**IP Address Functions**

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
<td><p role="func_signature"><code>abbrev</code> ( <code>inet</code> ) → <code>text</code></p>
<p>Creates an abbreviated display format as text. (The result is the same as the <code>inet</code> output function produces; it is “abbreviated” only in comparison to the result of an explicit cast to <code>text</code>, which for historical reasons will never suppress the netmask part.)</p>
<p><code>abbrev(inet '10.1.0.0/32')</code> → <code>10.1.0.0</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>abbrev</code> ( <code>cidr</code> ) → <code>text</code></p>
<p>Creates an abbreviated display format as text. (The abbreviation consists of dropping all-zero octets to the right of the netmask; more examples are in <a href="../datatype/datatype-net-types.md#datatype-net-cidr-table">cidr Type Input Examples</a>.)</p>
<p><code>abbrev(cidr '10.1.0.0/16')</code> → <code>10.1/16</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>broadcast</code> ( <code>inet</code> ) → <code>inet</code></p>
<p>Computes the broadcast address for the address's network.</p>
<p><code>broadcast(inet '192.168.1.5/24')</code> → <code>192.168.1.255/24</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>family</code> ( <code>inet</code> ) → <code>integer</code></p>
<p>Returns the address's family: <code>4</code> for IPv4, <code>6</code> for IPv6.</p>
<p><code>family(inet '::1')</code> → <code>6</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>host</code> ( <code>inet</code> ) → <code>text</code></p>
<p>Returns the IP address as text, ignoring the netmask.</p>
<p><code>host(inet '192.168.1.0/24')</code> → <code>192.168.1.0</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>hostmask</code> ( <code>inet</code> ) → <code>inet</code></p>
<p>Computes the host mask for the address's network.</p>
<p><code>hostmask(inet '192.168.23.20/30')</code> → <code>0.0.0.3</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet_merge</code> ( <code>inet</code>, <code>inet</code> ) → <code>cidr</code></p>
<p>Computes the smallest network that includes both of the given networks.</p>
<p><code>inet_merge(inet '192.168.1.5/24', inet '192.168.2.5/24')</code> → <code>192.168.0.0/22</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>inet_same_family</code> ( <code>inet</code>, <code>inet</code> ) → <code>boolean</code></p>
<p>Tests whether the addresses belong to the same IP family.</p>
<p><code>inet_same_family(inet '192.168.1.5/24', inet '::1')</code> → <code>f</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>masklen</code> ( <code>inet</code> ) → <code>integer</code></p>
<p>Returns the netmask length in bits.</p>
<p><code>masklen(inet '192.168.1.5/24')</code> → <code>24</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>netmask</code> ( <code>inet</code> ) → <code>inet</code></p>
<p>Computes the network mask for the address's network.</p>
<p><code>netmask(inet '192.168.1.5/24')</code> → <code>255.255.255.0</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>network</code> ( <code>inet</code> ) → <code>cidr</code></p>
<p>Returns the network part of the address, zeroing out whatever is to the right of the netmask. (This is equivalent to casting the value to <code>cidr</code>.)</p>
<p><code>network(inet '192.168.1.5/24')</code> → <code>192.168.1.0/24</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>set_masklen</code> ( <code>inet</code>, <code>integer</code> ) → <code>inet</code></p>
<p>Sets the netmask length for an <code>inet</code> value. The address part does not change.</p>
<p><code>set_masklen(inet '192.168.1.5/24', 16)</code> → <code>192.168.1.5/16</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>set_masklen</code> ( <code>cidr</code>, <code>integer</code> ) → <code>cidr</code></p>
<p>Sets the netmask length for a <code>cidr</code> value. Address bits to the right of the new netmask are set to zero.</p>
<p><code>set_masklen(cidr '192.168.1.0/24', 16)</code> → <code>192.168.0.0/16</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>text</code> ( <code>inet</code> ) → <code>text</code></p>
<p>Returns the unabbreviated IP address and netmask length as text. (This has the same result as an explicit cast to <code>text</code>.)</p>
<p><code>text(inet '192.168.1.5')</code> → <code>192.168.1.5/32</code></p></td>
</tr>
</tbody>
</table>

> [!TIP]
> The `abbrev`, `host`, and `text` functions are primarily intended to offer alternative display formats for IP addresses.

The MAC address types, `macaddr` and `macaddr8`, support the usual comparison operators shown in [Comparison Operators](functions-comparison.md#functions-comparison-op-table) as well as the specialized functions shown in [MAC Address Functions](#macaddr-functions-table). In addition, they support the bitwise logical operators `~`, `&` and `|` (NOT, AND and OR), just as shown above for IP addresses.

<a id="macaddr-functions-table"></a>

**MAC Address Functions**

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
<td><p role="func_signature"><code>trunc</code> ( <code>macaddr</code> ) → <code>macaddr</code></p>
<p>Sets the last 3 bytes of the address to zero. The remaining prefix can be associated with a particular manufacturer (using data not included in PostgreSQL).</p>
<p><code>trunc(macaddr '12:34:56:78:90:ab')</code> → <code>12:34:56:00:00:00</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>trunc</code> ( <code>macaddr8</code> ) → <code>macaddr8</code></p>
<p>Sets the last 5 bytes of the address to zero. The remaining prefix can be associated with a particular manufacturer (using data not included in PostgreSQL).</p>
<p><code>trunc(macaddr8 '12:34:56:78:90:ab:cd:ef')</code> → <code>12:34:56:00:00:00:00:00</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>macaddr8_set7bit</code> ( <code>macaddr8</code> ) → <code>macaddr8</code></p>
<p>Sets the 7th bit of the address to one, creating what is known as modified EUI-64, for inclusion in an IPv6 address.</p>
<p><code>macaddr8_set7bit(macaddr8 '00:34:56:ab:cd:ef')</code> → <code>02:34:56:ff:fe:ab:cd:ef</code></p></td>
</tr>
</tbody>
</table>

DROP SCHEMA IF EXISTS nt CASCADE;
DROP PUBLICATION IF EXISTS pub1;
-- Objects whose stored node trees cover many node types (for the nodeToString/stringToNode corpus).
CREATE SCHEMA nt;
SET search_path = nt, public;
CREATE TYPE mood AS ENUM ('sad', 'ok', 'happy');
CREATE TYPE pair AS (a int, b text);
CREATE DOMAIN posint AS int CHECK (VALUE > 0) DEFAULT 1;
CREATE DOMAIN shorttext AS text COLLATE "C" CHECK (length(VALUE) < 10 AND VALUE <> 'x');
CREATE SEQUENCE s1;
CREATE TABLE t1 (
  id int PRIMARY KEY DEFAULT nextval('s1'),
  name text NOT NULL DEFAULT 'a b(c)\{}' || E'\n\t"q"',
  price numeric(10,2) DEFAULT 1.50 CHECK (price >= 0 AND price < 1e9),
  f8 float8 DEFAULT 1e-300 CHECK (f8 <> 'NaN'::float8),
  f4 real DEFAULT -0.0,
  ts timestamptz DEFAULT now(),
  d date DEFAULT CURRENT_DATE,
  tm time DEFAULT LOCALTIME(3),
  flag bool DEFAULT true,
  m mood DEFAULT 'ok',
  arr int[] DEFAULT ARRAY[1,2,3] CHECK (array_length(arr, 1) < 100),
  arr2 text[] DEFAULT '{}',
  j jsonb DEFAULT '{"a": [1, 2, {"b": null}]}',
  js json DEFAULT json_build_object('k', 1),
  b bit(4) DEFAULT B'1010',
  vb varbit DEFAULT X'F0',
  p pair DEFAULT ROW(1, 'x')::pair,
  iv interval DEFAULT '1 day 2 hours',
  u uuid DEFAULT '00000000-0000-0000-0000-000000000001',
  nm name DEFAULT current_user,
  big bigint DEFAULT -9223372036854775808,
  sm smallint DEFAULT -32768,
  g int GENERATED ALWAYS AS (id * 2 + 1) STORED,
  g2 text GENERATED ALWAYS AS (upper(name) || coalesce(nullif(name, ''), 'z')) VIRTUAL,
  ch "char" DEFAULT 'x',
  c3 char(3) DEFAULT 'ab',
  x text DEFAULT 'xml',
  CONSTRAINT c_case CHECK (CASE WHEN flag THEN price > 0 WHEN NOT flag THEN true ELSE price IS NULL END),
  CONSTRAINT c_in CHECK (m IN ('ok', 'happy') OR m IS DISTINCT FROM 'sad'),
  CONSTRAINT c_any CHECK (id = ANY (ARRAY[1, 2, 3]) OR id <> ALL ('{4,5}'::int[]) OR id > 5),
  CONSTRAINT c_bool CHECK ((flag IS TRUE) OR (flag IS NOT FALSE) OR (flag IS UNKNOWN)),
  CONSTRAINT c_like CHECK (name LIKE 'a%' OR name ILIKE '%B' OR name SIMILAR TO 'x*' OR name ~ '^q'),
  CONSTRAINT c_between CHECK (id BETWEEN 0 AND 1000000 AND id NOT BETWEEN SYMMETRIC -5 AND -1),
  CONSTRAINT c_row CHECK (ROW(id, name) IS NOT NULL AND (id, price) <> (0, 0)),
  CONSTRAINT c_minmax CHECK (GREATEST(id, 0) >= LEAST(id, 0)),
  CONSTRAINT c_coerce CHECK (id::text <> '' AND CAST(price AS int) >= 0 AND (j ->> 'a') IS DISTINCT FROM 'z'),
  CONSTRAINT c_sub CHECK ((arr)[1] IS NULL OR (arr)[1:2] IS NOT NULL),
  CONSTRAINT c_field CHECK ((p).a IS NULL OR (p).b <> ''),
  CONSTRAINT c_json CHECK (j IS JSON OBJECT AND js IS JSON WITH UNIQUE KEYS),
  CONSTRAINT c_collate CHECK (name COLLATE "C" > 'a')
);
CREATE INDEX t1_expr ON t1 (lower(name), (price * 2)) WHERE flag AND price > 0;
CREATE INDEX t1_inc ON t1 (id) INCLUDE (name) WHERE (j @> '{"a": 1}');
CREATE UNIQUE INDEX t1_coll ON t1 (name COLLATE "C" text_pattern_ops DESC NULLS FIRST) WHERE m <> 'sad';
CREATE TABLE t2 (id int REFERENCES t1, v text, w int DEFAULT 0, ts tsvector, r int4range DEFAULT '[1,5)');
CREATE STATISTICS st1 (dependencies) ON (lower(v)), (w + 1) FROM t2;
CREATE STATISTICS st2 ON id, (w * 2) FROM t2;
CREATE TABLE parted (k int, v text) PARTITION BY RANGE (k);
CREATE TABLE parted_1 PARTITION OF parted FOR VALUES FROM (MINVALUE) TO (100);
CREATE TABLE parted_2 PARTITION OF parted FOR VALUES FROM (100) TO (MAXVALUE);
CREATE TABLE plist (k text, v int) PARTITION BY LIST (lower(k));
CREATE TABLE plist_a PARTITION OF plist FOR VALUES IN ('a', 'b', NULL);
CREATE TABLE plist_d PARTITION OF plist DEFAULT;
CREATE TABLE phash (k int) PARTITION BY HASH (k);
CREATE TABLE phash_0 PARTITION OF phash FOR VALUES WITH (MODULUS 2, REMAINDER 0);

CREATE VIEW v_with AS
  WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r WHERE n < 10),
       m AS MATERIALIZED (SELECT id, name FROM t1),
       nm AS NOT MATERIALIZED (SELECT 1 AS one)
  SELECT r.n, m.name, nm.one FROM r LEFT JOIN m ON m.id = r.n CROSS JOIN nm;
CREATE FUNCTION f_search() RETURNS SETOF int LANGUAGE sql
  BEGIN ATOMIC
  WITH RECURSIVE r(n, p) AS (SELECT 1, 0 UNION ALL SELECT n + 1, n FROM r WHERE n < 5)
    SEARCH DEPTH FIRST BY n SET ord
    CYCLE n SET is_cycle USING path
  SELECT n FROM r ORDER BY ord;
  END;
CREATE VIEW v_window AS
  SELECT id, row_number() OVER w, rank() OVER (PARTITION BY m ORDER BY price DESC NULLS LAST),
         sum(price) OVER (ORDER BY id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW EXCLUDE TIES),
         avg(price) OVER (ORDER BY id RANGE BETWEEN 10 PRECEDING AND UNBOUNDED FOLLOWING),
         count(*) FILTER (WHERE flag) OVER (PARTITION BY d ORDER BY id GROUPS BETWEEN 1 PRECEDING AND 1 FOLLOWING),
         lag(name, 1, 'none') OVER w, first_value(id) OVER w
  FROM t1 WINDOW w AS (ORDER BY id);
CREATE FUNCTION f_agg() RETURNS void LANGUAGE sql BEGIN ATOMIC
  SELECT m, count(*), count(DISTINCT name), sum(price) FILTER (WHERE price > 1),
         string_agg(name, ',' ORDER BY name DESC), array_agg(id ORDER BY id) FILTER (WHERE id > 0),
         percentile_cont(0.5) WITHIN GROUP (ORDER BY price), mode() WITHIN GROUP (ORDER BY name),
         rank(3) WITHIN GROUP (ORDER BY id), GROUPING(m, d), json_agg(name), jsonb_object_agg(name, id),
         bool_and(flag), every(flag)
  FROM t1 GROUP BY GROUPING SETS ((m), (m, d), ()) HAVING count(*) > 1 ORDER BY 1 NULLS FIRST;
END;
CREATE VIEW v_rollup AS
  SELECT m, d, count(*) FROM t1 GROUP BY ROLLUP (m, d), CUBE (flag) ;
CREATE FUNCTION f_case() RETURNS void LANGUAGE sql BEGIN ATOMIC
  SELECT CASE m WHEN 'ok' THEN 1 WHEN 'sad' THEN 2 ELSE 3 END AS c1,
         CASE WHEN id > 1 THEN 'big' END AS c2,
         COALESCE(name, 'n'), NULLIF(id, 0), id IS NULL, id IS NOT NULL, NOT flag, flag AND id > 0 OR price < 1,
         (SELECT max(id) FROM t2) AS sub, EXISTS (SELECT 1 FROM t2 WHERE t2.id = t1.id) AS ex,
         id IN (SELECT id FROM t2), id = ANY (SELECT id FROM t2), ARRAY(SELECT id FROM t2),
         (id, name) = (SELECT id, v FROM t2 LIMIT 1), price::int, name::varchar(5), $$it's$$,
         ' leading', '(paren)', '{brace}', '"', '<>', '1abc', '-1', '+.5', E'back\\slash', 'ünïcödé',
         1.5e10, -1.5, 123456789012345678901234567890, 0.000001, -2147483648, 2147483648, 'NaN'::numeric,
         'Infinity'::float8, '-Infinity'::float8, 1e308::float8, 2.5::float4, 1::int2, 1::oid, 'x'::"char",
         CURRENT_TIMESTAMP, CURRENT_TIME(2), LOCALTIMESTAMP, CURRENT_ROLE, SESSION_USER, CURRENT_CATALOG,
         CURRENT_SCHEMA, USER, SYSTEM_USER, B'101' | B'010', X'1F', interval '1' year, 'a' || 1,
         row(1, 'a', null), (p).*, t1.*, collation for (name), name COLLATE "POSIX",
         id::numeric(5,1), substring(name from 1 for 2), position('a' in name), trim(both 'x' from name),
         overlay(name placing 'x' from 1), extract(year from ts), ts AT TIME ZONE 'UTC', normalize(name),
         name IS NFC NORMALIZED, current_setting('work_mem'), now() - interval '1 day', id % 3, @ -id, ~id
  FROM t1;
END;
CREATE VIEW v_json AS
  SELECT JSON_OBJECT('a': id, 'b': name ABSENT ON NULL WITH UNIQUE KEYS RETURNING jsonb),
         JSON_ARRAY(id, name NULL ON NULL), JSON_ARRAY(SELECT id FROM t2) AS ja2,
         JSON_EXISTS(j, '$.a' ERROR ON ERROR), JSON_VALUE(j, '$.a[0]' RETURNING int DEFAULT 0 ON EMPTY),
         JSON_QUERY(j, '$.a' WITH WRAPPER KEEP QUOTES NULL ON ERROR), JSON(js), JSON_SCALAR(id),
         JSON_SERIALIZE(j RETURNING bytea), js IS JSON ARRAY AS isarr, j -> 'a' AS ja3, j #> '{a,0}' AS ja4
  FROM t1;
CREATE VIEW v_jsonagg AS SELECT JSON_OBJECTAGG(name: id), JSON_ARRAYAGG(id ORDER BY id RETURNING jsonb) AS ja FROM t1;
CREATE VIEW v_jsontable AS
  SELECT jt.* FROM t1, JSON_TABLE(j, '$.a[*]' AS root COLUMNS (
      ord FOR ORDINALITY, v int PATH '$' DEFAULT 0 ON EMPTY, s text FORMAT JSON PATH '$' OMIT QUOTES,
      e bool EXISTS PATH '$.b',
      NESTED PATH '$.b[*]' AS nb COLUMNS (x int PATH '$')) ERROR ON ERROR) jt;
CREATE VIEW v_joins AS
  SELECT a.id, b.v, c.k FROM t1 a
    JOIN t2 b USING (id)
    FULL JOIN parted c ON c.k = a.id
    NATURAL LEFT JOIN (SELECT 1 AS w) z
    LEFT JOIN LATERAL (SELECT a.id + 1 AS q) l ON true
    LEFT JOIN t2 AS b2 (bid, bv) ON bid = a.id AND bv IS NOT NULL
  WHERE a.id > 0 ORDER BY a.id USING >, b.v DESC LIMIT 10 OFFSET 5;
CREATE VIEW v_funcs AS
  SELECT * FROM generate_series(1, 10) WITH ORDINALITY AS g(x, o),
       ROWS FROM (generate_series(1, 2), unnest(ARRAY['a','b'])) AS r(a, b),
       unnest(ARRAY[1,2], ARRAY['x','y']) u(p, q),
       (VALUES (1, 'one'), (2, 'two')) AS v(n, s),
       t2 TABLESAMPLE BERNOULLI (50) REPEATABLE (1)
  WHERE x > 1;
CREATE VIEW v_setops AS
  SELECT id FROM t1 UNION SELECT id FROM t2 INTERSECT ALL SELECT 1 EXCEPT SELECT 2;
CREATE VIEW v_distinct AS
  SELECT DISTINCT ON (m) m, id FROM t1 ORDER BY m, id DESC FETCH FIRST 3 ROWS WITH TIES;
CREATE VIEW v_lock AS SELECT id FROM t1 FOR UPDATE OF t1 SKIP LOCKED;
CREATE VIEW v_lock2 AS SELECT id FROM t1 FOR KEY SHARE NOWAIT;
CREATE VIEW v_check WITH (security_barrier, check_option = cascaded) AS SELECT * FROM t1 WHERE id > 0;
CREATE VIEW v_rec (n) AS VALUES (1), (2);
CREATE RECURSIVE VIEW v_recursive (n) AS VALUES (1) UNION ALL SELECT n + 1 FROM v_recursive WHERE n < 100;
CREATE VIEW v_params AS SELECT id FROM t1 WHERE name = current_setting('application_name');
CREATE VIEW v_srf AS SELECT generate_series(1, id), unnest(arr) FROM t1;
CREATE VIEW v_typed AS SELECT '1'::int + 2 AS i, 'a'::text || 'b' AS t, 1::numeric / 3 AS n, (1, 2)::pair IS NULL AS pn FROM t1;
CREATE FUNCTION f_param(int, text) RETURNS bool LANGUAGE sql BEGIN ATOMIC SELECT $1 > 0 AND $2 <> ''; END;
CREATE VIEW v_merge AS SELECT 1;

CREATE FUNCTION f_defaults(a int DEFAULT 1, b text DEFAULT 'x' || 'y', c int[] DEFAULT ARRAY[1], d mood DEFAULT 'ok')
  RETURNS int LANGUAGE sql AS 'SELECT a';
CREATE FUNCTION f_sqlbody(a int, b int DEFAULT 42) RETURNS int LANGUAGE sql
  BEGIN ATOMIC
    SELECT a + b + (SELECT count(*) FROM t1 WHERE id = a);
  END;
CREATE FUNCTION f_sqlbody2(a int) RETURNS SETOF int LANGUAGE sql
  BEGIN ATOMIC
    INSERT INTO t2 (id, v) VALUES (a, 'x') ON CONFLICT DO NOTHING;
    UPDATE t2 SET w = w + 1 WHERE id = a RETURNING w;
    DELETE FROM t2 WHERE id = -a;
    SELECT id FROM t1 WHERE id = a;
  END;
CREATE PROCEDURE p_body(a int) LANGUAGE sql
  BEGIN ATOMIC
    MERGE INTO t2 USING (SELECT a AS id) s ON t2.id = s.id
      WHEN MATCHED AND t2.w > 0 THEN UPDATE SET w = 0
      WHEN MATCHED THEN DELETE
      WHEN NOT MATCHED BY SOURCE THEN UPDATE SET v = 'gone'
      WHEN NOT MATCHED THEN INSERT (id, v) VALUES (s.id, 'new')
      RETURNING merge_action(), t2.*;
  END;
CREATE FUNCTION f_trig() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RETURN NEW; END';
CREATE TRIGGER tg1 BEFORE UPDATE ON t1 FOR EACH ROW WHEN (OLD.name IS DISTINCT FROM NEW.name AND NEW.id > 0)
  EXECUTE FUNCTION f_trig();
CREATE TRIGGER tg2 AFTER INSERT ON t2 FOR EACH ROW WHEN (NEW.v LIKE 'a%') EXECUTE FUNCTION f_trig();

CREATE RULE r_ins AS ON INSERT TO t2 WHERE NEW.w < 0 DO INSTEAD
  (UPDATE t2 SET w = 0 WHERE id = NEW.id; INSERT INTO t1 (id, name) VALUES (NEW.id, NEW.v) ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name WHERE t1.id > 0);
CREATE RULE r_upd AS ON UPDATE TO t2 DO ALSO NOTIFY t2_changed;
CREATE RULE r_del AS ON DELETE TO t2 WHERE OLD.w > 100 DO INSTEAD NOTHING;
CREATE TABLE t3 (a int, b text);
CREATE RULE r_sel AS ON INSERT TO t3 DO INSTEAD
  SELECT * FROM t1 WHERE id = NEW.a;
ALTER TABLE t1 ENABLE ROW LEVEL SECURITY;
CREATE POLICY pol1 ON t1 FOR SELECT USING (name = current_user OR flag);
CREATE POLICY pol2 ON t1 FOR UPDATE USING (id > 0) WITH CHECK (price < 100 AND m <> 'sad');
CREATE PUBLICATION pub1 FOR TABLE t2 WHERE (w > 0 AND v IS NOT NULL);
CREATE TABLE t4 (a int, b int, CONSTRAINT c_dom CHECK (a IS NOT NULL OR b IS NOT NULL) NOT VALID,
  CONSTRAINT c_ex EXCLUDE USING btree (a WITH =) WHERE (b > 0));
CREATE TABLE t5 (a posint DEFAULT 5, b shorttext);

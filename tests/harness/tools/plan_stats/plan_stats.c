/*
 * plan_stats: a capture-only module for the reference server (tests/harness/tools/diff_plan.py capture).
 *
 * The planner estimates a catalog's size from pg_class (relpages, reltuples, relallvisible) and from its
 * current number of blocks, and a btree's cost from its tree height. The regression tests change those
 * while they run (CREATE TABLE grows pg_class, pg_attribute, ...), so figures read after a test are not the
 * ones a statement of that test was planned with. This planner_hook logs, before planning, the figures of
 * every catalog relation in the statement's range tables (at any level) and of their indexes, as the
 * planner is about to read them: one LOG line "diff_plan stats: rel\t<oid>\t<relpages>\t<reltuples>\t
 * <relallvisible>\t<relallfrozen>\t<nblocks>\t<tree height>" (the stats-file `rel` line format of
 * diff_plan.py), only when it differs from what this backend logged last.
 *
 * Build (not installed anywhere; loaded by absolute path through session_preload_libraries):
 *   cc -O2 -fPIC -shared -I$(pg_config --includedir-server) plan_stats.c -o plan_stats.so
 */
#include "postgres.h"

#include "access/genam.h"
#include "access/table.h"
#include "catalog/pg_class.h"
#include "fmgr.h"
#include "nodes/nodeFuncs.h"
#include "optimizer/planner.h"
#include "storage/bufmgr.h"
#include "storage/lmgr.h"
#include "utils/hsearch.h"
#include "utils/rel.h"
#include "utils/relcache.h"
#include "access/amapi.h"

PG_MODULE_MAGIC;

#define FIRST_NORMAL_OBJECT_ID 16384

typedef struct LoggedRel
{
	Oid			oid;
	char		line[160];
} LoggedRel;

static planner_hook_type prev_planner_hook = NULL;
static HTAB *logged = NULL;

static bool collect_relids_walker(Node *node, List **relids);

static void
log_relation(Relation rel)
{
	char		line[160];
	BlockNumber nblocks = 0;
	int			height = 0;
	bool		found;
	LoggedRel  *entry;
	Form_pg_class c = rel->rd_rel;

	if (RELKIND_HAS_STORAGE(c->relkind))
		nblocks = RelationGetNumberOfBlocks(rel);
	if (c->relkind == RELKIND_INDEX && rel->rd_indam->amgettreeheight)
		height = rel->rd_indam->amgettreeheight(rel);
	snprintf(line, sizeof(line), "rel\t%u\t%d\t%.17g\t%d\t%d\t%u\t%d", RelationGetRelid(rel), c->relpages,
			 (double) c->reltuples, c->relallvisible, c->relallfrozen, nblocks, height);
	if (logged == NULL)
	{
		HASHCTL		ctl;

		ctl.keysize = sizeof(Oid);
		ctl.entrysize = sizeof(LoggedRel);
		logged = hash_create("plan_stats", 256, &ctl, HASH_ELEM | HASH_BLOBS);
	}
	entry = hash_search(logged, &rel->rd_id, HASH_ENTER, &found);
	if (found && strcmp(entry->line, line) == 0)
		return;
	strlcpy(entry->line, line, sizeof(entry->line));
	ereport(LOG, (errmsg("diff_plan stats: %s", line), errhidestmt(true)));
}

static bool
collect_relids_walker(Node *node, List **relids)
{
	if (node == NULL)
		return false;
	if (IsA(node, RangeTblEntry))
	{
		RangeTblEntry *rte = (RangeTblEntry *) node;

		if (rte->rtekind == RTE_RELATION && rte->relid < FIRST_NORMAL_OBJECT_ID)
			*relids = list_append_unique_oid(*relids, rte->relid);
		return false;
	}
	if (IsA(node, Query))
		return query_tree_walker((Query *) node, collect_relids_walker, relids, QTW_EXAMINE_RTES_BEFORE);
	return expression_tree_walker(node, collect_relids_walker, relids);
}

static PlannedStmt *
plan_stats_planner(Query *parse, const char *query_string, int cursorOptions, ParamListInfo boundParams,
				   ExplainState *es)
{
	List	   *relids = NIL;
	ListCell   *lc;

	(void) collect_relids_walker((Node *) parse, &relids);
	foreach(lc, relids)
	{
		Oid			relid = lfirst_oid(lc);
		Relation	rel = try_table_open(relid, NoLock);
		List	   *indexes;
		ListCell   *lc2;

		if (rel == NULL)
			continue;
		log_relation(rel);
		indexes = RelationGetIndexList(rel);
		foreach(lc2, indexes)
		{
			Relation	irel = index_open(lfirst_oid(lc2), AccessShareLock);

			log_relation(irel);
			index_close(irel, NoLock);
		}
		table_close(rel, NoLock);
	}
	if (prev_planner_hook)
		return prev_planner_hook(parse, query_string, cursorOptions, boundParams, es);
	return standard_planner(parse, query_string, cursorOptions, boundParams, es);
}

void
_PG_init(void)
{
	prev_planner_hook = planner_hook;
	planner_hook = plan_stats_planner;
}

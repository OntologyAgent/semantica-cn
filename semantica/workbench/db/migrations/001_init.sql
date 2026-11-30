-- Workbench schema, version 001. NEVER edit after release: the migration runner
-- verifies the SHA-256 of applied files. Later work packages add tables or
-- columns with their own numbered migration (e.g. 025_audit.sql).
--
-- Conventions
--   * identifiers are 26-character ULIDs stored as TEXT; every column that
--     holds one and is not protected by a key or a foreign key says
--     typeof(col) = 'text' AND length(col) = 26 (a 26-byte BLOB would
--     otherwise pass the length check)
--   * every TEXT primary key says NOT NULL explicitly: in a SQLite rowid
--     table only an INTEGER PRIMARY KEY rejects NULL, and CHECK (length(x))
--     passes for NULL because the result is NULL
--   * numeric CHECKs pin typeof(col): SQLite ranks TEXT above every number,
--     so 'abc' >= 1 would otherwise be true. Integer columns take Python ints
--     (bools become 0/1); SQLite 3.47+ also accepts 3.0 or '3' through type
--     affinity, 3.24 evaluates the typeof guard first and rejects them —
--     write ints, nothing else
--   * probabilities and confidences are numbers in [0, 1] or NULL
--   * content hashes (content_hash, fingerprint, entry_hash) are 64
--     lowercase hex characters
--   * timestamps are ISO 8601 UTC TEXT, always written by the caller
--     (the SQL never reads a clock itself)
--   * JSON columns are TEXT with CHECK (json_valid(col))
--   * enum columns carry CHECK (col IN (...)); money is decimal TEXT, never REAL
--   * booleans are 0/1 with CHECK
--   * foreign keys are explicit; ON DELETE defaults to RESTRICT
--   * mutually referencing tables declare the foreign key on ONE side only so
--     that an insertion order exists:
--       threads.run_id -> runs        (runs.thread_id is a plain column)
--       plans.run_id   -> runs        (runs.plan_id is a plain column)
--       published_versions.proposal_id -> proposals (proposals.published_version_id plain)
--     The two project pointers are plain columns for the same reason; only
--     ProjectRepository's transaction-only setters may change them.
--   * view_states carries the columns data-model.md Entity 31 lists today;
--     WP24 adds the run/step link and the undone marker with its own
--     numbered migration if its brief still asks for them
--
-- Tables and the data-model.md entities they hold:
--   identities (18) projects (1) sources (2) term_maps (3) snapshots (4)
--   import_censuses (5) quality_reports (6) diffs (7) proposals (8) decisions (9)
--   published_versions (10) plans (11) runs (12) run_steps (12) tool_calls (12)
--   threads (13) messages (14) event_counters (15) event_log (15)
--   export_bundles (16) audit_events (17) usage (19) budgets (20)
--   delegation_grants (21) execution_grants (22) evidence_versions (23)
--   judgments (24) view_states (31) capability_questions (25) requirements (26)
--   alignments (27) modeling_governance (28) run_feedback (29) adjudications (30)

CREATE TABLE identities (
    id             TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    display_name   TEXT NOT NULL,
    api_key_hash   TEXT NOT NULL,                -- salted hash; never the key itself
    roles          TEXT NOT NULL CHECK (json_valid(roles)),
    is_preset      INTEGER NOT NULL DEFAULT 0 CHECK (is_preset IN (0, 1))
);

CREATE TABLE projects (
    id                          TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    name                        TEXT NOT NULL,
    description                 TEXT,
    base_uri                    TEXT NOT NULL CHECK (
                                    base_uri GLOB 'http://*/' OR base_uri GLOB 'https://*/'),
    version_label               TEXT NOT NULL DEFAULT '1.0',
    default_min_occurrences     INTEGER NOT NULL DEFAULT 1 CHECK (typeof(default_min_occurrences) = 'integer' AND default_min_occurrences >= 1),
    default_thresholds          TEXT NOT NULL CHECK (json_valid(default_thresholds)),
    pipeline_stage              INTEGER NOT NULL DEFAULT 0 CHECK (typeof(pipeline_stage) = 'integer' AND pipeline_stage BETWEEN 0 AND 9),
    draft_head_snapshot_id  TEXT CHECK (draft_head_snapshot_id IS NULL OR (typeof(draft_head_snapshot_id) = 'text' AND length(draft_head_snapshot_id) = 26)),
    published_head_version_id  TEXT CHECK (published_head_version_id IS NULL OR (typeof(published_head_version_id) = 'text' AND length(published_head_version_id) = 26)),
    archived                    INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
    created_by                  TEXT NOT NULL REFERENCES identities (id),
    created_at                  TEXT NOT NULL,
    updated_at                  TEXT NOT NULL,
    CHECK (instr(base_uri, '#') = 0)
);

CREATE TABLE sources (
    id               TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id       TEXT NOT NULL REFERENCES projects (id),
    kind             TEXT NOT NULL CHECK (kind IN ('dataset', 'entities_relationships', 'text', 'ontology', 'graph', 'blank')),
    allowed_root     TEXT NOT NULL CHECK (allowed_root IN ('repo', 'uploads')),
    location         TEXT NOT NULL,
    declared_format  TEXT,
    detected_format  TEXT,
    status           TEXT NOT NULL CHECK (status IN ('available', 'missing', 'invalid')),
    content_hash     TEXT,
    probe            TEXT CHECK (probe IS NULL OR json_valid(probe)),
    created_at       TEXT NOT NULL
);

CREATE TABLE term_maps (
    project_id     TEXT NOT NULL REFERENCES projects (id),
    kind           TEXT NOT NULL CHECK (kind IN ('class', 'relation', 'field')),
    source_name    TEXT NOT NULL,
    identifier     TEXT NOT NULL,
    label          TEXT NOT NULL,
    suggested_by   TEXT NOT NULL CHECK (suggested_by IN ('rule', 'decision_model', 'human')),
    confidence     REAL,
    judgment_id    TEXT REFERENCES judgments (id),
    origin         TEXT NOT NULL CHECK (origin IN ('human', 'auto')),
    updated_at     TEXT NOT NULL,
    PRIMARY KEY (project_id, kind, source_name),
    CHECK (confidence IS NULL OR (typeof(confidence) IN ('integer', 'real')
                               AND confidence >= 0.0 AND confidence <= 1.0))
);
-- identifier is unique per (project, kind); relations and fields never collide
CREATE UNIQUE INDEX term_maps_identifier_per_kind
    ON term_maps (project_id, kind, identifier);
CREATE UNIQUE INDEX term_maps_relation_field_no_collision
    ON term_maps (project_id, identifier) WHERE kind IN ('relation', 'field');

CREATE TABLE snapshots (
    id                    TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id            TEXT NOT NULL REFERENCES projects (id),
    content_hash          TEXT NOT NULL CHECK (length(content_hash) = 64
                      AND content_hash NOT GLOB '*[^0-9a-f]*'),
    parent_snapshot_id    TEXT REFERENCES snapshots (id),
    created_by_run_id     TEXT REFERENCES runs (id),
    origin                TEXT NOT NULL CHECK (origin IN ('generated', 'imported', 'edited')),
    kernel_version        TEXT NOT NULL,
    adapter_version       TEXT NOT NULL,
    params                TEXT NOT NULL CHECK (json_valid(params)),
    source_fingerprints   TEXT NOT NULL CHECK (json_valid(source_fingerprints)),
    term_map_hash         TEXT NOT NULL,
    source_artifact_hash  TEXT,
    created_at            TEXT NOT NULL,
    UNIQUE (project_id, content_hash)
);
CREATE INDEX snapshots_parent ON snapshots (parent_snapshot_id);

CREATE TABLE import_censuses (
    snapshot_id      TEXT PRIMARY KEY NOT NULL REFERENCES snapshots (id),
    source_triples   INTEGER NOT NULL CHECK (typeof(source_triples) = 'integer' AND source_triples >= 0),
    modeled_triples  INTEGER NOT NULL CHECK (typeof(modeled_triples) = 'integer' AND modeled_triples >= 0),
    unmodeled         TEXT NOT NULL CHECK (json_valid(unmodeled)),
    created_at       TEXT NOT NULL,
    CHECK (modeled_triples <= source_triples)
);

CREATE TABLE quality_reports (
    id                TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    snapshot_id       TEXT NOT NULL REFERENCES snapshots (id),
    thresholds        TEXT NOT NULL CHECK (json_valid(thresholds)),
    passed            INTEGER NOT NULL CHECK (passed IN (0, 1)),
    checks            TEXT NOT NULL CHECK (json_valid(checks)),
    kernel_report     TEXT NOT NULL CHECK (json_valid(kernel_report)),
    created_by_run_id TEXT NOT NULL REFERENCES runs (id),
    created_at        TEXT NOT NULL
);

CREATE TABLE diffs (
    id                  TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id          TEXT NOT NULL REFERENCES projects (id),
    base_snapshot_id    TEXT REFERENCES snapshots (id),
    target_snapshot_id  TEXT NOT NULL REFERENCES snapshots (id),
    summary             TEXT NOT NULL CHECK (json_valid(summary)),
    detail              TEXT NOT NULL CHECK (json_valid(detail)),
    created_at          TEXT NOT NULL
);

CREATE TABLE proposals (
    id                    TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id            TEXT NOT NULL REFERENCES projects (id),
    title                 TEXT NOT NULL,
    kind                  TEXT NOT NULL CHECK (kind IN ('change_set', 'action', 'plan')),
    action                TEXT CHECK (action IS NULL OR json_valid(action)),
    run_id                TEXT REFERENCES runs (id),
    step_seq  INTEGER CHECK (step_seq IS NULL OR (typeof(step_seq) = 'integer' AND step_seq >= 1)),
    evidence_version      INTEGER NOT NULL DEFAULT 1 CHECK (typeof(evidence_version) = 'integer' AND evidence_version >= 1),
    required_role         TEXT NOT NULL,
    what                  TEXT NOT NULL,
    impact                TEXT NOT NULL CHECK (json_valid(impact)),
    basis                 TEXT NOT NULL CHECK (json_valid(basis)),
    base_snapshot_id      TEXT REFERENCES snapshots (id),
    target_snapshot_id    TEXT NOT NULL REFERENCES snapshots (id),
    diff_id               TEXT NOT NULL REFERENCES diffs (id),
    quality_report_id     TEXT NOT NULL REFERENCES quality_reports (id),
    risk_level            TEXT NOT NULL CHECK (risk_level IN ('L2', 'L3')),
    required_approvals    INTEGER NOT NULL CHECK (required_approvals IN (1, 2)),
    state                 TEXT NOT NULL CHECK (state IN ('draft', 'proposed', 'approved', 'rejected', 'revised', 'stopped', 'executed', 'timed_out')),
    author_id             TEXT NOT NULL REFERENCES identities (id),
    submitted_at          TEXT,
    deadline_at           TEXT,
    final_minutes_at      TEXT,
    decided_by            TEXT REFERENCES identities (id),
    decided_at            TEXT,
    decision_note         TEXT,
    published_version_id  TEXT CHECK (published_version_id IS NULL OR (typeof(published_version_id) = 'text' AND length(published_version_id) = 26)),
    created_at            TEXT NOT NULL,
    updated_at            TEXT NOT NULL,
    CHECK (kind != 'action' OR action IS NOT NULL)
);
CREATE INDEX proposals_project ON proposals (project_id, state);

CREATE TABLE decisions (
    id                          TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    proposal_id                 TEXT NOT NULL REFERENCES proposals (id),
    actor_id                    TEXT NOT NULL REFERENCES identities (id),
    action                      TEXT NOT NULL CHECK (action IN ('approve', 'reject', 'request_changes', 'stop')),
    note                        TEXT,
    params                      TEXT CHECK (params IS NULL OR json_valid(params)),
    evidence_base_snapshot_id   TEXT REFERENCES snapshots (id),
    evidence_target_snapshot_id TEXT NOT NULL REFERENCES snapshots (id),
    evidence_version            INTEGER NOT NULL CHECK (typeof(evidence_version) = 'integer' AND evidence_version >= 1),
    superseded                  INTEGER NOT NULL DEFAULT 0 CHECK (superseded IN (0, 1)),
    assurance                   TEXT NOT NULL CHECK (assurance IN ('local')),
    policy_hash                 TEXT NOT NULL,
    created_at                  TEXT NOT NULL,
    CHECK (action != 'request_changes' OR params IS NOT NULL)
);

CREATE TABLE published_versions (
    id                TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id        TEXT NOT NULL REFERENCES projects (id),
    version_label     TEXT NOT NULL,
    proposal_id       TEXT NOT NULL REFERENCES proposals (id),
    snapshot_id       TEXT NOT NULL REFERENCES snapshots (id),
    published_by      TEXT NOT NULL REFERENCES identities (id),
    manifest_ref      TEXT NOT NULL,
    audit_chain_head  TEXT NOT NULL,
    created_at        TEXT NOT NULL,
    UNIQUE (proposal_id),
    UNIQUE (project_id, version_label)
);

CREATE TABLE execution_grants (
    id               TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    proposal_id      TEXT NOT NULL REFERENCES proposals (id),
    evidence_version INTEGER NOT NULL CHECK (typeof(evidence_version) = 'integer' AND evidence_version >= 1),
    executed_as      TEXT NOT NULL REFERENCES identities (id),
    granted_by       TEXT NOT NULL REFERENCES identities (id),
    created_at       TEXT NOT NULL,
    used_at          TEXT,
    voided_reason    TEXT
);
-- One un-voided grant per proposal and evidence version; a proposal is executed once.
CREATE UNIQUE INDEX execution_grants_one_live_per_evidence
    ON execution_grants (proposal_id, evidence_version) WHERE voided_reason IS NULL;
CREATE UNIQUE INDEX execution_grants_one_used_per_proposal
    ON execution_grants (proposal_id) WHERE used_at IS NOT NULL;

CREATE TABLE evidence_versions (
    proposal_id        TEXT NOT NULL REFERENCES proposals (id),
    version            INTEGER NOT NULL CHECK (typeof(version) = 'integer' AND version >= 1),
    base_snapshot_id   TEXT REFERENCES snapshots (id),
    target_snapshot_id TEXT NOT NULL REFERENCES snapshots (id),
    diff_id            TEXT NOT NULL REFERENCES diffs (id),
    quality_report_id  TEXT NOT NULL REFERENCES quality_reports (id),
    change_note        TEXT,
    created_at         TEXT NOT NULL,
    PRIMARY KEY (proposal_id, version)
);

CREATE TABLE plans (
    id           TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    run_id       TEXT NOT NULL REFERENCES runs (id),
    goal         TEXT NOT NULL,
    steps        TEXT NOT NULL CHECK (json_valid(steps)),
    tools        TEXT NOT NULL CHECK (json_valid(tools)),
    impact       TEXT NOT NULL CHECK (json_valid(impact)),
    estimates    TEXT NOT NULL CHECK (json_valid(estimates)),
    source       TEXT NOT NULL CHECK (source IN ('model', 'template', 'scripted')),
    approved_by  TEXT CHECK (approved_by IS NULL OR (typeof(approved_by) = 'text' AND length(approved_by) = 26)),
    fingerprint  TEXT NOT NULL CHECK (length(fingerprint) = 64
                     AND fingerprint NOT GLOB '*[^0-9a-f]*'),
    created_at   TEXT NOT NULL
);

CREATE TABLE runs (
    id                    TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id            TEXT NOT NULL REFERENCES projects (id),
    kind                  TEXT NOT NULL CHECK (kind IN ('generate', 'import', 'grow', 'quality', 'shacl_validate', 'competency_check', 'dual_model', 'chat_turn', 'page_task', 'export')),
    trigger               TEXT NOT NULL CHECK ("trigger" IN ('console', 'inpage', 'page', 'api')),
    status                TEXT NOT NULL CHECK (status IN ('queued', 'planning', 'running', 'waiting_approval', 'replanning', 'paused', 'stopped', 'failed', 'completed', 'partial', 'handed_off')),
    plan_id  TEXT CHECK (plan_id IS NULL OR (typeof(plan_id) = 'text' AND length(plan_id) = 26)),
    cursor                INTEGER NOT NULL DEFAULT 1 CHECK (typeof(cursor) = 'integer' AND cursor >= 0),
    suspended_step  INTEGER CHECK (suspended_step IS NULL OR (typeof(suspended_step) = 'integer' AND suspended_step >= 0)),
    proposal_id  TEXT CHECK (proposal_id IS NULL OR (typeof(proposal_id) = 'text' AND length(proposal_id) = 26)),
    pause_reason          TEXT CHECK (pause_reason IN ('awaiting_approval', 'budget_exhausted', 'budget_unknown', 'no_progress')),
    stop_reason           TEXT CHECK (stop_reason IN ('rejected', 'approval_timeout', 'by_user', 'canceled')),
    title                 TEXT NOT NULL,
    created_at            TEXT NOT NULL,
    initiated_by          TEXT NOT NULL REFERENCES identities (id),
    policy_hash           TEXT NOT NULL,
    source_fingerprints   TEXT NOT NULL CHECK (json_valid(source_fingerprints)),
    thread_id  TEXT CHECK (thread_id IS NULL OR (typeof(thread_id) = 'text' AND length(thread_id) = 26)),
    summary               TEXT CHECK (summary IS NULL OR json_valid(summary)),
    error                 TEXT CHECK (error IS NULL OR json_valid(error)),
    started_at            TEXT,
    finished_at           TEXT
);
CREATE INDEX runs_project_status ON runs (project_id, status);

CREATE TABLE run_steps (
    id            TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    run_id        TEXT NOT NULL REFERENCES runs (id),
    seq           INTEGER NOT NULL CHECK (typeof(seq) = 'integer' AND seq >= 1),
    title         TEXT NOT NULL,
    tool_name     TEXT,
    status        TEXT NOT NULL CHECK (status IN ('not_started', 'running', 'completed', 'partial', 'failed', 'skipped', 'stopped')),
    conclusion    TEXT,
    result        TEXT CHECK (result IS NULL OR json_valid(result)),
    artifacts     TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(artifacts)),
    duration_ms  INTEGER CHECK (duration_ms IS NULL OR (typeof(duration_ms) = 'integer' AND duration_ms >= 0)),
    attempts      INTEGER NOT NULL DEFAULT 1 CHECK (typeof(attempts) = 'integer' AND attempts >= 1),
    executed_by   TEXT REFERENCES identities (id),
    proposal_id  TEXT CHECK (proposal_id IS NULL OR (typeof(proposal_id) = 'text' AND length(proposal_id) = 26)),
    skip_reason   TEXT,
    started_at    TEXT,
    finished_at   TEXT,
    UNIQUE (run_id, seq)
);

CREATE TABLE tool_calls (
    id           TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    run_id       TEXT NOT NULL,
    step_seq  INTEGER NOT NULL CHECK (typeof(step_seq) = 'integer' AND step_seq >= 1),
    tool_name    TEXT NOT NULL,
    risk_level   TEXT NOT NULL CHECK (risk_level IN ('L0', 'L1', 'L2', 'L3')),
    policy_hash  TEXT NOT NULL,
    args         TEXT NOT NULL CHECK (json_valid(args)),
    result_ref   TEXT,
    status       TEXT NOT NULL CHECK (status IN ('in_progress', 'completed', 'failed', 'denied')),
    duration_ms  INTEGER NOT NULL DEFAULT 0 CHECK (typeof(duration_ms) = 'integer' AND duration_ms >= 0),
    created_at   TEXT NOT NULL,
    FOREIGN KEY (run_id, step_seq) REFERENCES run_steps (run_id, seq)
);

CREATE TABLE threads (
    id              TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id      TEXT NOT NULL REFERENCES projects (id),
    scope           TEXT NOT NULL CHECK (scope IN ('run', 'page')),
    run_id          TEXT REFERENCES runs (id),
    page_key        TEXT,
    created_by      TEXT NOT NULL REFERENCES identities (id),
    active_input_id  TEXT CHECK (active_input_id IS NULL OR (typeof(active_input_id) = 'text' AND length(active_input_id) = 26)),
    created_at      TEXT NOT NULL,
    CHECK ((scope = 'run' AND run_id IS NOT NULL) OR (scope = 'page' AND page_key IS NOT NULL))
);
CREATE UNIQUE INDEX threads_one_per_run ON threads (run_id) WHERE run_id IS NOT NULL;
CREATE UNIQUE INDEX threads_one_per_page ON threads (project_id, page_key) WHERE page_key IS NOT NULL;
CREATE UNIQUE INDEX threads_one_active_input ON threads (active_input_id) WHERE active_input_id IS NOT NULL;

CREATE TABLE messages (
    id                TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    thread_id         TEXT NOT NULL REFERENCES threads (id),
    seq               INTEGER NOT NULL CHECK (typeof(seq) = 'integer' AND seq >= 1),
    role              TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    kind              TEXT NOT NULL CHECK (kind IN ('append', 'question', 'edit_request', 'answer', 'failure', 'notice')),
    content           TEXT NOT NULL,
    sources           TEXT CHECK (sources IS NULL OR json_valid(sources)),
    context           TEXT CHECK (context IS NULL OR json_valid(context)),
    run_id            TEXT CHECK (run_id IS NULL OR (typeof(run_id) = 'text' AND length(run_id) = 26)),
    a2ui_messages     TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(a2ui_messages)),
    through_event_seq INTEGER NOT NULL CHECK (typeof(through_event_seq) = 'integer' AND through_event_seq >= 0),
    created_at        TEXT NOT NULL,
    UNIQUE (thread_id, seq)
);

CREATE TABLE judgments (
    id                TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id        TEXT NOT NULL REFERENCES projects (id),
    run_id            TEXT REFERENCES runs (id),
    step_seq  INTEGER CHECK (step_seq IS NULL OR (typeof(step_seq) = 'integer' AND step_seq >= 1)),
    purpose           TEXT NOT NULL CHECK (purpose IN ('term_mapping', 'growth', 'duplicate', 'input_routing', 'audit', 'triage')),
    state_ref         TEXT NOT NULL,
    question          TEXT NOT NULL CHECK (json_valid(question)),
    mode              TEXT NOT NULL DEFAULT 'never' CHECK (mode IN ('never', 'auto', 'always')),
    gate  REAL CHECK (gate IS NULL OR (typeof(gate) IN ('integer', 'real') AND gate >= 0.0 AND gate <= 1.0)),
    answer            TEXT NOT NULL CHECK (json_valid(answer)),
    probability  REAL NOT NULL CHECK (typeof(probability) IN ('integer', 'real') AND probability >= 0.0 AND probability <= 1.0),
    confidence  REAL NOT NULL CHECK (typeof(confidence) IN ('integer', 'real') AND confidence >= 0.0 AND confidence <= 1.0),
    probabilities     TEXT NOT NULL CHECK (json_valid(probabilities)),
    none_probability  REAL CHECK (none_probability IS NULL OR (typeof(none_probability) IN ('integer', 'real') AND none_probability >= 0.0 AND none_probability <= 1.0)),
    thought_tokens    INTEGER NOT NULL DEFAULT 0 CHECK (typeof(thought_tokens) = 'integer' AND thought_tokens >= 0),
    latency_ms        INTEGER NOT NULL CHECK (typeof(latency_ms) = 'integer' AND latency_ms >= 0),
    model             TEXT NOT NULL,
    threshold_used  REAL CHECK (threshold_used IS NULL OR (typeof(threshold_used) IN ('integer', 'real') AND threshold_used >= 0.0 AND threshold_used <= 1.0)),
    applied           INTEGER NOT NULL DEFAULT 0 CHECK (applied IN (0, 1)),
    eval_set_version  TEXT,
    created_at        TEXT NOT NULL,
    CHECK (applied = 0 OR (threshold_used IS NOT NULL AND eval_set_version IS NOT NULL))
);

CREATE TABLE usage (
    run_id             TEXT NOT NULL REFERENCES runs (id),
    step_seq  INTEGER NOT NULL CHECK (typeof(step_seq) = 'integer' AND step_seq >= 1),
    attempt            INTEGER NOT NULL CHECK (typeof(attempt) = 'integer' AND attempt >= 1),
    prompt_tokens  INTEGER CHECK (prompt_tokens IS NULL OR (typeof(prompt_tokens) = 'integer' AND prompt_tokens >= 0)),
    completion_tokens  INTEGER CHECK (completion_tokens IS NULL OR (typeof(completion_tokens) = 'integer' AND completion_tokens >= 0)),
    cost               TEXT,                       -- decimal as TEXT
    currency           TEXT NOT NULL,
    duration_ms  INTEGER CHECK (duration_ms IS NULL OR (typeof(duration_ms) = 'integer' AND duration_ms >= 0)),
    missing_usage      INTEGER NOT NULL DEFAULT 0 CHECK (missing_usage IN (0, 1)),
    recorded_at        TEXT NOT NULL,
    PRIMARY KEY (run_id, step_seq, attempt)
);

CREATE TABLE budgets (
    project_id   TEXT NOT NULL REFERENCES projects (id),
    period       TEXT NOT NULL CHECK (period GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'),
    limit_amount TEXT,                            -- NULL = no budget; '0' = zero budget
    currency     TEXT NOT NULL,
    updated_by   TEXT NOT NULL REFERENCES identities (id),
    updated_at   TEXT NOT NULL,
    PRIMARY KEY (project_id, period)
);

CREATE TABLE delegation_grants (
    project_id    TEXT NOT NULL REFERENCES projects (id),
    action_class  TEXT NOT NULL,
    initiator_id  TEXT NOT NULL REFERENCES identities (id),
    per_run_cap   INTEGER NOT NULL CHECK (typeof(per_run_cap) = 'integer' AND per_run_cap >= 0),
    granted_by    TEXT NOT NULL REFERENCES identities (id),
    granted_at    TEXT NOT NULL,
    revoked_by    TEXT REFERENCES identities (id),
    revoked_at    TEXT,
    PRIMARY KEY (project_id, action_class, initiator_id)
);

CREATE TABLE export_bundles (
    id                TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id        TEXT NOT NULL REFERENCES projects (id),
    snapshot_id       TEXT NOT NULL REFERENCES snapshots (id),
    kind              TEXT NOT NULL CHECK (kind IN ('owl', 'shacl', 'docs', 'bundle')),
    format            TEXT NOT NULL,
    files             TEXT NOT NULL CHECK (json_valid(files)),
    manifest_ref      TEXT NOT NULL,
    created_by_run_id TEXT NOT NULL REFERENCES runs (id),
    created_at        TEXT NOT NULL
);

CREATE TABLE capability_questions (
    id                   TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id           TEXT NOT NULL REFERENCES projects (id),
    question             TEXT NOT NULL,
    answerable           TEXT NOT NULL DEFAULT 'unchecked' CHECK (answerable IN ('yes', 'no', 'partial', 'unchecked')),
    basis                TEXT CHECK (basis IS NULL OR json_valid(basis)),
    checked_snapshot_id  TEXT REFERENCES snapshots (id),
    created_at           TEXT NOT NULL,
    updated_at           TEXT NOT NULL
);

CREATE TABLE requirements (
    id                       TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id               TEXT NOT NULL REFERENCES projects (id),
    title                    TEXT NOT NULL,
    detail                   TEXT NOT NULL,
    capability_question_ids  TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(capability_question_ids)),
    status                   TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'met', 'dropped')),
    created_at               TEXT NOT NULL,
    updated_at               TEXT NOT NULL
);

CREATE TABLE alignments (
    id                TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id        TEXT NOT NULL REFERENCES projects (id),
    local_identifier  TEXT NOT NULL,
    vocabulary        TEXT NOT NULL,
    external_iri      TEXT NOT NULL,
    external_label    TEXT NOT NULL,
    relation          TEXT NOT NULL CHECK (relation IN ('exact', 'broader', 'narrower', 'related')),
    created_by        TEXT NOT NULL REFERENCES identities (id),
    created_at        TEXT NOT NULL
);
CREATE INDEX alignments_label ON alignments (project_id, external_label);

CREATE TABLE modeling_governance (
    project_id        TEXT PRIMARY KEY NOT NULL REFERENCES projects (id),
    namespace_policy  TEXT NOT NULL CHECK (json_valid(namespace_policy)),
    modules           TEXT NOT NULL CHECK (json_valid(modules)),
    import_relations  TEXT NOT NULL CHECK (json_valid(import_relations)),
    updated_at        TEXT NOT NULL
);

CREATE TABLE run_feedback (
    id            TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    run_id        TEXT NOT NULL REFERENCES runs (id),
    submitted_by  TEXT NOT NULL REFERENCES identities (id),
    rating        TEXT NOT NULL CHECK (rating IN ('helpful', 'not_helpful')),
    comment       TEXT,
    created_at    TEXT NOT NULL
);

CREATE TABLE adjudications (
    id           TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id   TEXT NOT NULL REFERENCES projects (id),
    run_id       TEXT NOT NULL REFERENCES runs (id),
    proposal_id  TEXT NOT NULL REFERENCES proposals (id),
    item         TEXT NOT NULL CHECK (json_valid(item)),
    decision     TEXT NOT NULL CHECK (decision IN ('accept_generator', 'accept_auditor', 'reject_both')),
    rationale    TEXT NOT NULL,
    decided_by   TEXT NOT NULL REFERENCES identities (id),
    decided_at   TEXT NOT NULL
);

CREATE TABLE view_states (
    id               TEXT PRIMARY KEY NOT NULL CHECK (typeof(id) = 'text' AND length(id) = 26),
    project_id       TEXT NOT NULL REFERENCES projects (id),
    view_key         TEXT NOT NULL,
    state            TEXT NOT NULL CHECK (json_valid(state)),
    previous_state   TEXT CHECK (previous_state IS NULL OR json_valid(previous_state)),
    applied_by       TEXT REFERENCES identities (id),
    applied_by_ai    INTEGER NOT NULL DEFAULT 0 CHECK (applied_by_ai IN (0, 1)),
    updated_at       TEXT NOT NULL,
    UNIQUE (project_id, view_key)
);

-- Event numbers come from this counter, never from the retained rows.
CREATE TABLE event_counters (
    project_id TEXT PRIMARY KEY NOT NULL REFERENCES projects (id),
    last_seq   INTEGER NOT NULL DEFAULT 0 CHECK (typeof(last_seq) = 'integer' AND last_seq >= 0)
);

CREATE TABLE event_log (
    project_id  TEXT NOT NULL REFERENCES projects (id),
    seq         INTEGER NOT NULL CHECK (typeof(seq) = 'integer' AND seq >= 1),
    stream_id   TEXT CHECK (stream_id IS NULL OR (typeof(stream_id) = 'text' AND length(stream_id) = 26)),
    event_type  TEXT NOT NULL,
    payload     TEXT NOT NULL CHECK (json_valid(payload)),
    created_at  TEXT NOT NULL,
    PRIMARY KEY (project_id, seq)
);
CREATE INDEX event_log_created ON event_log (project_id, created_at);
CREATE INDEX event_log_stream ON event_log (project_id, stream_id, seq);

-- Append-only audit trail with a hash chain (prev_hash = previous entry_hash).
CREATE TABLE audit_events (
    seq           INTEGER PRIMARY KEY CHECK (typeof(seq) = 'integer' AND seq >= 1),
    project_id    TEXT REFERENCES projects (id),
    actor_id      TEXT REFERENCES identities (id),   -- NULL only for whitelisted system actions
    assurance     TEXT CHECK (assurance IS NULL OR assurance IN ('local')),
    action        TEXT NOT NULL,
    object_type   TEXT NOT NULL,
    object_id     TEXT NOT NULL,
    outcome       TEXT NOT NULL CHECK (outcome IN ('allowed', 'denied', 'error')),
    detail        TEXT NOT NULL CHECK (json_valid(detail)),
    evidence_hash TEXT,
    policy_hash   TEXT,
    prev_hash     TEXT NOT NULL,                     -- '' for the first entry
    entry_hash    TEXT NOT NULL UNIQUE CHECK (length(entry_hash) = 64
                     AND entry_hash NOT GLOB '*[^0-9a-f]*'),
    created_at    TEXT NOT NULL
);

-- Append-only tables: the database itself refuses UPDATE and DELETE.
CREATE TRIGGER audit_events_reject_update BEFORE UPDATE ON audit_events
BEGIN SELECT RAISE(ABORT, 'audit_events is append-only'); END;
CREATE TRIGGER audit_events_reject_delete BEFORE DELETE ON audit_events
BEGIN SELECT RAISE(ABORT, 'audit_events is append-only'); END;

CREATE TRIGGER judgments_reject_update BEFORE UPDATE ON judgments
BEGIN SELECT RAISE(ABORT, 'judgments is append-only'); END;
CREATE TRIGGER judgments_reject_delete BEFORE DELETE ON judgments
BEGIN SELECT RAISE(ABORT, 'judgments is append-only'); END;

CREATE TRIGGER run_feedback_reject_update BEFORE UPDATE ON run_feedback
BEGIN SELECT RAISE(ABORT, 'run_feedback is append-only'); END;
CREATE TRIGGER run_feedback_reject_delete BEFORE DELETE ON run_feedback
BEGIN SELECT RAISE(ABORT, 'run_feedback is append-only'); END;

CREATE TRIGGER adjudications_reject_update BEFORE UPDATE ON adjudications
BEGIN SELECT RAISE(ABORT, 'adjudications is append-only'); END;
CREATE TRIGGER adjudications_reject_delete BEFORE DELETE ON adjudications
BEGIN SELECT RAISE(ABORT, 'adjudications is append-only'); END;

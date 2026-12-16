#!/usr/bin/env python3
"""Print read-only learner funnel SQL built from the packaged curriculum."""

from learn_to_cloud.curriculum.catalog import CurriculumCatalog, get_curriculum_catalog


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _requirements_cte(catalog: CurriculumCatalog) -> str:
    rows = [
        f"({_literal(str(requirement.uuid))}::uuid, {phase.order}, "
        f"{_literal(requirement.slug)})"
        for phase in catalog.phases
        for requirement in catalog.requirements_by_phase_slug.get(phase.slug, ())
    ]
    return (
        "requirements(requirement_uuid, phase_order, requirement_slug) AS (\n"
        "    VALUES\n        " + ",\n        ".join(rows) + "\n)"
    )


def funnel_sql(catalog: CurriculumCatalog) -> str:
    """Learners at each stage, overall and by sign-up year."""
    phases = [
        phase
        for phase in catalog.phases
        if catalog.requirements_by_phase_slug.get(phase.slug)
    ]
    phase_rows = ",\n        ".join(
        f"({phase.order}, {_literal(phase.name)}, "
        f"{len(catalog.requirements_by_phase_slug[phase.slug])}, "
        f"{str(phase.required_for_graduation).lower()})"
        for phase in phases
    )
    return f"""WITH {_requirements_cte(catalog)},
phases(phase_order, phase_name, requirement_count, required) AS (
    VALUES
        {phase_rows}
),
cohort AS (
    SELECT id AS user_id, extract(year FROM created_at)::int AS cohort_year
    FROM users
),
passed AS (
    SELECT DISTINCT user_id, requirement_uuid
    FROM verification_attempts
    WHERE outcome = 'succeeded'
),
phase_done AS (
    SELECT p.user_id, r.phase_order
    FROM passed p
    JOIN requirements r USING (requirement_uuid)
    JOIN phases ph USING (phase_order)
    GROUP BY p.user_id, r.phase_order, ph.requirement_count
    HAVING count(*) = ph.requirement_count
),
graduates AS (
    SELECT pd.user_id
    FROM phase_done pd
    JOIN phases ph USING (phase_order)
    WHERE ph.required
    GROUP BY pd.user_id
    HAVING count(*) = (SELECT count(*) FROM phases WHERE required)
),
stage_members(stage_order, user_id) AS (
    SELECT 0, user_id FROM cohort
    UNION ALL
    SELECT DISTINCT 1, user_id FROM verification_attempts
    UNION ALL
    SELECT DISTINCT 2, user_id FROM passed
    UNION ALL
    SELECT 10 + phase_order, user_id FROM phase_done
    UNION ALL
    SELECT 100, user_id FROM graduates
),
stages(stage_order, stage) AS (
    SELECT 0, 'Signed up'
    UNION ALL SELECT 1, 'Submitted a verification'
    UNION ALL SELECT 2, 'Passed a verification'
    UNION ALL
    SELECT 10 + phase_order,
        'Completed phase ' || phase_order || ': ' || phase_name
    FROM phases
    UNION ALL SELECT 100, 'Graduated'
),
cohorts(cohort_year) AS (
    SELECT DISTINCT cohort_year FROM cohort
    UNION ALL SELECT NULL
),
counts AS (
    SELECT c.cohort_year, s.stage_order, s.stage, count(m.user_id) AS learners
    FROM cohorts c
    CROSS JOIN stages s
    LEFT JOIN (
        stage_members m JOIN cohort u USING (user_id)
    ) ON m.stage_order = s.stage_order
        AND (c.cohort_year IS NULL OR u.cohort_year = c.cohort_year)
    GROUP BY c.cohort_year, s.stage_order, s.stage
)
SELECT
    coalesce(cohort_year::text, 'all') AS signup_year,
    stage,
    learners,
    round(100.0 * learners / nullif(
        max(learners) FILTER (WHERE stage_order = 0) OVER w, 0), 1)
        AS pct_of_signups,
    round(100.0 * learners / nullif(
        max(learners) FILTER (WHERE stage_order = 2) OVER w, 0), 1)
        AS pct_of_passed_one,
    round(100.0 * learners / nullif(
        lag(learners) OVER (w ORDER BY stage_order), 0), 1)
        AS pct_of_previous
FROM counts
WINDOW w AS (PARTITION BY cohort_year)
ORDER BY cohort_year NULLS FIRST, stage_order"""


def requirement_sql(catalog: CurriculumCatalog) -> str:
    """Learners who tried each requirement and how many have not passed it."""
    return f"""WITH {_requirements_cte(catalog)},
per_learner AS (
    SELECT
        va.requirement_uuid,
        va.user_id,
        count(*) AS attempts,
        bool_or(va.outcome = 'succeeded') AS passed
    FROM verification_attempts va
    GROUP BY va.requirement_uuid, va.user_id
)
SELECT
    r.phase_order,
    r.requirement_slug,
    count(pl.user_id) AS tried,
    count(pl.user_id) FILTER (WHERE pl.passed) AS passed,
    count(pl.user_id) FILTER (WHERE NOT pl.passed) AS not_yet_passed,
    round(100.0 * count(pl.user_id) FILTER (WHERE pl.passed)
        / nullif(count(pl.user_id), 0), 1) AS pass_rate,
    round(avg(pl.attempts) FILTER (WHERE pl.passed), 1)
        AS avg_attempts_to_pass
FROM requirements r
LEFT JOIN per_learner pl USING (requirement_uuid)
GROUP BY r.phase_order, r.requirement_slug
ORDER BY r.phase_order, r.requirement_slug"""


def main() -> None:
    """Print both queries for psql."""
    catalog = get_curriculum_catalog()
    print("\\echo 'Learner funnel'")
    print(funnel_sql(catalog) + ";")
    print("\\echo 'Requirement drop-off'")
    print(requirement_sql(catalog) + ";")


if __name__ == "__main__":
    main()

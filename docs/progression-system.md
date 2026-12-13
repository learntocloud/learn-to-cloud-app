# Progression System

## Core Concept

A **Phase is Complete** when ALL requirements are met:
1. All **Learning Steps** are completed.
2. All **Hands-on Requirements** are verified successfully.

This drives: profile stats and the progress shown on the home page.

## Content Access

All phases, topics, and learning steps are unlocked, so learners can read the
curriculum in any order. Hands-on verification is sequential from Phase 4
through Phase 7: each phase's requirements must be verified before submissions
for the next phase unlock.

Learning and verification use separate page spaces:

- `/` lists every phase and topic. Signed-in learners also see a Continue
  link and each phase's progress.
- `/phase/{phase}` contains curriculum topics and learning progress.
- `/verifications/phase/{phase}` contains submissions, active checks, and
  paginated learner-safe attempt and feedback history for that phase.

Topic pages hold the learning checklist, with one completion checkbox per step.
Lesson steps open on their own page. The lesson footer marks the lesson
complete and moves to the next step in the topic.
Topic, lesson, and verification pages end with the phase's numbered
contents, with the current page marked.

## Progress Calculation

**Topic:** `Steps Completed / Total Steps`

**Phase:** two separate measures:

- Learning progress: `Completed Steps / Current Catalog Steps`
- Verification progress: `Succeeded Requirements / Current Catalog Requirements`

A phase is complete only when both measures are complete. A measure with no
requirements is complete by definition.

## Key Files

| Purpose | File |
|---------|------|
| Progress | `src/learn_to_cloud/services/progress_service.py` |
| Hands-on | `src/learn_to_cloud/services/requirements.py` |
| Catalog reads | `src/learn_to_cloud/curriculum/reads.py` |
| Verification pages | `src/learn_to_cloud/services/verification_page_service.py` |

## Important

Step/topic counts are **dynamically derived** from content YAML—do NOT hardcode.

Step and requirement completion identity uses stable UUIDs, not positional
order. Progress intersects stored UUIDs with the current catalog so retired
content no longer counts without deleting learner history.

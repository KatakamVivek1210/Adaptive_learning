# planner.py - Simple Planner implementation
# Responsibility: translate StudentProfile + AssessmentRequest into an AssessmentPlan.
#
# The planner is intentionally deterministic and rule-based here:
# - It prioritizes student's learning_goals first (introduce new topics)
# - Then fills remaining time with review questions from mastered_topics if strategy == 'REVIEW'
#


import uuid

def simple_planner(student_profile, assessment_request):
    log = []
    plan = {}
    plan['id'] = str(uuid.uuid4())
    max_time = int(assessment_request.get('max_total_time_minutes', 20))
    plan['total_max_time_minutes'] = max_time

    strategy = assessment_request.get('pedagogical_strategy', 'REVIEW').upper()
    log.append(f"Strategy: {strategy}")

    # Use mastered topics only (user requirement)
    mastered = student_profile.get('mastered_topics', []) or []
    # normalize topic names by trimming whitespace but keep original casing for readability
    requested_topics = [t.strip() for t in mastered if t and t.strip()]
    plan['requested_topics'] = requested_topics
    log.append(f"Requested topics (from mastered_topics only): {requested_topics}")

    per_topic = {}
    n = len(requested_topics) or 1
    # distribute time evenly among mastered topics (integer minutes, ensure at least 1 min)
    base_time = max(1, max_time // n)
    remainder = max_time - (base_time * n)

    for i, t in enumerate(requested_topics):
        # give the remainder minutes to earliest topics to hit total_max_time_minutes exactly when possible
        extra = 1 if i < remainder else 0
        topic_time = base_time + extra

        if strategy == 'REVIEW':
            difficulty = [1, 3]
        elif strategy == 'CHALLENGE':
            difficulty = [3, 5]
        else:  # NEW_TOPIC_INTRODUCTION or default fallback
            difficulty = [1, 2]

        # Set a high num_questions so executor can keep picking until time budget is filled.
        per_topic[t] = {
            'num_questions': 1000,
            'difficulty_range': difficulty,
            'max_time_minutes': topic_time
        }

    # If no mastered topics provided, fallback to empty plan (executor will return nothing)
    plan['per_topic'] = per_topic
    log.append(f"Per-topic allocations: {per_topic}")
    return plan, log
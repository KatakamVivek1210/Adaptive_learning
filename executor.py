# executor.py - Executes an AssessmentPlan by selecting appropriate problems
# Responsibilities:
# - Query the provided storage for problems matching topic and difficulty constraints
# - Respect per-topic question counts and time budgets as much as possible
# - Return selected problems and metadata


def execute_plan(plan, storage):
    log = []
    selected = []
    total_time = 0.0
    unfilled = {}

    # Build normalized mapping of problems by topic (lowercased, stripped)
    problems_by_topic = {}
    for p in storage.get_all():
        if not isinstance(p.get('topic'), str):
            continue
        tkey = p['topic'].strip().lower()
        problems_by_topic.setdefault(tkey, []).append(p)

    # For diagnostics, show available topics
    log.append(f"Available topics in DB: {sorted(list(problems_by_topic.keys()))}")

    selected_ids = set()
    global_budget = float(plan.get('total_max_time_minutes', 0))

    for topic, cfg in plan.get('per_topic', {}).items():
        topic_key = topic.strip().lower()
        topic_budget = float(cfg.get('max_time_minutes', 0))
        low, high = cfg.get('difficulty_range', [1, 5])
        wanted = int(cfg.get('num_questions', 0)) if cfg.get('num_questions') is not None else 0

        candidates = problems_by_topic.get(topic_key, []).copy()
        log.append(f"Topic '{topic}' -> DB candidates={len(candidates)} budget={topic_budget} difficulty={low}-{high} wanted_max={wanted}")

        # Filter by difficulty
        filtered = [p for p in candidates if low <= int(p.get('difficulty', 1)) <= int(high)]
        log.append(f"Topic '{topic}': after difficulty filter -> {len(filtered)} candidates")

        # If no filtered items, relax difficulty to any candidate (diagnostic fallback)
        if not filtered and candidates:
            log.append(f"No candidates within difficulty {low}-{high} for topic '{topic}'. Relaxing difficulty constraint.")
            filtered = candidates.copy()

        # Sort by estimated time ascending (to better fill budgets)
        filtered.sort(key=lambda x: float(x.get('estimated_time_to_solve_minutes', 0)))

        chosen = []
        used_time = 0.0

        for p in filtered:
            if len(chosen) >= wanted:
                break
            pid = p.get('id')
            if pid in selected_ids:
                continue
            ptime = float(p.get('estimated_time_to_solve_minutes', 0))
            # Respect both topic and global budgets
            if used_time + ptime > topic_budget:
                continue
            if total_time + ptime > global_budget:
                continue
            chosen.append(p)
            used_time += ptime
            total_time += ptime
            selected_ids.add(pid)

        # Best-effort: if nothing chosen but there are candidates, try to pick the smallest one if it fits global budget
        if len(chosen) == 0 and filtered:
            p = filtered[0]
            pid = p.get('id')
            ptime = float(p.get('estimated_time_to_solve_minutes', 0))
            if pid not in selected_ids and total_time + ptime <= global_budget:
                chosen.append(p)
                used_time += ptime
                total_time += ptime
                selected_ids.add(pid)
                log.append(f"Best-effort selected a small problem for topic '{topic}' (ptime={ptime})")

        selected.extend(chosen)

        if wanted > 0 and len(chosen) < wanted:
            unfilled[topic] = {'requested': wanted, 'selected': len(chosen)}
            log.append(f"Could not satisfy topic '{topic}': requested {wanted} selected {len(chosen)} (used {used_time}min)")
        else:
            log.append(f"Selected {len(chosen)} for topic '{topic}' (used {used_time}min)")

        # Stop early if global budget reached
        if total_time >= global_budget:
            log.append(f"Reached global budget: total_time={total_time} >= global_budget={global_budget}")
            break

    result = {
        'problems': selected,
        'estimated_total_time_minutes': int(round(total_time)),
        'unfilled_requirements': unfilled
    }
    return result, log

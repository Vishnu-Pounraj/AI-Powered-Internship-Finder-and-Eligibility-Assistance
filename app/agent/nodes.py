from collections import Counter
import re

from app.agent.llm import polish_coach_summary
from app.agent.state import AgentState
from app.agent.tools import (
    tool_check_eligibility,
    tool_explain_match,
    tool_search_internships,
    tool_upsert_application,
)
from app.schemas.agent import AgentMatchCard, PrepPlanItem, ShortlistSuggestion
from app.schemas.search import SearchFilters
from app.services.eligibility import compute_final_score

_CITY_ALIASES = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "hyderabad": "Hyderabad",
    "chennai": "Chennai",
    "pune": "Pune",
    "mumbai": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "noida": "Noida",
    "kochi": "Kochi",
    "coimbatore": "Coimbatore",
}

_DOMAIN_KEYWORDS = [
    ("backend", "Backend"),
    ("frontend", "Frontend"),
    ("full stack", "Full Stack"),
    ("fullstack", "Full Stack"),
    ("data science", "Data Science"),
    ("data analyst", "Data Analytics"),
    ("data engineering", "Data Engineering"),
    ("devops", "Cloud & DevOps"),
    ("cloud", "Cloud & DevOps"),
    ("cybersecurity", "Cybersecurity"),
    ("security", "Cybersecurity"),
    ("mobile", "Mobile"),
    ("android", "Mobile"),
    ("flutter", "Mobile"),
    ("ui/ux", "UI/UX"),
    ("embedded", "Embedded"),
    ("iot", "Embedded"),
    ("product management", "Product"),
    ("quality assurance", "Quality Assurance"),
    ("machine learning", "AI/ML"),
    ("nlp", "AI/ML"),
    ("ai/ml", "AI/ML"),
    ("generative ai", "AI/ML"),
    ("computer vision", "AI/ML"),
]


def _parse_goal_filters(goal: str, only_eligible_flag: bool) -> tuple[SearchFilters, bool]:
    g = goal.lower()

    work_mode = None
    if any(kw in g for kw in ["remote", "work from home", "wfh"]):
        work_mode = "remote"
    elif "hybrid" in g:
        work_mode = "hybrid"
    elif any(kw in g for kw in ["onsite", "on-site", "in office", "in-office"]):
        work_mode = "onsite"

    location = None
    for alias, canonical in _CITY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", g):
            location = canonical
            break

    domain = None
    for kw, canonical in _DOMAIN_KEYWORDS:
        if kw in g:
            domain = canonical
            break

    wants_eligible = only_eligible_flag or any(
        kw in g for kw in ["only eligible", "eligible only", "qualify for", "i qualify"]
    )

    filters = SearchFilters(
        location=location,
        work_mode=work_mode,
        domain=domain,
        only_eligible=wants_eligible,
        active_only=True,
    )
    return filters, wants_eligible


def _planner_node(state: AgentState) -> None:
    """Node 1: Parse student goal into structured search filters & initial query."""
    filters, wants_eligible = _parse_goal_filters(state.goal, state.only_eligible)
    state.only_eligible = wants_eligible
    state.initial_filters = filters.model_copy(deep=True)
    state.current_filters = filters.model_copy(deep=True)
    state.current_query = state.goal.strip()

    state.add_trace(
        node="planner",
        tool="goal_parser",
        input_summary=state.goal,
        output_summary=(
            f"work_mode={filters.work_mode}, location={filters.location}, "
            f"domain={filters.domain}, only_eligible={wants_eligible}"
        ),
        decision="Dispatch Scout node with parsed query and metadata filters.",
    )


def _count_qualifying(state: AgentState) -> int:
    """Quickly check how many unique retrieved candidates satisfy eligibility needs."""
    qualifying = 0
    for doc, _ in state.raw_candidates:
        elig = tool_check_eligibility(state.profile, doc)
        if state.only_eligible:
            if elig.status == "eligible":
                qualifying += 1
        elif elig.status in ("eligible", "partially_eligible", "needs_review"):
            qualifying += 1
    return qualifying


def _relax_for_retry(state: AgentState) -> str | None:
    """
    Pick the single least-disruptive filter relaxation or query expansion.
    Preserve the student's target domain longest: relax location -> work_mode -> domain.
    """
    if state.current_filters.location is not None:
        old = state.current_filters.location
        state.current_filters.location = None
        return f"Relaxed location filter ('{old}' -> any)."
    if state.current_filters.work_mode is not None:
        old = state.current_filters.work_mode
        state.current_filters.work_mode = None
        return f"Relaxed work_mode filter ('{old}' -> any)."
    if state.current_filters.domain is not None:
        old = state.current_filters.domain
        state.current_filters.domain = None
        return f"Relaxed domain filter ('{old}' -> any)."
    if not state.query_expanded_with_profile:
        domains = (state.profile.get("preferred_domains") or [])[:2]
        skills = (state.profile.get("skills") or [])[:4]
        enrichment = " ".join(domains + skills).strip()
        if enrichment:
            state.current_query = f"{state.goal.strip()} {enrichment}"
            state.query_expanded_with_profile = True
            return f"Expanded search query with profile terms: '{enrichment}'."
    return None


async def _scout_node(state: AgentState, db) -> None:
    """Node 2: Semantic search with bounded self-correction loop."""
    target_count = max(1, min(state.limit, 3))

    for attempt in range(1, state.max_attempts + 1):
        state.search_attempts = attempt
        ranked = await tool_search_internships(
            db,
            query_text=state.current_query,
            filters=state.current_filters,
            top_k=max(state.limit * 3, 12),
        )

        added = 0
        for doc, sem_score in ranked:
            doc_id = str(doc["_id"])
            if doc_id not in state.seen_ids:
                state.seen_ids.add(doc_id)
                state.raw_candidates.append((doc, sem_score))
                added += 1

        qualifying = _count_qualifying(state)
        if qualifying >= target_count or attempt == state.max_attempts:
            state.add_trace(
                node="scout",
                tool="search_internships",
                input_summary=(
                    f"attempt={attempt}, query='{state.current_query}', "
                    f"work_mode={state.current_filters.work_mode}, "
                    f"location={state.current_filters.location}, "
                    f"domain={state.current_filters.domain}"
                ),
                output_summary=(
                    f"retrieved={len(ranked)}, new_unique={added}, "
                    f"qualifying_so_far={qualifying}"
                ),
                decision=(
                    "Enough qualifying candidates found; proceeding to Auditor."
                    if qualifying >= target_count
                    else "Reached max search attempts; proceeding to Auditor with best candidates."
                ),
            )
            break

        relaxation = _relax_for_retry(state)
        if not relaxation:
            state.add_trace(
                node="scout",
                tool="search_internships",
                input_summary=f"attempt={attempt}, query='{state.current_query}'",
                output_summary=f"retrieved={len(ranked)}, qualifying_so_far={qualifying}",
                decision="No more filters left to relax; proceeding to Auditor.",
            )
            break

        state.self_corrected = True
        state.add_trace(
            node="scout",
            tool="search_internships",
            input_summary=f"attempt={attempt}, query='{state.current_query}'",
            output_summary=f"retrieved={len(ranked)}, qualifying_so_far={qualifying}",
            decision=f"Insufficient matches (<{target_count}). Self-correcting: {relaxation}",
        )


def _auditor_node(state: AgentState) -> None:
    """Node 3: Deterministic eligibility audit of every candidate (zero LLM guessing)."""
    eligible_cards: list[AgentMatchCard] = []
    almost_cards: list[AgentMatchCard] = []
    blocked = 0

    for doc, sem_score in state.raw_candidates:
        elig = tool_check_eligibility(state.profile, doc)
        final_score = compute_final_score(
            semantic_score=sem_score,
            skill_overlap_score=elig.skill_overlap_score,
            eligibility_score=elig.eligibility_score,
        )

        if elig.status == "not_eligible":
            blocked += 1
            continue

        explained = tool_explain_match(state.profile, doc, elig, sem_score)
        card = AgentMatchCard(
            internship_id=str(doc["_id"]),
            title=doc["title"],
            company=doc["company"],
            location=doc["location"],
            work_mode=doc.get("work_mode", "hybrid"),
            domain=doc["domain"],
            apply_url=doc.get("apply_url"),
            deadline=doc.get("deadline"),
            semantic_score=round(sem_score, 4),
            final_score=final_score,
            status=elig.status,
            eligibility=elig,
            explanation=explained.explanation,
            strengths=explained.strengths,
            gaps=explained.gaps,
            action_plan=explained.action_plan,
        )
        if elig.status == "eligible":
            eligible_cards.append(card)
        else:
            almost_cards.append(card)

    eligible_cards.sort(key=lambda c: c.final_score, reverse=True)
    almost_cards.sort(key=lambda c: c.final_score, reverse=True)

    state.eligible_matches = eligible_cards[: state.limit]
    remaining = max(0, state.limit - len(state.eligible_matches))
    if state.only_eligible:
        state.almost_eligible_matches = []
    else:
        state.almost_eligible_matches = almost_cards[: max(remaining, 3)]
    state.blocked_ineligible_count = blocked

    state.add_trace(
        node="auditor",
        tool="check_eligibility",
        input_summary=f"audited={len(state.raw_candidates)} unique candidates",
        output_summary=(
            f"eligible={len(state.eligible_matches)}, "
            f"almost_eligible={len(state.almost_eligible_matches)}, "
            f"blocked_not_eligible={blocked}"
        ),
        decision="Strictly blocked ineligible roles from recommendations; passed verified cards to Coach.",
    )


def _build_14_day_plan(priority_skills: list[str]) -> list[PrepPlanItem]:
    if not priority_skills:
        return [
            PrepPlanItem(
                phase="Days 1-5",
                focus="Resume & Project Polish",
                tasks=[
                    "Tailor resume bullets to the matched required skills and measurable outcomes.",
                    "Ensure GitHub READMEs for your top 2 projects clearly show architecture and setup.",
                ],
            ),
            PrepPlanItem(
                phase="Days 6-10",
                focus="Application Sprint & Fundamentals",
                tasks=[
                    "Apply to your top shortlisted eligible roles before deadlines.",
                    "Practice core fundamentals (APIs, databases, Git, and problem solving).",
                ],
            ),
            PrepPlanItem(
                phase="Days 11-14",
                focus="Interview Readiness",
                tasks=[
                    "Prepare concise walkthroughs of your strongest projects and design trade-offs.",
                    "Do 2 mock interviews covering both technical questions and behavioral stories.",
                ],
            ),
        ]

    top = priority_skills[:3]
    primary = top[0]
    secondary = ", ".join(top[1:]) if len(top) > 1 else primary

    return [
        PrepPlanItem(
            phase="Days 1-4",
            focus=f"Core Concepts: {primary}",
            tasks=[
                f"Study fundamentals and official docs for {primary} (1-2 hours/day).",
                f"Complete 2 small hands-on exercises using {primary}.",
            ],
        ),
        PrepPlanItem(
            phase="Days 5-9",
            focus=f"Applied Mini-Project ({', '.join(top)})",
            tasks=[
                f"Build a focused mini-project combining {primary} with {secondary}.",
                "Push clean code with tests and a concise README to GitHub.",
            ],
        ),
        PrepPlanItem(
            phase="Days 10-12",
            focus="Profile & Resume Update",
            tasks=[
                f"Update your student profile (/profile/update) once comfortable with {', '.join(top)}.",
                "Re-run /search/recommend to confirm your eligibility upgrades to 'eligible'.",
            ],
        ),
        PrepPlanItem(
            phase="Days 13-14",
            focus="Targeted Applications & Review",
            tasks=[
                "Apply to your top eligible and upgraded roles with tailored project highlights.",
                "Review common interview questions tied to the missing skills you closed.",
            ],
        ),
    ]


async def _coach_node(state: AgentState) -> None:
    """Node 4: Synthesize skill-gap priorities, 14-day prep plan, and grounded summary."""
    skill_counter: Counter[str] = Counter()
    for card in state.eligible_matches + state.almost_eligible_matches:
        for skill in card.eligibility.skill_gap.missing_required:
            skill_counter[skill] += 1

    state.missing_skills_priority = [s for s, _ in skill_counter.most_common(5)]
    state.prep_plan_14_days = _build_14_day_plan(state.missing_skills_priority)

    el_count = len(state.eligible_matches)
    al_count = len(state.almost_eligible_matches)
    top_names = [
        f"{c.title} at {c.company} ({c.status})"
        for c in (state.eligible_matches + state.almost_eligible_matches)[:3]
    ]

    fallback = (
        f"Found {el_count} fully eligible and {al_count} almost-eligible internship(s) "
        f"across {state.search_attempts} search attempt(s) "
        f"(filtered out {state.blocked_ineligible_count} ineligible role(s))."
    )
    if top_names:
        fallback += f" Top picks: {'; '.join(top_names)}."
    if state.missing_skills_priority:
        fallback += (
            f" Highest-impact skills to learn next: "
            f"{', '.join(state.missing_skills_priority[:3])}."
        )
    if state.self_corrected:
        fallback += " Filters were automatically relaxed to broaden matches."

    if state.use_llm:
        fact_lines = [
            f"- Search attempts: {state.search_attempts} (self_corrected={state.self_corrected})",
            f"- Eligible matches: {el_count}; almost eligible: {al_count}; blocked ineligible: {state.blocked_ineligible_count}",
            f"- Top matches: {'; '.join(top_names) if top_names else 'None'}",
            f"- Priority missing skills: {', '.join(state.missing_skills_priority) if state.missing_skills_priority else 'None'}",
        ]
        summary, mode = await polish_coach_summary(
            goal=state.goal,
            grounded_facts="\n".join(fact_lines),
            fallback_summary=fallback,
        )
    else:
        summary, mode = fallback, "grounded-deterministic"

    state.summary = summary
    state.coach_mode = mode

    state.add_trace(
        node="coach",
        tool="explain_match + prep_planner",
        input_summary=f"top_missing_skills={state.missing_skills_priority}",
        output_summary=f"coach_mode={mode}, plan_phases={len(state.prep_plan_14_days)}",
        decision="Built grounded 14-day preparation roadmap from verified skill gaps.",
    )


async def _action_node(state: AgentState, db) -> None:
    """Node 5: Human-in-the-loop shortlist suggestions (saves only if auto_shortlist=True)."""
    candidates = (state.eligible_matches or state.almost_eligible_matches)[:3]
    doc_by_id = {str(doc["_id"]): doc for doc, _ in state.raw_candidates}
    suggestions: list[ShortlistSuggestion] = []

    for card in candidates:
        reason = (
            f"Score {card.final_score:.2f} — {card.eligibility.summary}"
        )
        saved = False
        if state.auto_shortlist and card.internship_id in doc_by_id:
            await tool_upsert_application(
                db,
                user_id=state.user_id,
                internship=doc_by_id[card.internship_id],
                app_status="shortlisted",
                note=f"Agent shortlist for goal: {state.goal[:120]}",
                source="agent",
            )
            saved = True

        suggestions.append(
            ShortlistSuggestion(
                internship_id=card.internship_id,
                title=card.title,
                company=card.company,
                status=card.status,
                reason=reason,
                saved=saved,
            )
        )

    state.shortlist_suggestions = suggestions
    state.add_trace(
        node="action",
        tool="upsert_application" if state.auto_shortlist else "propose_shortlist",
        input_summary=f"candidates={len(suggestions)}, auto_shortlist={state.auto_shortlist}",
        output_summary=f"saved={sum(1 for s in suggestions if s.saved)}",
        decision=(
            "Saved top verified matches to /applications tracker."
            if state.auto_shortlist
            else "Returned shortlist suggestions only (human-in-the-loop confirmation required to save)."
        ),
    )

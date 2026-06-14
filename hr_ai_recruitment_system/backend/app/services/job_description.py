from __future__ import annotations

from backend.app.core.models import JobRequirement


def generate_job_description(req: JobRequirement) -> str:
    return f"""# {req.role_title}

## Engagement
{req.client} is hiring {req.headcount} consultant(s) for a {req.contract_length} engagement in {req.location}.

## Responsibilities
- Lead Workday workshops across HR, IT, security, delivery, and client stakeholders.
- Configure, validate, and support {", ".join(req.required_skills[:8])}.
- Convert business requirements into tenant configuration, test scenarios, data loads, cutover tasks, and production support controls.
- Maintain audit-ready documentation for approvals, issues, risks, and client sign-off.

## Required Experience
- {req.min_experience}+ years total HR technology experience.
- Hands-on delivery experience with {", ".join(req.required_skills)}.
- Ability to work within commercial, security, onboarding, and asset constraints.

## Preferred
- Certifications: {", ".join(req.required_certifications)}.
- Domain exposure: {", ".join(req.preferred_domain)}.

## Commercial And Onboarding Guardrails
- Budget cap: INR {req.budget_lpa:g} LPA equivalent.
- Required assets: {", ".join(req.assets_required)}.
- Start window: within {req.start_window_days} days.

## Selection Process
{", ".join(req.selection_process)}.
"""


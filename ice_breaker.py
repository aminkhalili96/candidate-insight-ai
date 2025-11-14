from typing import Tuple
from urllib.parse import quote_plus

from config import fallback_to_mock_on_error, use_mock_data, use_mock_llm
from agents.linkedin_lookup_agent import lookup as linkedin_lookup_agent
from chains.custom_chains import (
    get_summary_chain,
    get_interests_chain,
    get_ice_breaker_chain,
)
from third_parties.linkedin import scrape_linkedin_profile
from output_parsers import (
    Summary,
    IceBreaker,
    TopicOfInterest,
)
from services.image_fetcher import build_photo_src

DEFAULT_PROFILE_PICTURE_URL = "https://placehold.co/300x300?text=Profile"


def ice_break_with(
    name: str,
    linkedin_url: str | None = None,
) -> Tuple[Summary, TopicOfInterest, IceBreaker, str, str]:
    mock_data_enabled = use_mock_data()
    linkedin_data = {}
    resolved_linkedin_url: str | None = linkedin_url

    if mock_data_enabled:
        linkedin_data = scrape_linkedin_profile(
            "mock",
            mock=True,
            profile_name=name,
        )
    else:
        try:
            if resolved_linkedin_url is None:
                resolved_linkedin_url = linkedin_lookup_agent(name=name)
            linkedin_data = scrape_linkedin_profile(
                linkedin_profile_url=resolved_linkedin_url,
                mock=False,
            )
        except Exception as exc:
            if not fallback_to_mock_on_error():
                raise RuntimeError(
                    "Unable to fetch LinkedIn data. Set USE_MOCK_DATA=true to run in offline mode."
                ) from exc
            mock_data_enabled = True
            linkedin_data = scrape_linkedin_profile(
                "mock",
                mock=True,
                profile_name=name,
            )

    if mock_data_enabled or use_mock_llm():
        return _build_mock_outputs(linkedin_data, requested_name=name)

    summary_chain = get_summary_chain()
    interests_chain = get_interests_chain()
    ice_breaker_chain = get_ice_breaker_chain()

    try:
        summary_and_facts: Summary = summary_chain.invoke({"information": linkedin_data})
        interests: TopicOfInterest = interests_chain.invoke({"information": linkedin_data})
        ice_breakers: IceBreaker = ice_breaker_chain.invoke({"information": linkedin_data})
    except Exception as exc:
        if fallback_to_mock_on_error():
            return _build_mock_outputs(linkedin_data, requested_name=name)
        raise RuntimeError(
            "Unable to generate insights. Set USE_MOCK_LLM=true for offline mode."
        ) from exc

    picture_url = build_photo_src(
        _resolve_photo_url(linkedin_data, requested_name=name),
        name,
    )
    profile_url = resolved_linkedin_url or _resolve_profile_url(
        linkedin_data, requested_name=name
    )

    return (
        summary_and_facts,
        interests,
        ice_breakers,
        picture_url,
        profile_url,
    )


if __name__ == "__main__":
    pass


def _build_mock_outputs(
    data: dict,
    requested_name: str | None = None,
) -> Tuple[Summary, TopicOfInterest, IceBreaker, str, str]:
    name = requested_name or data.get("fullName") or data.get("full_name") or "This professional"
    headline = data.get("headline") or data.get("title") or "a seasoned professional"
    location = data.get("location") or data.get("city")
    positions = data.get("positions") if isinstance(data.get("positions"), list) else []
    company = None
    if positions:
        first_role = positions[0] or {}
        company = first_role.get("companyName") or (
            (first_role.get("company") or {}).get("name")
        )

    custom_summary = data.get("summary")
    if custom_summary:
        summary_text = custom_summary
    else:
        summary_parts = [f"{name} is {headline}"]
        if company:
            summary_parts.append(f"currently contributing at {company}")
        if location:
            summary_parts.append(f"based in {location}")
        summary_text = ", ".join(summary_parts) + "."

    education_entries = (
        data.get("education") if isinstance(data.get("education"), list) else []
    )
    education = None
    if education_entries:
        edu = education_entries[0] or {}
        education = edu.get("school") or edu.get("schoolName")

    skills = data.get("skills") if isinstance(data.get("skills"), list) else []

    facts = data.get("facts") if isinstance(data.get("facts"), list) else []
    if not facts:
        if company:
            facts.append(f"Leads impactful projects with the team at {company}.")
        if education:
            facts.append(f"Alumni of {education}.")
        if skills:
            facts.append(
                "Skilled in " + ", ".join(skills[:3]) + (" and more" if len(skills) > 3 else "")
            )
        if not facts:
            facts.append("Actively builds meaningful professional connections on LinkedIn.")

    topics = (
        data.get("topics_of_interest")
        if isinstance(data.get("topics_of_interest"), list)
        else None
    )
    if not topics:
        topics = skills[:3] if skills else ["emerging tech", "career growth", "mentorship"]

    city = data.get("city") or (data.get("location") or "their city")
    ice_breakers = (
        data.get("ice_breakers")
        if isinstance(data.get("ice_breakers"), list)
        else None
    )
    if not ice_breakers:
        ice_breakers = [
            f"Ask {name.split()[0]} about recent wins at {company}."
            if company
            else f"Learn what {name.split()[0]} is most excited about this quarter.",
            f"Swap stories about events happening around {city}." if city else "Compare favorite industry events.",
        ]

    picture_url = build_photo_src(
        _resolve_photo_url(data, requested_name=name),
        name,
    )
    profile_url = _resolve_profile_url(data, requested_name=name)

    return (
        Summary(summary=summary_text, facts=facts),
        TopicOfInterest(topics_of_interest=topics),
        IceBreaker(ice_breakers=ice_breakers),
        picture_url,
        profile_url,
    )


def _resolve_photo_url(data: dict, requested_name: str | None = None) -> str:
    data_name = _extract_name(data)
    different_person = _names_clearly_different(data_name, requested_name)
    candidate_keys = (
        "photoUrl",
        "photo",
        "profileImage",
        "imageUrl",
        "picture_url",
    )
    for key in candidate_keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            if different_person:
                continue
            return value

    if requested_name:
        return f"https://placehold.co/300x300?text={quote_plus(requested_name)}"

    return DEFAULT_PROFILE_PICTURE_URL


def _resolve_profile_url(data: dict, requested_name: str | None = None) -> str:
    data_name = _extract_name(data)
    different_person = _names_clearly_different(data_name, requested_name)
    candidate_keys = (
        "profileUrl",
        "publicProfileUrl",
        "profile_url",
        "linkedin_url",
        "url",
    )
    for key in candidate_keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            if different_person:
                continue
            return value

    if requested_name:
        return f"https://www.linkedin.com/search/results/all/?keywords={quote_plus(requested_name)}"

    return "https://www.linkedin.com"


def _extract_name(data: dict) -> str:
    return (data.get("fullName") or data.get("full_name") or "").strip()


def _names_clearly_different(data_name: str, requested_name: str | None) -> bool:
    if not data_name or not requested_name:
        return False
    data_clean = data_name.lower()
    request_clean = requested_name.strip().lower()
    return request_clean not in data_clean and data_clean not in request_clean

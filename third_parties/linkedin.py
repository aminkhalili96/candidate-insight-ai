import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

from config import require_env

load_dotenv()

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
MOCK_PROFILE_PATH = FIXTURES_DIR / "mock_profiles.json"


def scrape_linkedin_profile(
    linkedin_profile_url: str,
    mock: bool = False,
    profile_name: str | None = None,
):
    """Scrape information from LinkedIn profiles."""

    if mock:
        return _load_mock_profile(profile_name)

    api_key = require_env("SCRAPIN_API_KEY")
    api_endpoint = "https://api.scrapin.io/enrichment/profile"
    params = {
        "apikey": api_key,
        "linkedInUrl": linkedin_profile_url,
    }
    response = requests.get(
        api_endpoint,
        params=params,
        timeout=10,
    )

    response.raise_for_status()

    json_response = response.json()
    data = json_response.get("person")

    if data is None:
        if isinstance(json_response, dict) and "person" not in json_response:
            data = json_response
        else:
            raise ValueError(
                f"LinkedIn API returned no person data. Response: {json_response}"
            )

    if isinstance(data, dict):
        data = {
            k: v
            for k, v in data.items()
            if v not in ([], "", None) and k not in ["certifications"]
        }
    else:
        raise ValueError(f"Expected dict but got {type(data)}: {data}")

    return data


def _load_mock_profile(profile_name: str | None) -> dict:
    if not MOCK_PROFILE_PATH.exists():
        raise FileNotFoundError(
            f"Mock profile not found at {MOCK_PROFILE_PATH}. Please add fixture data."
        )

    with MOCK_PROFILE_PATH.open("r", encoding="utf-8") as file:
        profiles = json.load(file)

    if isinstance(profiles, dict):
        normalized_name = (profile_name or "").strip().lower()
        if normalized_name:
            data = profiles.get(normalized_name, {})
        else:
            data = profiles.get("default") or next(
                (value for value in profiles.values() if isinstance(value, dict)),
                {},
            )
    else:
        data = profiles

    if not isinstance(data, dict):
        raise ValueError(
            f"Mock profile data must be a dict but received {type(data)}: {data}"
        )

    return data


if __name__ == "__main__":
    print(
        scrape_linkedin_profile(
            linkedin_profile_url="https://www.linkedin.com/in/eden-marco/"
        ),
    )

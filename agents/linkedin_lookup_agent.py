import os

from config import use_mock_data
from tools.tools import get_profile_url_tavily


def lookup(name: str) -> str:
    """Return a LinkedIn profile URL for the given name."""

    if use_mock_data():
        return os.getenv("MOCK_LINKEDIN_URL", "https://www.linkedin.com/in/john-doe")

    return get_profile_url_tavily(name)

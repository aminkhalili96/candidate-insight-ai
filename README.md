# Candidate Insight AI

Lightweight Flask app that generates conversation starters using LinkedIn data and LangChain chains.  

## Local Development

1. Create a virtual environment using Python 3.11+.
2. Install dependencies: `pip install -e .` (or `pipenv install`).
3. Run tests with `pytest`.
4. Start the app: `flask --app app run`.

Environment flags:
- `USE_MOCK_DATA=true` and `USE_MOCK_LLM=true` keep everything offline.
- `USE_PROFILE_PHOTO_PROXY=false` sends the LinkedIn photo URL directly to the browser (useful when the backend cannot reach LinkedIn). Leave it unset/true to proxy through `/profile-photo`.
- The search box accepts either a plain name (uses Tavily lookup) or a full LinkedIn profile URL (skips the lookup and fetches that exact profile).

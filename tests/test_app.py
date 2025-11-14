import os
import sys
from importlib import reload
from pathlib import Path

os.environ["USE_MOCK_DATA"] = "true"
os.environ["USE_MOCK_LLM"] = "true"

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import app as flask_app  # noqa: E402

reload(flask_app)
app = flask_app.app


def test_process_endpoint_returns_expected_payload():
    client = app.test_client()
    response = client.post("/process", data={"name": "Eden Marco"})

    assert response.status_code == 200

    payload = response.get_json()
    assert payload["summary_and_facts"]["summary"]
    assert len(payload["summary_and_facts"]["facts"]) > 0
    assert len(payload["ice_breakers"]["ice_breakers"]) == 2
    assert len(payload["interests"]["topics_of_interest"]) > 0
    picture_src = payload["picture_url"]
    assert picture_src.startswith(("/profile-photo", "data:", "http"))
    assert payload["profile_url"]
    assert "linkedin.com" in payload["profile_url"]

import os
import base64
from urllib.parse import urlparse, unquote

from flask import Flask, render_template, request, jsonify, Response
from dotenv import load_dotenv

load_dotenv()

from ice_breaker import ice_break_with
from services.image_fetcher import fetch_photo_content, placeholder_svg_bytes


app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    try:
        raw_input = request.form["name"]
        name = raw_input.strip()
        if not name or not name.strip():
            return jsonify({"error": "Please enter a name"}), 400

        linkedin_url = _extract_linkedin_url(raw_input)
        if linkedin_url:
            name = _derive_name_from_linkedin_url(linkedin_url) or name.strip()
        
        (
            summary_and_facts,
            interests,
            ice_breakers,
            profile_pic_url,
            profile_url,
        ) = ice_break_with(
            name=name,
            linkedin_url=linkedin_url,
        )
        return jsonify(
            {
                "summary_and_facts": summary_and_facts.to_dict(),
                "interests": interests.to_dict(),
                "ice_breakers": ice_breakers.to_dict(),
                "picture_url": profile_pic_url,
                "profile_url": profile_url,
            }
        )
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        return jsonify({"error": f"An error occurred: {error_msg}"}), 500


@app.route("/profile-photo")
def profile_photo_proxy():
    token = request.args.get("token")
    name = request.args.get("name")
    if not token:
        return Response(placeholder_svg_bytes(name), mimetype="image/svg+xml", status=400)

    try:
        raw_url = base64.urlsafe_b64decode(token.encode("utf-8")).decode("utf-8")
        content_type, content = fetch_photo_content(raw_url)
        return Response(content, mimetype=content_type)
    except Exception:
        return Response(placeholder_svg_bytes(name), mimetype="image/svg+xml")


def _str_to_bool(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _extract_linkedin_url(value: str | None) -> str | None:
    text = (value or "").strip()
    if not text:
        return None
    if not text.lower().startswith("http"):
        text = "https://" + text.lstrip("/")
    parsed = urlparse(text)
    host = (parsed.netloc or "").lower()
    if "linkedin.com" not in host:
        return None
    scheme = parsed.scheme or "https"
    if scheme not in {"http", "https"}:
        scheme = "https"
    normalized = f"{scheme}://{parsed.netloc}{parsed.path}"
    if parsed.query:
        normalized += f"?{parsed.query}"
    return normalized


def _derive_name_from_linkedin_url(url: str) -> str | None:
    parsed = urlparse(url)
    slug = parsed.path.rstrip("/").split("/")[-1]
    slug = unquote(slug)
    slug = slug.replace("-", " ").replace("_", " ").strip()
    if slug:
        return " ".join(part.capitalize() for part in slug.split())
    return None


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("PORT", os.getenv("FLASK_PORT", 5002)))
    debug = _str_to_bool(os.getenv("FLASK_DEBUG", "1"))
    app.run(host=host, debug=debug, port=port)

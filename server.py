from flask import Flask, request, jsonify, send_from_directory
from logic import get_picks

# The HTML page lives in the "static" folder as static/index.html
app = Flask(__name__, static_folder="static", static_url_path="")


@app.route("/")
def home():
    return send_from_directory("static", "index.html")


@app.route("/api/picks", methods=["POST"])
def picks():
    data = request.get_json(silent=True) or {}
    skills = data.get("skills", [])

    if not isinstance(skills, list) or not skills:
        return jsonify({"error": "Pick at least one skill."}), 400

    # Keep input small and clean: max 5 skills, short text only
    skills = [str(s).strip()[:30] for s in skills if str(s).strip()][:5]
    if not skills:
        return jsonify({"error": "Pick at least one skill."}), 400

    return jsonify(get_picks(skills))


if __name__ == "__main__":
    app.run(debug=True, port=8000)
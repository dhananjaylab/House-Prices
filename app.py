import os
import openai
import pandas as pd
from flask import Flask, request, render_template, redirect, url_for

# Use existing templates location
app = Flask(__name__, template_folder="static/templates")
openai.api_key = os.getenv("OPENAI_API_KEY")


@app.route("/", methods=("GET", "POST"))
def index():
    # Handle zip search from the home page
    if request.method == "POST" and "zip_code" in request.form:
        zip_code = request.form.get("zip_code", "").strip()
        try:
            df = pd.read_csv("real_estate.csv", dtype=str)
            myData = df[df["zip"] == zip_code]
        except Exception:
            # If CSV read fails, return an empty DataFrame-like object to template
            myData = pd.DataFrame()
        return render_template("reports.html", zip_code=zip_code, myData=myData)

    # Regular GET shows the index page
    return render_template("index.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/thanks", methods=("POST",))
def thanks():
    # Collect submitted contact form fields and show confirmation
    first_name = request.form.get("first_name", "")
    last_name = request.form.get("last_name", "")
    realtor_id = request.form.get("id", "")
    msg = request.form.get("msg", "")
    return render_template("thanks.html", first_name=first_name, last_name=last_name, id=realtor_id, msg=msg)


# Optional: a separate route for logo generation (keeps functionality separate)
@app.route("/generate", methods=("POST",))
def generate_logo():
    if not openai.api_key:
        return "OpenAI API key not set", 400

    text = request.form.get("text", "")
    color = request.form.get("color", "")
    number = request.form.get("number", "1")
    try:
        response = openai.Image.create(
            prompt=generate_prompt(text, color),
            n=min(int(number), 5),
            size="256x256",
        )
    except Exception as e:
        # Avoid crashing the whole app on API errors
        return f"OpenAI request failed: {e}", 500

    return render_template("index.html", result=response)


def generate_prompt(text, color):
    return (
        "You are a experienced, professional, highly skilled logo designer. your task to generate logo by taking user "
        "input of brand name and color.you can use any shades, variations of provided color to make it appealing. "
        "Instructions: 1. Include whole text, Do not try to be creative on text sample. 2. Generate real-life logo "
        "3. make it professionalModern, symmetrical, balanced, centered, professional-looking,"
        f'  letter mark logo that incorporates the company name: "{text}", {color} color'
    )


if __name__ == "__main__":
    # Enable debug for development so you see stack traces locally
    app.run(host="127.0.0.1", port=5050, debug=True)
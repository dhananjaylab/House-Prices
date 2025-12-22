import os
import json
import pandas as pd
from flask import Flask, request, render_template, redirect, url_for, session
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, template_folder="static/templates")
app.secret_key = os.getenv("SECRET_KEY", "realtor_secret_key")

# Initialize OpenAI Client if key provided
_openai_key = os.getenv("OPENAI_API_KEY")
if _openai_key:
    client = OpenAI(api_key=_openai_key)
else:
    client = None
    print("Warning: OPENAI_API_KEY not set; image generation disabled.")

def get_data():
    try:
        return pd.read_csv("real_estate.csv")
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return pd.DataFrame()

@app.route("/", methods=["GET"])
def index():
    # Pass saved logos from session to the index template
    return render_template("index.html", saved_logos=session.get('logos', []))

@app.route("/reports", methods=["GET", "POST"])
def reports():
    # Support GET (show empty reports page) and POST (search)
    if request.method == "GET":
        return render_template("reports.html", zip_code="", myData=pd.DataFrame(), chart_labels=json.dumps([]), chart_values=json.dumps([]), ai_enabled=bool(client))

    zip_code = request.form.get("zip_code", "").strip()
    df = get_data()
    
    if not df.empty and zip_code:
        # Filter data
        myData = df[df["zip"].astype(str) == zip_code].copy()
        
        if myData.empty:
            return render_template("reports.html", zip_code=zip_code, myData=myData, ai_enabled=bool(client))

        # Ensure numeric price for aggregations
        myData['price'] = pd.to_numeric(myData['price'], errors='coerce')
        # --- Feature: Data Visualization (Chart.js Data) ---
        chart_df = myData.groupby('beds')['price'].mean().reset_index()
        chart_labels = chart_df['beds'].tolist()
        chart_values = chart_df['price'].tolist()

        # Simple analytics
        avg_price = myData['price'].mean()

        return render_template("reports.html", 
                               zip_code=zip_code, 
                               myData=myData, 
                               avg_price=round(avg_price, 2),
                               chart_labels=json.dumps(chart_labels),
                               chart_values=json.dumps(chart_values),
                               ai_enabled=bool(client))
    
    return render_template("reports.html", zip_code=zip_code, myData=pd.DataFrame(), chart_labels=json.dumps([]), chart_values=json.dumps([]), ai_enabled=bool(client))

@app.route("/generate", methods=["POST"])
def generate_logo():
    if not client:
        return "OpenAI API key not set", 400

    brand_name = request.form.get("text", "Real Estate")
    color = request.form.get("color", "blue")
    
    try:
        response = client.images.generate(
            model="dall-e-2",
            prompt=f"Professional modern symmetrical letter mark logo for a real estate company named '{brand_name}', theme color {color}, high resolution, centered.",
            n=1,
            size="256x256",
        )
        image_url = response.data[0].url
        return render_template("index.html", logo_url=image_url)
    except Exception as e:
        return f"AI Generation Error: {e}", 500

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/thanks", methods=["POST"])
def thanks():
    context = {
        "first_name": request.form.get("first_name", ""),
        "last_name": request.form.get("last_name", ""),
        "id": request.form.get("id", ""),
        "msg": request.form.get("msg", "")
    }
    return render_template("thanks.html", **context)

@app.route('/ai-description', methods=['POST'])
def ai_description():
    if not client:
        return {"error": "OpenAI API key not set"}, 400
    data = request.json or {}
    prompt = f"""Write a professional, catchy 2-sentence real estate listing for a house at {data.get('street')}, {data.get('city')}. Specs: {data.get('beds')} beds, {data.get('baths')} baths, {data.get('sq__ft')} sqft. Price: ${data.get('price')}.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        return {"description": response.choices[0].message.content}
    except Exception as e:
        return {"error": str(e)}, 500

@app.route('/save-logo', methods=['POST'])
def save_logo():
    logo_url = request.form.get('logo_url')
    if 'logos' not in session:
        session['logos'] = []
    session['logos'].append(logo_url)
    session.modified = True
    return redirect(url_for('index'))
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)

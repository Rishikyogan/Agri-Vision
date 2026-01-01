from flask import Flask, request, jsonify, render_template_string
import google.generativeai as genai
from PIL import Image
import io
import base64
import json
import os 

print("✅ AgriVision server is starting...")
app = Flask(__name__)

# --- CONFIGURATION ---

# IMPORTANT: REPLACE THIS WITH YOUR ACTUAL GEMINI API KEY!
GEMINI_API_KEY = "AIzaSyAapLfAIWiP5KYpTuc4NlQqqPL1FTqcumg" 
genai.configure(api_key=GEMINI_API_KEY)

# Using gemini-2.5-flash for the latest stable, multimodal performance
model = genai.GenerativeModel('gemini-2.5-flash') 

# --- HELPER FUNCTIONS ---

def base64_to_image(base64_string):
    """Decodes a base64 string to a PIL Image object."""
    image_data = base64.b64decode(base64_string)
    return Image.open(io.BytesIO(image_data))

# ---------------- HTML + CSS + JS IN THIS FILE ----------------

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <title>🌿 AgriVision Pro: AI Farming Platform</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css">
  <style>
    :root {
      --color-primary: #1b5e20; /* Darker, Professional Green */
      --color-secondary: #4caf50; /* Highlight Green */
      --color-background-overlay: rgba(255, 255, 255, 0.9); /* Slightly more transparent white */
      --color-light: #ffffff;
      --color-dark: #333333;
      --color-accent: #ffb300; /* Amber/Gold for News/Highlights */
      --shadow-default: 0 6px 20px rgba(0, 0, 0, 0.15);
      --border-radius-default: 12px;
    }
    body {
      font-family: 'Arial', sans-serif;
      margin: 0;
      padding: 0;
      color: var(--color-dark);
      line-height: 1.6;
      /* Set a dark, noticeable background color if images fail */
      background: #444444; 
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }

    /* --- SLIDING BACKGROUND STYLES (FINAL CHECK) --- */
    .background-container {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        z-index: -1; 
        overflow: hidden;
        background-color: #333; 
    }
    .slide-image {
        position: absolute;
        width: 100%;
        height: 100%;
        background-size: cover;
        background-position: center;
        opacity: 0;
        transition: opacity 2s ease-in-out; 
        filter: blur(5px) brightness(0.8); /* Slightly blur and darken the images */
    }
    .slide-image.active {
        opacity: 1;
    }

    /* News Ticker */
    .news-ticker {
        background: var(--color-primary);
        color: var(--color-light);
        padding: 10px 0;
        font-size: 0.9em;
        white-space: nowrap;
        overflow: hidden;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
    }
    .news-content {
        display: inline-block;
        padding-left: 100%;
        animation: ticker 25s linear infinite;
    }
    @keyframes ticker {
        0% { transform: translate3d(0, 0, 0); }
        100% { transform: translate3d(-100%, 0, 0); }
    }

    /* Main Content Area */
    .main-content {
        flex-grow: 1;
        padding: 40px 20px;
        max-width: 800px;
        margin: 0 auto;
        width: 100%;
    }

    /* Header */
    h1 {
      text-align: center;
      color: var(--color-primary);
      margin-bottom: 30px;
      padding: 10px;
      font-size: 2.8em;
      background: var(--color-background-overlay);
      border-radius: var(--border-radius-default);
      box-shadow: var(--shadow-default);
    }

    /* Cards (replacing .box) */
    .card {
      /* Ensure strong transparency to show background image */
      background: rgba(255, 255, 255, 0.85); 
      padding: 30px;
      margin-bottom: 25px;
      border-radius: var(--border-radius-default);
      box-shadow: var(--shadow-default);
      backdrop-filter: blur(2px); 
    }
    
    h2 {
      color: var(--color-primary);
      border-bottom: 2px solid var(--color-secondary);
      padding-bottom: 10px;
      margin-top: 0;
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 1.5em;
    }
    
    /* Form Elements & Buttons */
    button {
      padding: 12px 20px;
      background: var(--color-secondary);
      color: var(--color-light);
      border: none;
      border-radius: 6px;
      cursor: pointer;
      font-size: 1em;
      transition: background 0.3s, transform 0.1s;
      margin-top: 15px;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }
    button:hover {
      background: var(--color-primary);
    }
    button:active {
      transform: scale(0.98);
    }
    input[type="file"], textarea, select {
      width: 100%;
      padding: 12px;
      margin: 10px 0;
      border: 1px solid #ccc;
      border-radius: 6px;
      box-sizing: border-box;
      resize: vertical;
      background-color: var(--color-light);
    }
    #chatInput {
      height: 120px;
    }
    
    /* Result Display Styling */
    .result-section {
      margin-top: 25px;
      padding: 20px;
      border: 1px solid #e0e0e0;
      background: rgba(255, 255, 255, 0.8);
      border-radius: 6px;
      color: var(--color-dark);
    }
    .result-section h3 {
      color: var(--color-primary);
      margin-top: 0;
      font-size: 1.3em;
    }
    .solution-detail {
        border-left: 4px solid var(--color-accent); 
        padding-left: 15px; 
        margin-top: 15px;
        margin-bottom: 15px;
    }
    .solution-detail h4 {
        color: var(--color-dark);
        margin-top: 0.8em;
        margin-bottom: 0.5em;
        font-size: 1.1em;
    }
    
    /* Table Styling */
    table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 15px;
      font-size: 0.9em;
    }
    th, td {
      border: 1px solid #e0e0e0;
      padding: 12px;
      text-align: left;
    }
    th {
      background-color: var(--color-primary);
      color: var(--color-light);
      font-weight: bold;
      text-align: center;
    }
    tr:nth-child(even) {
      background-color: #f7f7f7;
    }

    /* Loading Spinner */
    .spinner {
      border: 4px solid #f3f3f3;
      border-top: 4px solid var(--color-accent);
      border-radius: 50%;
      width: 20px;
      height: 20px;
      animation: spin 1s linear infinite;
      margin-right: 10px;
      display: none;
    }
    @keyframes spin {
      0% { transform: rotate(0deg); }
      100% { transform: rotate(360deg); }
    }
    .loading .spinner {
        display: inline-block;
    }

    /* TTS Controls */
    .tts-controls {
        display: flex;
        gap: 10px;
        margin-top: 15px;
        justify-content: flex-start;
    }
    .tts-controls button {
        margin-top: 0; /* Override button margin */
        padding: 8px 15px;
        font-size: 0.9em;
    }

    
    /* Responsive Adjustments */
    @media (max-width: 600px) {
        .main-content { padding: 20px 10px; }
        h1 { font-size: 2em; }
        .card { padding: 20px; }
        table, th, td { font-size: 0.8em; padding: 8px; }
    }
  </style>
</head>
<body>

<div class="background-container">
    <div id="slideshow-container">
        </div>
</div>

<div class="news-ticker">
    <div class="news-content" id="newsContent">
        <i class="fas fa-bullhorn"></i> **Global Agri News:** AI-powered irrigation saves 30% water in drought areas. --- <i class="fas fa-hand-holding-usd"></i> **Market Watch:** Wheat prices up 2% after unexpected cold snap in North America. --- <i class="fas fa-flask"></i> **Research Focus:** New biopesticide shows 98% efficacy against cotton bollworm. --- <i class="fas fa-tractor"></i> **Tech Update:** Autonomous planting drones now 4x faster than traditional methods.
    </div>
</div>

<div class="main-content">

  <h1><i class="fas fa-seedling"></i> AgriVision Pro</h1>
  <p style="text-align:center; margin-top:-20px; margin-bottom: 40px; font-weight: bold; color: var(--color-light); text-shadow: 1px 1px 2px #000;">
    The intelligent platform for modern, sustainable agriculture.
  </p>


  <div class="card">
    <h2><i class="fas fa-layer-group"></i> 1. Soil & Crop Planning </h2>
    <p>Upload a soil sample image to get instant analysis and optimal crop recommendations.</p>
    <input type="file" id="soilImage" accept="image/*" required>
    <button onclick="analyzeSoil()" id="soilBtn">
      <span class="spinner" id="soilSpinner"></span> Get Soil Analysis
    </button>
    <div id="soilResult" class="result-section" style="display:none;"></div>
  </div>

  <div class="card">
    <h2><i class="fas fa-leaf"></i> 2. Disease Detection & Cure</h2>
    <p>Upload a picture of a diseased plant or leaf for fast identification and treatment solutions.</p>
    <input type="file" id="leafImage" accept="image/*" required>
    <button onclick="analyzeLeaf()" id="leafBtn">
      <span class="spinner" id="leafSpinner"></span> Detect Plant Disease
    </button>
    <div id="leafResult" class="result-section" style="display:none;"></div>
  </div>

  <div class="card">
    <h2><i class="fas fa-comments"></i> 3. Multi-Language Agri Chatbot</h2>
    <p>Ask any farming question and get an expert answer in your preferred language.</p>

    <label for="language">Select Language:</label>
    <select id="language">
      <option value="en">English (en)</option>
      <option value="hi">हिन्दी (Hindi - hi)</option>
      <option value="bn">বাংলা (Bengali - bn)</option>
      <option value="te">తెలుగు (Telugu - te)</option>
      <option value="mr">मराठी (Marathi - mr)</option>
      <option value="ta">தமிழ் (Tamil - ta)</option>
      <option value="ur">اردو (Urdu - ur)</option>
      <option value="gu">ગુજરાતી (Gujarati - gu)</option>
      <option value="kn">ಕನ್ನಡ (Kannada - kn)</option>
      <option value="ml">മലയാളം (Malayalam - ml)</option>
      <option value="pa">ਪੰਜਾਬੀ (Punjabi - pa)</option>
      <option value="or">ଓଡ଼ିଆ (Oriya - or)</option>
      <option value="as">অসমীয়া (Assamese - as)</option>
    </select>

    <label for="chatInput">Question:</label>
    <textarea id="chatInput" placeholder="What is the best way to compost kitchen waste?"></textarea>

    <div style="display:flex; gap:10px; justify-content: flex-end;">
      <button onclick="startMic()" style="background:#00bcd4;">
        <i class="fas fa-microphone"></i> Start Mic
      </button>
      <button onclick="sendChat()" id="chatBtn" style="flex-grow: 1;">
        <span class="spinner" id="chatSpinner"></span> Send Query
      </button>
    </div>

    <div id="chatResult" class="result-section" style="display:none;">
      <h3><i class="fas fa-reply"></i> AI Response</h3>
      <p id="chatReplyText"></p>
      <div class="tts-controls">
        <button onclick="toggleSpeech()" id="ttsBtn" style="background:#f44336; display:none;">
          <i class="fas fa-volume-up"></i> Speak
        </button>
        <button onclick="pauseSpeech()" id="pauseBtn" style="background:#ff9800; display:none;">
          <i class="fas fa-pause"></i> Pause
        </button>
        <button onclick="stopSpeech()" id="stopBtn" style="background:#607d8b; display:none;">
          <i class="fas fa-stop"></i> Stop
        </button>
      </div>
    </div>
  </div>

</div>

<script>

// --- SLIDING BACKGROUND LOGIC (RELIABLE IMAGE SOURCES) ---
const backgroundImages = [
    // Using reliable, stable public domain image links focused on agriculture
    'https://upload.wikimedia.org/wikipedia/commons/b/b3/Rice_paddy_field.jpg',
    'https://live.staticflickr.com/561/21437149302_5786a3b2b4_b.jpg',
    'https://c2.staticflickr.com/4/3941/15609425475_b3a7268d0d_b.jpg',
    'https://upload.wikimedia.org/wikipedia/commons/e/e0/Soil_sample.jpg',
    'https://live.staticflickr.com/3932/15538605552_a1b9454170_b.jpg',
    'https://live.staticflickr.com/65535/49694468202_6846f414a9_b.jpg',
    'https://live.staticflickr.com/5450/9309623237_2b254a6686_b.jpg',
    'https://live.staticflickr.com/7123/7625143306_c0c59828e8_b.jpg',
    'https://live.staticflickr.com/4458/37395045056_079893d500_b.jpg',
    'https://live.staticflickr.com/4134/4919794025_9586146a4d_b.jpg'
];

let currentSlide = 0;
const slideDuration = 8000; // 8 seconds per slide
let speechUtterance = null; // Variable to hold the speech object

function initSlideshow() {
    const container = document.getElementById('slideshow-container');
    
    // Create image elements
    backgroundImages.forEach((url, index) => {
        const div = document.createElement('div');
        div.className = 'slide-image';
        div.style.backgroundImage = `url('${url}')`;
        div.id = `slide-${index}`;
        container.appendChild(div);
    });

    // Start the slideshow
    showSlide(currentSlide);
    setInterval(nextSlide, slideDuration);
}

function showSlide(index) {
    const slides = document.querySelectorAll('.slide-image');
    slides.forEach(slide => slide.classList.remove('active'));
    if (slides[index]) {
        slides[index].classList.add('active');
    }
}

function nextSlide() {
    currentSlide = (currentSlide + 1) % backgroundImages.length;
    showSlide(currentSlide);
}

// Ensure slideshow starts after the page loads
document.addEventListener('DOMContentLoaded', initSlideshow);


// --- UTILITY FUNCTIONS ---
function toggleLoading(btnId, spinnerId, isLoading) {
    const btn = document.getElementById(btnId);
    const spinner = document.getElementById(spinnerId);
    btn.disabled = isLoading;
    btn.classList.toggle('loading', isLoading);
    spinner.style.display = isLoading ? 'inline-block' : 'none';
}

function toBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = error => reject(error);
    reader.readAsDataURL(file);
  });
}

// --- SPEECH CONTROL FUNCTIONS (NEW) ---
function updateTTSControls(show) {
    document.getElementById('ttsBtn').style.display = show ? 'inline-flex' : 'none';
    document.getElementById('pauseBtn').style.display = 'none';
    document.getElementById('stopBtn').style.display = 'none';
}

function toggleSpeech() {
    // Stop any currently speaking audio
    if (speechSynthesis.speaking) {
        speechSynthesis.cancel();
    }

    const replyText = document.getElementById('chatReplyText').textContent;
    const lang = document.getElementById('language').value;

    if (replyText) {
        speechUtterance = new SpeechSynthesisUtterance(replyText);
        speechUtterance.lang = lang;
        
        speechUtterance.onstart = () => {
            document.getElementById('ttsBtn').style.display = 'none';
            document.getElementById('pauseBtn').style.display = 'inline-flex';
            document.getElementById('stopBtn').style.display = 'inline-flex';
            document.getElementById('pauseBtn').innerHTML = '<i class="fas fa-pause"></i> Pause';
        };

        speechUtterance.onend = () => {
            document.getElementById('ttsBtn').style.display = 'inline-flex';
            document.getElementById('pauseBtn').style.display = 'none';
            document.getElementById('stopBtn').style.display = 'none';
        };

        speechSynthesis.speak(speechUtterance);
    }
}

function pauseSpeech() {
    if (speechSynthesis.speaking && !speechSynthesis.paused) {
        speechSynthesis.pause();
        document.getElementById('pauseBtn').innerHTML = '<i class="fas fa-play"></i> Resume';
    } else if (speechSynthesis.paused) {
        speechSynthesis.resume();
        document.getElementById('pauseBtn').innerHTML = '<i class="fas fa-pause"></i> Pause';
    }
}

function stopSpeech() {
    speechSynthesis.cancel();
    updateTTSControls(true); // Show the Speak button again
}


// --- SOIL ANALYSIS ---
async function analyzeSoil(){
  const btnId = 'soilBtn';
  const spinnerId = 'soilSpinner';
  const resultDiv = document.getElementById("soilResult");
  resultDiv.style.display = 'none';
  resultDiv.innerHTML = '';

  let file = document.getElementById("soilImage").files[0];
  if (!file) {
    alert("Please select a soil image first.");
    return;
  }
  
  try {
    toggleLoading(btnId, spinnerId, true);
    let base64 = await toBase64(file);

    const res = await fetch("/analyze_soil", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body: JSON.stringify({image:base64})
    });

    const data = await res.json();
    resultDiv.style.display = 'block';

    if(data.table && data.soil){
      let tableHTML = `<h3><i class="fas fa-clipboard-check"></i> Analysis Complete</h3>
                         <p><strong>Soil Type:</strong> <span style="color:var(--color-primary);">${data.soil}</span></p>
                         <h4>Optimal Crop Recommendations:</h4>
                         <table>
                           <tr>
                             <th>Crop</th><th>Climate</th><th>Fertilizer</th><th>Pesticide</th><th>Yield</th>
                           </tr>`;
      data.table.forEach(r=>{
        tableHTML += `<tr>
                         <td>${r.crop}</td>
                         <td>${r.climate}</td>
                         <td>${r.fertilizer}</td>
                         <td>${r.pesticide}</td>
                         <td>${r.yield}</td>
                       </tr>`;
      });
      tableHTML += "</table>";
      resultDiv.innerHTML = tableHTML;
    }
    else {
      resultDiv.innerHTML = `<p style="color:red;">Error or incomplete response. Raw data: ${data.result || JSON.stringify(data)}</p>`;
    }

  } catch (error) {
    console.error("Soil analysis failed:", error);
    resultDiv.style.display = 'block';
    resultDiv.innerHTML = `<p style="color:red;">An error occurred: ${error.message}. Please check console for details.</p>`;
  } finally {
    toggleLoading(btnId, spinnerId, false);
  }
}

// --- DISEASE DETECTION (UPDATED JAVASCRIPT FOR DETAILED OUTPUT) ---
async function analyzeLeaf(){
  const btnId = 'leafBtn';
  const spinnerId = 'leafSpinner';
  const resultDiv = document.getElementById("leafResult");
  resultDiv.style.display = 'none';
  resultDiv.innerHTML = '';

  let file = document.getElementById("leafImage").files[0];
  if (!file) {
    alert("Please select a leaf/plant image first.");
    return;
  }
  
  try {
    toggleLoading(btnId, spinnerId, true);
    let base64 = await toBase64(file);

    const res = await fetch("/analyze_disease", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body: JSON.stringify({image:base64})
    });

    const data = await res.json();
    resultDiv.style.display = 'block';

    if(data.disease && data.implementation && data.schedule) {
        resultDiv.innerHTML =
        `<h3><i class="fas fa-bug"></i> Analysis Result</h3>
         <p><strong>Disease Detected:</strong> <span style="color:var(--color-primary);">${data.disease}</span></p>
         
         <div class="solution-detail">
              <h4><i class="fas fa-vial"></i> Substance:</h4>
              <p>${data.substance}</p>
              
              <h4><i class="fas fa-tools"></i> Implementation / Dosage:</h4>
              <p>${data.implementation}</p>
              
              <h4><i class="fas fa-calendar-alt"></i> Application Schedule:</h4>
              <p>${data.schedule}</p>
              
              <h4><i class="fas fa-sun"></i> Cultural Control:</h4>
              <p>${data.cultural_control}</p>
         </div>`;
    } else {
        // Handle error output from Python route
        resultDiv.innerHTML = `<p style="color:red;">Error: Could not analyze image. ${data.implementation || JSON.stringify(data)}</p>`;
    }

  } catch (error) {
    console.error("Leaf analysis failed:", error);
    resultDiv.style.display = 'block';
    resultDiv.innerHTML = `<p style="color:red;">A network error occurred: ${error.message}. Please check console for details.</p>`;
  } finally {
    toggleLoading(btnId, spinnerId, false);
  }
}

// --- CHATBOT ---
async function sendChat(){
  const btnId = 'chatBtn';
  const spinnerId = 'chatSpinner';
  const resultDiv = document.getElementById("chatResult");
  const replyTextElement = document.getElementById("chatReplyText");
  resultDiv.style.display = 'none';
  stopSpeech(); // Stop any previous speech

  let msg = document.getElementById("chatInput").value.trim();
  let lang = document.getElementById("language").value;

  if (!msg) return;

  try {
    toggleLoading(btnId, spinnerId, true);
    
    const res = await fetch("/chat", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body: JSON.stringify({message:msg, language:lang})
    });

    const data = await res.json();
    document.getElementById("chatInput").value = ''; // Clear input
    resultDiv.style.display = 'block';
    replyTextElement.innerHTML = data.reply; // Display reply
    
    // Show the "Speak" button now that there's content
    updateTTSControls(true);

  } catch (error) {
    console.error("Chat failed:", error);
    resultDiv.style.display = 'block';
    replyTextElement.innerHTML = `<p style="color:red;">An error occurred during chat: ${error.message}</p>`;
    updateTTSControls(false); // Hide TTS controls on error
  } finally {
    toggleLoading(btnId, spinnerId, false);
  }
}

// --- MICROPHONE INPUT ---
function startMic(){
  let recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
  recognition.lang = document.getElementById("language").value;
  recognition.onstart = () => {
      document.getElementById("chatInput").placeholder = "Listening... speak now.";
  };
  recognition.onresult = e =>{
    const transcript = e.results[0][0].transcript;
    document.getElementById("chatInput").value = transcript;
    sendChat();
  }
  recognition.onend = () => {
      document.getElementById("chatInput").placeholder = "Ask your farming question...";
  };
  recognition.onerror = e => {
    console.error('Speech recognition error:', e.error);
    alert('Speech recognition failed. Please ensure your microphone is enabled.');
  };
  recognition.start();
}

</script>

</body>
</html>
"""

# ---------------- FLASK ROUTES ----------------

@app.route("/")
def home():
    """Renders the single-page HTML application."""
    return render_template_string(HTML_PAGE)


@app.route("/analyze_soil", methods=["POST"])
def analyze_soil():
    """Analyzes a soil image using Gemini and returns structured crop recommendations."""
    try:
        data = request.json['image']
        img = base64_to_image(data)

        # Prompting the model for structured JSON output
        prompt = (
            "Analyze this image of soil. Identify the **Soil Type**. "
            "Then, suggest exactly 5 optimal crops for this soil type. "
            "For each crop, list the required climate, the best fertilizer, "
            "a suitable pesticide, and an expected yield (e.g., '5 t/ha'). "
            "Return the response as a single, valid JSON object with two top-level keys: "
            "**'soil'** (string, e.g., 'Loamy Soil') and **'table'** (an array of 5 objects, each with keys: 'crop', 'climate', 'fertilizer', 'pesticide', 'yield'). "
            "Do not include any other text, explanation, or markdown formatting (like ```json...```)."
        )
        
        response = model.generate_content(
            [prompt, img]
        )

        json_data = response.text.strip()
        result = json.loads(json_data)
        
        return jsonify(result)

    except Exception as e:
        print(f"Error in analyze_soil: {e}")
        return jsonify({"soil": "Error", "table": [], "result": f"An error occurred: {e}"}), 500


@app.route("/analyze_disease", methods=["POST"])
def analyze_disease():
    """Analyzes a plant/leaf image for diseases using Gemini, returning a detailed plan."""
    try:
        data = request.json['image']
        img = base64_to_image(data)

        # 🎯 UPDATED PROMPT: Requesting a detailed, structured action plan
        prompt = (
            "Analyze the plant/leaf image to identify the Disease. "
            "Then, provide a complete and detailed Action Plan for treatment. "
            "The plan must be structured into the following sections: "
            "1. Substance: Name the primary chemical or organic substance needed. "
            "2. Implementation: Describe exactly how to mix and apply the substance. "
            "3. Schedule: Provide the exact days/time to apply. "
            "4. Cultural Control: List any necessary non-chemical steps. "
            
            "If no disease is found, use 'Healthy Plant' for the disease and fill the other keys with 'N/A'. "
            "Return the response as a single, valid JSON object with the following top-level keys: "
            "**'disease'** (string), **'substance'** (string), **'implementation'** (string), **'schedule'** (string), and **'cultural_control'** (string). "
            "Do not include any other text, explanation, or markdown formatting.(dont add ** or -- in output result)"
        )

        response = model.generate_content(
            [prompt, img]
        )

        json_data = response.text.strip()
        result = json.loads(json_data)
        
        return jsonify(result)

    except Exception as e:
        print(f"Error in analyze_disease: {e}")
        # Return a consistent error structure for the frontend
        return jsonify({
            "disease": "Error", 
            "substance": "N/A",
            "implementation": f"Could not analyze image. Error: {e}",
            "schedule": "N/A",
            "cultural_control": "N/A"
        }), 500


@app.route("/chat", methods=["POST"])
def chat():
    """Handles general agricultural queries using Gemini, responding in the selected language."""
    try:
        msg = request.json['message']
        lang = request.json['language']

        prompt = f"You are an expert agricultural assistant. Answer the following question concisely and professionally in the requested language. Language: {lang}. Question: {msg}"
        response = model.generate_content(prompt)

        return jsonify({"reply": response.text})
    
    except Exception as e:
        print(f"Error in chat: {e}")
        return jsonify({"reply": f"Sorry, an error occurred while processing your request: {e}"}), 500


if __name__ == "__main__":
    app.run(debug=True)
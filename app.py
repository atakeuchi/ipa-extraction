from flask import Flask, request, render_template_string, jsonify
import pandas as pd
from function import text_to_ipa

app = Flask(__name__)

TEMPLATE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>IPA extractor</title>
  <style>
    #overlay {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(255,255,255,0.8);
      z-index: 9999;
      align-items: center;
      justify-content: center;
      font-family: sans-serif;
      color: #333;
    }
    .spinner {
      width: 36px;
      height: 36px;
      border: 4px solid #ccc;
      border-top-color: #333;
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
      margin-right: 12px;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    table { border-collapse: collapse; margin-top: 12px; }
    td, th { border: 1px solid #999; padding: 6px 10px; }
  </style>
</head>
<body>
  <h2>Paste text to extract words + IPA</h2>
  <form id="extract-form">
    <textarea id="text" name="text" rows="8" cols="60" placeholder="Paste text here...">{{ text }}</textarea><br>
    Language:
    <select id="language" name="language">
      <option value="fr" {% if language=='fr' %}selected{% endif %}>French</option>
      <option value="de" {% if language=='de' %}selected{% endif %}>German</option>
      <option value="it" {% if language=='it' %}selected{% endif %}>Italian</option>
    </select>
    Ignore:
    <select id="ignore" name="ignore">
      <option value="" {% if not ignore %}selected{% endif %}>none</option>
      <option value="stop" {% if ignore=='stop' %}selected{% endif %}>stop</option>
      <option value="functional" {% if ignore=='functional' %}selected{% endif %}>functional</option>
      <option value="small_words" {% if ignore=='small_words' %}selected{% endif %}>small_words</option>
    </select>
    <button type="submit" id="submit-btn">Extract</button>
  </form>

  <div id="overlay">
    <div style="display:flex; align-items:center;">
      <div class="spinner" aria-hidden="true"></div>
      <div><strong>Processing…</strong><div id="overlay-msg" style="font-size:0.9em;color:#666">This can take a few seconds.</div></div>
    </div>
  </div>

  <div id="results-container"></div>

  <script>
    const form = document.getElementById('extract-form');
    const overlay = document.getElementById('overlay');
    const submitBtn = document.getElementById('submit-btn');
    const resultsContainer = document.getElementById('results-container');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const text = document.getElementById('text').value.trim();
      const language = document.getElementById('language').value;
      const ignore = document.getElementById('ignore').value || null;

      resultsContainer.innerHTML = '';
      if (!text) {
        resultsContainer.innerHTML = '<p><em>No text provided.</em></p>';
        return;
      }

      // show overlay / spinner
      overlay.style.display = 'flex';
      submitBtn.disabled = true;

      try {
        const resp = await fetch('/extract', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text, language, ignore })
        });

        if (!resp.ok) {
          const txt = await resp.text();
          resultsContainer.innerHTML = `<p style="color:red">Error: ${resp.status} ${resp.statusText}<br><pre>${txt}</pre></p>`;
        } else {
          const data = await resp.json();
          if (!data || data.length === 0) {
            resultsContainer.innerHTML = '<p><em>No results found.</em></p>';
          } else {
            // build HTML table
            let html = '<h3>Results (word → IPA)</h3>';
            html += '<table><tr><th>Word</th><th>IPA / Status</th></tr>';
            for (const [w, ipa] of data) {
              html += `<tr><td>${escapeHtml(w)}</td><td>${escapeHtml(String(ipa))}</td></tr>`;
            }
            html += '</table>';
            resultsContainer.innerHTML = html;
          }
        }
      } catch (err) {
        resultsContainer.innerHTML = `<p style="color:red">Request failed: ${escapeHtml(err.message || String(err))}</p>`;
      } finally {
        overlay.style.display = 'none';
        submitBtn.disabled = false;
      }
    });

    function escapeHtml(s) {
      return s.replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }
  </script>
</body>
</html>
"""

@app.route('/', methods=['GET'])
def index():
    return render_template_string(TEMPLATE, text='', language='fr', ignore=None)

@app.route('/extract', methods=['POST'])
def extract():
    try:
        payload = request.get_json(force=True)
        text = payload.get('text', '')
        language = payload.get('language', 'fr')
        ignore = payload.get('ignore') or None

        # run the extraction (may take time)
        results = text_to_ipa(text, language=language, ignore=ignore)
        
        # Handle None or empty results
        if results is None:
            results = []
        
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)

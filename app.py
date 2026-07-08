from flask import Flask, render_template, request, jsonify
from googletrans import Translator, LANGUAGES
from gtts import gTTS
import os
import openai
import threading
import time
import webbrowser
import speech_recognition as sr
from database import TranslationHistory, session

app = Flask(__name__)

translator = Translator()


def apply_style_to_text(text, style, custom_style=None):
    """Apply a simple, heuristic style transformation to the source text.
    This is a lightweight approach (no external LLM). It makes small changes
    for common styles such as polite, professional, casual, or addressing an older person.
    """
    if not style or style == 'none':
        return text

    s = text or ''
    lower = s.lower()

    if style == 'polite':
        if 'please' not in lower:
            # Prepend a polite request marker when appropriate
            s = 'Please ' + s[0].lower() + s[1:] if s and s[0].isupper() else 'Please ' + s
        return s

    if style == 'professional':
        # Expand a few common contractions to sound more formal
        reps = {
            "I'm": 'I am', "I'm ": 'I am ', "can't": 'cannot', "don't": 'do not', "doesn't": 'does not',
            "it's": 'it is', "I'll": 'I will', "we're": 'we are', "you're": 'you are'
        }
        for k, v in reps.items():
            s = s.replace(k, v)
            s = s.replace(k.lower(), v)
        return s

    if style == 'casual':
        reps = {"cannot": "can't", 'do not': "don't", 'I am': "I'm", 'you are': "you're", 'we are': "we're"}
        for k, v in reps.items():
            s = s.replace(k, v)
            s = s.replace(k.capitalize(), v.capitalize() if v[0].isupper() else v)
        return s

    if style == 'older':
        # Add an opening salutation and polite phrasing
        if not s.strip().startswith(('Dear', 'Sir', 'Madam')):
            s = 'Dear Sir/Madam, ' + s
        if 'please' not in lower:
            s = 'Could you please ' + s[0].lower() + s[1:] if s and s[0].isupper() else 'Could you please ' + s
        return s

    if style == 'custom' and custom_style:
        # Naive: prefix an instruction describing the desired tone.
        return f'In a {custom_style} tone: {s}'

    return s


def rephrase_with_openai(text, style, custom_style=None):
    """Call OpenAI to rephrase text according to style. Returns rephrased text or None on failure."""
    try:
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            return None
        openai.api_key = api_key

        if style == 'custom' and custom_style:
            style_desc = custom_style
        elif style and style != 'none':
            style_desc = style
        else:
            style_desc = 'neutral'

        prompt = (
            f"Rewrite the following text to match the requested tone while preserving meaning and length when possible."
            f" Use concise, natural language. Tone: {style_desc}.\n\nText: {text}"
        )

        response = openai.ChatCompletion.create(
            model='gpt-3.5-turbo',
            messages=[
                {"role": "system", "content": "You are a helpful assistant that rewrites text to a requested tone without changing its meaning."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=512,
            temperature=0.6,
        )

        reply = response['choices'][0]['message']['content'].strip()
        return reply
    except Exception:
        return None

@app.route('/')
def home():
    return render_template('index.html', languages=LANGUAGES)

@app.route('/translate', methods=['POST'])
def translate_text():
    text = request.form['text']
    src = request.form['src']
    dest = request.form['dest']
    style = request.form.get('style', 'none')
    custom_style = request.form.get('custom_style', '').strip()
    use_llm = request.form.get('use_llm', 'false') == 'true'

    # Apply simple style transformations to the source text before translation
    processed_text = text
    if use_llm:
        rephrased = rephrase_with_openai(text, style, custom_style)
        if rephrased:
            processed_text = rephrased
        else:
            # fallback to heuristics when OpenAI is unavailable or fails
            processed_text = apply_style_to_text(text, style, custom_style)
    else:
        processed_text = apply_style_to_text(text, style, custom_style)

    translated = translator.translate(processed_text, src=src, dest=dest)

    history = TranslationHistory(
        source_text=text,
        translated_text=translated.text,
        source_lang=src,
        target_lang=dest
    )

    session.add(history)
    session.commit()

    return jsonify({
        'translated': translated.text
    })

@app.route('/speak', methods=['POST'])
def speak():
    text = request.form['text']
    lang = request.form.get('lang', 'auto') or 'auto'

    output_file = 'static/output.mp3'
    try:
        tts = gTTS(text=text, lang=lang)
        tts.save(output_file)
    except ValueError:
        tts = gTTS(text=text)
        tts.save(output_file)

    cache_bust = int(time.time() * 1000)
    return jsonify({
        'audio': f'{output_file}?v={cache_bust}'
    })

@app.route('/voice')
def voice_input():
    recognizer = sr.Recognizer()

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)

    try:
        text = recognizer.recognize_google(audio)
        return jsonify({'text': text})

    except:
        return jsonify({'text': 'Could not recognize voice'})

@app.route('/history')
def history():
    data = session.query(TranslationHistory).all()

    records = []

    for item in data:
        records.append({
            'source': item.source_text,
            'translated': item.translated_text,
            'src_lang': item.source_lang,
            'dest_lang': item.target_lang
        })

    return jsonify(records)

def open_browser():
    webbrowser.open_new_tab('http://127.0.0.1:5000')

if __name__ == '__main__':
    threading.Timer(1.5, open_browser).start()
    app.run(debug=True, host='127.0.0.1', port=5000)
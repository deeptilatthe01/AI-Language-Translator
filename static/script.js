document.addEventListener('DOMContentLoaded', () => {
    const inputText = document.getElementById('inputText');
    const detectLang = document.getElementById('detectLang');
    const srcLang = document.getElementById('srcLang');
    const styleSelect = document.getElementById('styleSelect');
    const customStyleGroup = document.getElementById('customStyleGroup');
    const useLLM = document.getElementById('useLLM');

    inputText.addEventListener('input', () => setStatus('Ready to translate.', 'neutral'));
    detectLang.addEventListener('change', () => {
        srcLang.disabled = detectLang.checked;
        setStatus(detectLang.checked ? 'Source language detection enabled.' : 'Source language detection disabled.', 'neutral');
    });

    if (styleSelect) {
        styleSelect.addEventListener('change', () => {
            if (styleSelect.value === 'custom') {
                customStyleGroup.style.display = 'flex';
            } else {
                customStyleGroup.style.display = 'none';
            }
        });
    }

    if (useLLM) {
        useLLM.addEventListener('change', () => {
            setStatus(useLLM.checked ? 'LLM rewriter enabled.' : 'LLM rewriter disabled.', 'neutral');
        });
    }
});

function setStatus(message, variant = 'neutral') {
    const statusBar = document.getElementById('statusBar');
    statusBar.textContent = message;
    statusBar.className = `status-bar ${variant}`;
}

function translateText() {
    const inputText = document.getElementById('inputText');
    const outputText = document.getElementById('outputText');
    const detect = document.getElementById('detectLang').checked;
    const src = detect ? 'auto' : document.getElementById('srcLang').value;
    const dest = document.getElementById('destLang').value;
    const translateButton = document.querySelector('button.primary');

    if (!inputText.value.trim()) {
        setStatus('Please enter text to translate.', 'error');
        return;
    }

    setStatus('Translating...', 'neutral');
    translateButton.disabled = true;
    translateButton.textContent = 'Translating...';

    const formData = new FormData();
    formData.append('text', inputText.value);
    formData.append('src', src);
    formData.append('dest', dest);
    const style = document.getElementById('styleSelect') ? document.getElementById('styleSelect').value : 'none';
    const customStyle = document.getElementById('customStyle') ? document.getElementById('customStyle').value : '';
    formData.append('style', style);
    formData.append('custom_style', customStyle);
    const use_llm = document.getElementById('useLLM') ? (document.getElementById('useLLM').checked ? 'true' : 'false') : 'false';
    formData.append('use_llm', use_llm);

    fetch('/translate', {
        method: 'POST',
        body: formData
    })
        .then(response => response.json())
        .then(data => {
            outputText.value = data.translated;
            setStatus('Translation complete.', 'success');
        })
        .catch(() => {
            setStatus('Unable to translate right now. Please try again.', 'error');
        })
        .finally(() => {
            translateButton.disabled = false;
            translateButton.textContent = 'Translate';
        });
}

function speakText() {
    const outputText = document.getElementById('outputText');
    const dest = document.getElementById('destLang').value;

    if (!outputText.value.trim()) {
        setStatus('Translate some text first before playing audio.', 'error');
        return;
    }

    setStatus('Preparing speech...', 'neutral');

    const formData = new FormData();
    formData.append('text', outputText.value);
    formData.append('lang', dest);

    fetch('/speak', {
        method: 'POST',
        body: formData
    })
        .then(response => response.json())
        .then(data => {
            const audio = new Audio(data.audio);
            audio.play();
            setStatus('Playing translation audio.', 'success');
        })
        .catch(() => {
            setStatus('Unable to play speech right now.', 'error');
        });
}

function swapLanguages() {
    const src = document.getElementById('srcLang');
    const dest = document.getElementById('destLang');
    const currentSrc = src.value;
    src.value = dest.value;
    dest.value = currentSrc;
    setStatus('Source and target languages swapped.', 'success');
}

function speakInput() {
    const detectLang = document.getElementById('detectLang');
    const srcLang = document.getElementById('srcLang').value;
    const dictateButton = document.querySelector('button:nth-of-type(2)');

    setStatus('Listening for speech...', 'neutral');
    dictateButton.disabled = true;
    dictateButton.textContent = '🎤 Listening...';

    fetch('/voice', {
        method: 'GET'
    })
        .then(response => response.json())
        .then(data => {
            const inputText = document.getElementById('inputText');
            if (data.text && data.text !== 'Could not recognize voice') {
                inputText.value = data.text;
                setStatus('Voice captured: ' + data.text, 'success');
                setTimeout(() => {
                    translateText();
                }, 500);
            } else {
                setStatus('Could not recognize speech. Please try again.', 'error');
            }
        })
        .catch(() => {
            setStatus('Unable to capture speech. Please try again.', 'error');
        })
        .finally(() => {
            dictateButton.disabled = false;
            dictateButton.textContent = '🎤 Dictate';
        });
}

function clearText() {
    document.getElementById('inputText').value = '';
    document.getElementById('outputText').value = '';
    setStatus('Text cleared.', 'neutral');
}

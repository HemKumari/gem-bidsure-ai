"""Client for the backend's OpenAI-compatible chat endpoint."""
import json
import os
import urllib.request


def chat_message(api_key, payload, *, timeout):
    base_url = os.getenv('LLM_BASE_URL', 'https://api.openai.com/v1').rstrip('/')
    request = urllib.request.Request(
        base_url + '/chat/completions',
        data=json.dumps(payload).encode(),
        headers={'Authorization': 'Bearer ' + api_key, 'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)['choices'][0]['message']

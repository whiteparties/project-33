OpenAI Python SDK Current Guide (v1 - v3+)
==========================================

OpenAI client and Responses API
-------------------------------

``openai.ChatCompletion.create()`` was removed in v1.0 (raises ``APIRemovedInV1``), and the Assistants API was sunset on August 26, 2026. Instantiate ``client = OpenAI()`` and use the Responses API ``response = client.responses.create(model=..., input=...)`` (reading ``response.output_text``), or ``client.chat.completions.create(...)`` for Chat Completions.

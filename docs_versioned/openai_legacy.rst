OpenAI Python SDK v0.28 and Deprecated Assistants
=================================================

Legacy ChatCompletion.create
----------------------------

Call the module-level function ``openai.ChatCompletion.create(model="gpt-3.5-turbo", messages=[...])`` with ``openai.api_key`` set globally.

Assistants API (v1 beta)
------------------------

Use ``client.beta.assistants.create(...)`` and threads/runs for stateful assistant workflows.

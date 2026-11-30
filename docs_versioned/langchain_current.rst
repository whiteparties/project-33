LangChain Current Guide (LCEL, v0.3 - 1.x)
==========================================

Composing runnables with LCEL and invoke
----------------------------------------

``LLMChain`` and ``__call__`` are deprecated. Compose components with the pipe operator ``chain = prompt | model`` and execute them with ``chain.invoke(...)``.

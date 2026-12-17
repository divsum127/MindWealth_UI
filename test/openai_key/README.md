# OpenAI API key check

1. Open `.env` in this directory.
2. Paste the key after `OPENAI_API_KEY=` and save the file.
3. From the repository root, run:

   ```bash
   .venv/bin/python test/openai_key/check_key.py
   ```

If the project virtual environment is unavailable, install the two small
dependencies first:

```bash
python3 -m pip install openai==2.3.0 python-dotenv==1.0.0
python3 test/openai_key/check_key.py
```

The check calls the OpenAI model-list endpoint. It validates authentication
without generating text, and it never prints the key. The local `.env` file is
ignored by Git; `.env.example` is the safe template.

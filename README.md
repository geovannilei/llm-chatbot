# LLM Chatbot

A small web chatbot that runs a Hugging Face language model locally on your CPU. No API keys and no GPU needed.

It uses [SmolLM2-360M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct), served by a Flask app with a simple chat page.

![Screenshot of the chat page](docs/screenshot.png)

## Features

- Runs entirely on your machine; once the model is downloaded, no internet is needed
- Remembers the last 10 messages of each conversation
- Separate conversations for each browser; reloading the page starts a new one
- Docker image with the model built in, so it starts without downloading anything

## Run with Docker

```bash
docker build -t llm-chatbot .
docker run -d --name llm-chatbot -p 8000:8000 llm-chatbot
```

Open <http://localhost:8000>. The first build downloads the model and dependencies (about 1 GB), which takes a few minutes.

Stop it with:

```bash
docker rm -f llm-chatbot
```

## Run without Docker

Requires Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open <http://localhost:8000>. On the first run the model (about 700 MB) is downloaded to your Hugging Face cache.

## API

The chat page talks to one endpoint, which you can also call directly:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the capital of France?"}'
```

```json
{"response": "The capital city of France is Paris."}
```

Messages must be non-empty and at most 2,000 characters.

## Configuration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `PORT` | `8000` | Port for `python app.py` (the Docker image always uses 8000) |
| `SECRET_KEY` | random at each start | Signs the session cookie that identifies each conversation. Set a fixed value if you deploy the app |

Model and generation settings are constants at the top of [`app.py`](app.py).

## Project structure

```
app.py               Flask app: loads the model, serves the page and /chat
templates/index.html Chat page
Dockerfile           CPU-only image with the model built in
requirements.txt     Python dependencies
```

## Limitations

- The model is small (360M parameters), so answers are short and sometimes wrong.
- Conversation history is kept in memory and is lost when the app restarts.
- Messages are answered one at a time, so replies slow down with many users at once.

## License

[MIT](LICENSE). The SmolLM2 model is licensed separately under Apache 2.0.

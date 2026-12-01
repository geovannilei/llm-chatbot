import os
import secrets
import threading
import warnings
from collections import OrderedDict

import torch
from flask import Flask, jsonify, render_template, request, session
from transformers import AutoModelForCausalLM, AutoTokenizer

warnings.filterwarnings("ignore")

MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"
SYSTEM_PROMPT = "You are a helpful AI assistant. Give short and concise answers in 2-3 lines."
MAX_HISTORY = 10  # recent user/assistant messages sent to the model
MAX_CONVERSATIONS = 1000  # oldest conversations are dropped beyond this
MAX_MESSAGE_LENGTH = 2000

# Downloaded on first run, loaded from the local cache afterwards.
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
tokenizer.pad_token = tokenizer.unk_token
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=torch.float32)  # loads on CPU
model_lock = threading.Lock()  # one generation at a time

conversations: OrderedDict[str, list[dict[str, str]]] = OrderedDict()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)


def generate_response(history: list[dict[str, str]], user_input: str) -> str:
    history.append({"role": "user", "content": user_input})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history[-MAX_HISTORY:]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,
    )

    with model_lock, torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=60,
            do_sample=True,
            temperature=0.5,
            top_p=0.8,
            repetition_penalty=1.3,
            no_repeat_ngram_size=3,
            pad_token_id=tokenizer.pad_token_id,
        )

    prompt_length = inputs["input_ids"].shape[-1]
    response = tokenizer.decode(outputs[0][prompt_length:], skip_special_tokens=True).strip()
    history.append({"role": "assistant", "content": response})
    return response


def get_history() -> list[dict[str, str]]:
    conversation_id = session.setdefault("conversation_id", secrets.token_hex(16))
    history = conversations.setdefault(conversation_id, [])
    conversations.move_to_end(conversation_id)
    while len(conversations) > MAX_CONVERSATIONS:
        conversations.popitem(last=False)
    return history


@app.get("/")
def index():
    session["conversation_id"] = secrets.token_hex(16)  # each page load starts a new chat
    return render_template("index.html")


@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify(error="Message is empty."), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify(error=f"Message is longer than {MAX_MESSAGE_LENGTH} characters."), 400

    return jsonify(response=generate_response(get_history(), message))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))

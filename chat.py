"""Test the conversation in the terminal.
Type a message, or: /voice path/to/file.ogg"""
import json

from conversation import handle_message, new_state

state = new_state()
reply, state = handle_message(state, "hi")
print("Bot:", reply)

while not state["done"]:
    text = input("You: ").strip()
    if not text:
        continue
    if text.startswith("/voice "):
        try:
            with open(text[7:].strip().strip('"'), "rb") as f:
                reply, state = handle_message(state, audio=f.read())
        except OSError as error:
            print(error)
            continue
    else:
        reply, state = handle_message(state, text)
    print("Bot:", reply)

print(json.dumps(state["need"], indent=2, ensure_ascii=False))

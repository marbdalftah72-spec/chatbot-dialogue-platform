"""Add custom intents with slot filling at runtime."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from chatbot_platform import ChatbotAPI

def main():
    api = ChatbotAPI()
    api.add_intent({
        "name": "book_room",
        "examples": ["book a room", "reserve a room", "i need a room"],
        "keywords": ["book a room", "reserve a room"],
        "responses": ["Room booked for {date}. See you then!"],
        "required_slots": [{"name": "date", "type": "date",
                            "prompt": "Which date? (YYYY-MM-DD)"}],
        "description": "Book a room for a date",
    })
    sid = api.create_session()["session_id"]
    for message in ["book a room", "not a date", "2026-12-25", "thank you"]:
        print(f"You: {message}\nBot: {api.chat(message, sid)['text']}")
    print(api.dataset_report()["valid"], api.health())

if __name__ == "__main__":
    main()

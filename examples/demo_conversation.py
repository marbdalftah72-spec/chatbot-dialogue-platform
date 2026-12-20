"""Run a scripted conversation and print a report. Usage: python3 examples/demo_conversation.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from chatbot_platform import ChatbotAPI

def main():
    api = ChatbotAPI()
    sid = api.create_session(user_id="ada")["session_id"]
    for message in ["hello", "my name is Ada Lovelace", "what is my name",
                    "calculate 12 * 8", "tell me a joke", "remind me",
                    "water the plants", "thank you", "bye"]:
        r = api.chat(message, sid)
        print(f"You: {message}\nBot [{r['intent']} {r['confidence']:.2f}]: {r['text']}")
    print("\n" + api.report("markdown"))

if __name__ == "__main__":
    main()

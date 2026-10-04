from __future__ import annotations

import argparse
import json

from .chatbot_service import ChatbotService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ELCA AI chatbot CLI")
    subparsers = parser.add_subparsers(dest="command")

    chat = subparsers.add_parser("chat", help="Ask the ELCA AI chatbot")
    chat.add_argument("message", nargs="*", help="Question for the chatbot")
    chat.add_argument("--user-id", default="")
    chat.add_argument("--patient-id", default="")
    chat.add_argument("--session-id", default="")
    chat.add_argument("--hours", type=int, default=24)
    chat.add_argument("--json", action="store_true", help="Print full response metadata as JSON")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    service = ChatbotService()

    if args.command == "chat":
        message = " ".join(args.message).strip()
        response = service.chat(
            message,
            patient_id=args.patient_id,
            hours=args.hours,
            user_id=args.user_id or None,
            session_id=args.session_id or None,
        )
        if args.json:
            print(json.dumps(response.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(response.answer)
        return

    parser.print_help()


if __name__ == "__main__":
    main()

import argparse
from polymath.db import initialize
from polymath.collector import collect
from polymath.llm import check_ollama
from polymath.briefing import generate


def main():
    parser = argparse.ArgumentParser(description="Jarvis local personal learning assistant")
    parser.add_argument("command", choices=["check", "collect", "brief", "run"], help="Action to execute")
    args = parser.parse_args()
    initialize()

    if args.command == "check":
        print("Checking local Ollama service and configured model...")
        print("Available models:", check_ollama())
        print("Jarvis is connected to Ollama.")
    elif args.command == "collect":
        count = collect()
        print(f"New articles stored: {count}")
    elif args.command == "brief":
        check_ollama()
        generate()
    elif args.command == "run":
        print("Checking Ollama...")
        check_ollama()
        print("Collecting RSS articles...")
        count = collect()
        print(f"New articles stored: {count}")
        print("Generating briefing...")
        generate()


if __name__ == "__main__":
    main()

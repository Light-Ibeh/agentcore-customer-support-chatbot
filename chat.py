import json
import uuid
import boto3

REGION = "us-east-1"
client = boto3.client("bedrock-agentcore", region_name=REGION)

def main():
    with open("agentcore_config.json", encoding="utf-8") as f:
        config = json.load(f)
    arn = config.get("harnessArn")
    if not arn:
        raise RuntimeError("No harnessArn. Run create_harness.py first.")

    session_id = str(uuid.uuid4())
    print("Customer Support Chatbot")
    print("Session:", session_id)
    print("Type 'exit' to end.\n")

    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not message:
            continue
        if message.lower() in {"exit", "quit"}:
            break

        response = client.invoke_harness(
            harnessArn=arn,
            runtimeSessionId=session_id,
            messages=[{"role": "user", "content": [{"text": message}]}]
        )
        print("Assistant: ", end="", flush=True)
        for event in response.get("stream", []):
            if "contentBlockStart" in event:
                start = event["contentBlockStart"].get("start", {})
                if "toolUse" in start:
                    print(f"\n[tool call] {start['toolUse'].get('name', 'unknown')}")
            if "contentBlockDelta" in event:
                delta = event["contentBlockDelta"].get("delta", {})
                if "text" in delta:
                    print(delta["text"], end="", flush=True)
            if "runtimeClientError" in event:
                print(f"\n[RUNTIME_ERROR] {event['runtimeClientError'].get('message', 'runtime error')}")
        print()

if __name__ == "__main__":
    main()

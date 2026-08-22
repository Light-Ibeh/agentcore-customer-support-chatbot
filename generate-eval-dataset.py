import argparse
import json
import uuid
import boto3

REGION = "us-east-1"
MODEL_IDENTIFIER = "my-support-chatbot"
client = boto3.client("bedrock-agentcore", region_name=REGION)

def invoke(harness_arn, prompt):
    response = client.invoke_harness(
        harnessArn=harness_arn,
        runtimeSessionId=str(uuid.uuid4()),
        messages=[{"role":"user","content":[{"text":prompt}]}]
    )
    parts, errors = [], []
    for event in response.get("stream", []):
        if "contentBlockDelta" in event:
            delta = event["contentBlockDelta"].get("delta", {})
            if "text" in delta:
                parts.append(delta["text"])
        if "runtimeClientError" in event:
            errors.append(event["runtimeClientError"].get("message", "runtime error"))
    return "[HARNESS_ERROR] " + "; ".join(errors) if errors else "".join(parts).strip()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tests-json", required=True)
    p.add_argument("--output", default="output_eval_dataset.jsonl")
    a = p.parse_args()

    with open("agentcore_config.json", encoding="utf-8") as f:
        config = json.load(f)
    if not config.get("harnessArn"):
        raise RuntimeError("Missing harnessArn. Run create_harness.py first.")

    with open(a.tests_json, encoding="utf-8") as f:
        suite = json.load(f)

    with open(a.output, "w", encoding="utf-8") as out:
        for test in suite["tests"]:
            actual = invoke(config["harnessArn"], test["prompt"])
            out.write(json.dumps({
                "prompt": test["prompt"],
                "referenceResponse": test["expected"],
                "modelResponses": [{
                    "response": actual,
                    "modelIdentifier": MODEL_IDENTIFIER
                }]
            }) + "\n")
            print(f"wrote eval line: {test['id']}")
    print(f"Dataset written to {a.output}")

if __name__ == "__main__":
    main()

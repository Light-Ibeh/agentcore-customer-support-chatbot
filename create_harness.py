import json
import time
import uuid
import boto3

REGION = "us-east-1"
HARNESS_NAME = "support_chatbot"
CONFIG_FILE = "agentcore_config.json"

control = boto3.client("bedrock-agentcore-control", region_name=REGION)

def build_prompt():
    with open("system_prompt.txt", encoding="utf-8") as f:
        prompt = f.read()
    with open("online_shop_faq.md", encoding="utf-8") as f:
        faq = f.read()
    if "{{FAQ}}" not in prompt:
        raise RuntimeError("{{FAQ}} placeholder is missing from system_prompt.txt")
    return prompt.replace("{{FAQ}}", faq)

def wait_ready(harness_id):
    for _ in range(90):
        h = control.get_harness(harnessId=harness_id)["harness"]
        if h["status"] == "READY":
            return h
        if h["status"] in {"CREATE_FAILED", "UPDATE_FAILED"}:
            raise RuntimeError(f"Harness failed: {h}")
        time.sleep(5)
    raise TimeoutError("Harness did not become READY.")

def find_existing():
    for page in control.get_paginator("list_harnesses").paginate():
        for h in page.get("harnesses", page.get("items", [])):
            if h.get("harnessName") == HARNESS_NAME or h.get("name") == HARNESS_NAME:
                return h
    return None

def main():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        config = json.load(f)

    model = {"bedrockModelConfig": {
        "modelId": "us.amazon.nova-pro-v1:0",
        "apiFormat": "converse_stream",
        "maxTokens": 4096,
        "temperature": 0.1
    }}
    tools = [{
        "type": "agentcore_gateway",
        "name": "bugreports",
        "config": {
            "agentCoreGateway": {
                "gatewayArn": config["gatewayArn"],
                "outboundAuth": {"awsIam": {}}
            }
        }
    }]
    common = dict(
        executionRoleArn=config["harnessRoleArn"],
        model=model,
        systemPrompt=[{"text": build_prompt()}],
        tools=tools,
        maxIterations=10,
        maxTokens=4096,
        timeoutSeconds=600
    )

    existing = find_existing()
    if existing:
        harness_id = existing.get("harnessId") or existing.get("id")
        control.update_harness(
            harnessId=harness_id,
            clientToken=uuid.uuid4().hex + "a",
            **common
        )
    else:
        response = control.create_harness(
            harnessName=HARNESS_NAME,
            clientToken=uuid.uuid4().hex + "a",
            **common
        )
        harness_id = response["harness"]["harnessId"]

    h = wait_ready(harness_id)
    config["harnessId"] = h["harnessId"]
    config["harnessArn"] = h["arn"]
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print(f"Harness READY: {h['arn']}")
    print(f"Version: {h.get('harnessVersion')}")

if __name__ == "__main__":
    main()

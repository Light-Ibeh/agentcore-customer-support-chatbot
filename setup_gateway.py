import json
import time
import boto3

REGION = "us-east-1"
STACK_NAME = "bug-report-tool-stack"
GATEWAY_NAME = "bugreports-gateway"
TARGET_NAME = "bugreports"
CONFIG_FILE = "agentcore_config.json"

cf = boto3.client("cloudformation", region_name=REGION)
control = boto3.client("bedrock-agentcore-control", region_name=REGION)

def outputs():
    stack = cf.describe_stacks(StackName=STACK_NAME)["Stacks"][0]
    return {x["OutputKey"]: x["OutputValue"] for x in stack.get("Outputs", [])}

def wait_gateway(gateway_id):
    for _ in range(60):
        g = control.get_gateway(gatewayIdentifier=gateway_id)
        if g["status"] == "READY":
            return g
        if g["status"] == "FAILED":
            raise RuntimeError(g.get("statusReasons"))
        time.sleep(5)
    raise TimeoutError("Gateway did not become READY.")

def wait_target(gateway_id, target_id):
    for _ in range(60):
        t = control.get_gateway_target(gatewayIdentifier=gateway_id, targetId=target_id)
        if t["status"] == "READY":
            return t
        if t["status"] in {"FAILED", "SYNCHRONIZE_UNSUCCESSFUL", "UPDATE_UNSUCCESSFUL"}:
            raise RuntimeError(t.get("statusReasons"))
        time.sleep(5)
    raise TimeoutError("Gateway target did not become READY.")

def find_gateway():
    for page in control.get_paginator("list_gateways").paginate():
        for g in page.get("items", []):
            if g.get("name") == GATEWAY_NAME:
                return g
    return None

def find_target(gateway_id):
    for page in control.get_paginator("list_gateway_targets").paginate(gatewayIdentifier=gateway_id):
        for t in page.get("items", []):
            if t.get("name") == TARGET_NAME:
                return t
    return None

def main():
    o = outputs()
    gateway = find_gateway()

    if gateway:
        gateway_id = gateway["gatewayId"]
        gateway = wait_gateway(gateway_id)
    else:
        gateway = control.create_gateway(
            name=GATEWAY_NAME,
            description="Customer support bug-report tool gateway",
            roleArn=o["GatewayRoleArn"],
            protocolType="MCP",
            authorizerType="NONE",
            exceptionLevel="DEBUG",
        )
        gateway_id = gateway["gatewayId"]
        gateway = wait_gateway(gateway_id)

    tool_schema = {
        "inlinePayload": [{
            "name": "create_bug_report",
            "description": "Create an OPEN support ticket after the customer has provided the bug description, reproduction steps, and environment.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "description": {"type": "string", "description": "Customer's bug description."},
                    "stepsToReproduce": {"type": "string", "description": "Steps to reproduce the bug."},
                    "environment": {"type": "string", "description": "Browser, OS, device, or relevant application version."}
                },
                "required": ["description", "stepsToReproduce", "environment"]
            },
            "outputSchema": {
                "type": "object",
                "properties": {
                    "ticketId": {"type": "string"},
                    "status": {"type": "string"}
                },
                "required": ["ticketId", "status"]
            }
        }]
    }

    target = find_target(gateway_id)
    if not target:
        target = control.create_gateway_target(
            gatewayIdentifier=gateway_id,
            name=TARGET_NAME,
            description="Bug report Lambda tool target",
            targetConfiguration={"mcp": {"lambda": {
                "lambdaArn": o["LambdaFunctionArn"],
                "toolSchema": tool_schema
            }}},
            credentialProviderConfigurations=[
                {"credentialProviderType": "GATEWAY_IAM_ROLE"}
            ],
        )
        target = wait_target(gateway_id, target["targetId"])
    else:
        target = wait_target(gateway_id, target["targetId"])

    config = {
        "region": REGION,
        "gatewayId": gateway_id,
        "gatewayArn": gateway["gatewayArn"],
        "gatewayTargetId": target["targetId"],
        "gatewayTargetName": TARGET_NAME,
        "lambdaFunctionArn": o["LambdaFunctionArn"],
        "harnessRoleArn": o["HarnessRoleArn"],
        "harnessId": None,
        "harnessArn": None
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print(f"Gateway READY: {gateway['gatewayArn']}")
    print(f"Target READY: {TARGET_NAME}")
    print(f"Saved {CONFIG_FILE}")

if __name__ == "__main__":
    main()

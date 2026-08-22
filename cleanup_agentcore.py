import json
import time
import boto3
from botocore.exceptions import ClientError

REGION = "us-east-1"
control = boto3.client("bedrock-agentcore-control", region_name=REGION)

def main():
    try:
        with open("agentcore_config.json", encoding="utf-8") as f:
            c = json.load(f)
    except FileNotFoundError:
        c = {}

    if c.get("harnessId"):
        try:
            print("Deleting harness...")
            control.delete_harness(harnessId=c["harnessId"])
            time.sleep(10)
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceNotFoundException":
                raise

    if c.get("gatewayId") and c.get("gatewayTargetId"):
        try:
            print("Deleting gateway target...")
            control.delete_gateway_target(
                gatewayIdentifier=c["gatewayId"],
                targetId=c["gatewayTargetId"]
            )
            time.sleep(10)
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceNotFoundException":
                raise

    if c.get("gatewayId"):
        try:
            print("Deleting gateway...")
            control.delete_gateway(gatewayIdentifier=c["gatewayId"])
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceNotFoundException":
                raise

    print("AgentCore cleanup requests submitted.")

if __name__ == "__main__":
    main()

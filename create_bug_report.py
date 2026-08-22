import os
import uuid
from datetime import datetime, timezone
import boto3

TABLE_NAME = os.environ["TABLE_NAME"]
table = boto3.resource("dynamodb").Table(TABLE_NAME)

def lambda_handler(event, context):
    if not isinstance(event, dict):
        return {"error": "Invalid tool input."}

    required = ("description", "stepsToReproduce", "environment")
    missing = [key for key in required if not event.get(key)]
    if missing:
        return {"error": f"Missing required fields: {', '.join(missing)}"}

    ticket_id = str(uuid.uuid4())
    table.put_item(Item={
        "ticketId": ticket_id,
        "description": str(event["description"]),
        "stepsToReproduce": str(event["stepsToReproduce"]),
        "environment": str(event["environment"]),
        "status": "OPEN",
        "createdAt": datetime.now(timezone.utc).isoformat(),
    })
    return {"ticketId": ticket_id, "status": "OPEN"}

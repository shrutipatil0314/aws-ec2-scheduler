import boto3
from datetime import datetime
from zoneinfo import ZoneInfo

ec2 = boto3.client(
    'ec2',
    region_name='ap-south-1'
)

SCHEDULES = {
    "inst-1": [
        ("02:00", "23:00")
    ],

    "inst-2": [
        ("06:00", "09:00"),
        ("22:00", "02:00")
    ],

    "inst-3": [
        ("13:00", "17:00"),
        ("22:00", "01:00")
    ],

    "inst-4": [
        ("09:00", "17:00")
    ]
}

def is_scheduled(current_time, schedules):

    for start, stop in schedules:

        if start < stop:

            if start <= current_time < stop:
                return True

        else:

            if current_time >= start or current_time < stop:
                return True

    return False

def lambda_handler(event, context):

    now = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )

    current_time = now.strftime("%H:%M")
    day = now.weekday()

    print("Current Time:", current_time)
    print("Current Day:", now.strftime("%A"))

    response = ec2.describe_instances(
        Filters=[
            {
                "Name": "tag:Name",
                "Values": list(SCHEDULES.keys())
            },
            {
                "Name": "instance-state-name",
                "Values": [
                    "running",
                    "stopped"
                ]
            }
        ]
    )

    for reservation in response["Reservations"]:

        for instance in reservation["Instances"]:

            instance_id = instance["InstanceId"]

            tags = {
                tag["Key"]: tag["Value"]
                for tag in instance.get("Tags", [])
            }

            instance_name = tags.get("Name")

            if instance_name not in SCHEDULES:
                continue

            if day in [5, 6]:

                should_run = False

            else:

                should_run = is_scheduled(
                    current_time,
                    SCHEDULES[instance_name]
                )

            state = instance["State"]["Name"]

            if should_run and state == "stopped":

                ec2.start_instances(
                    InstanceIds=[instance_id]
                )

                print(
                    instance_name,
                    "STARTED"
                )

            elif not should_run and state == "running":

                ec2.stop_instances(
                    InstanceIds=[instance_id]
                )

                print(
                    instance_name,
                    "STOPPED"
                )

            else:

                print(
                    instance_name,
                    "No action:",
                    state
                )

    return {
        "statusCode": 200,
        "body": "All EC2 schedules checked successfully"
    }

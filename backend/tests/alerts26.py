"""Evaluate a single lab minute, deliver via in-memory SNS to an isolated SQS subscriber."""

import json

import pytest


def simulate(events):
    boto3 = pytest.importorskip("boto3")
    mock = pytest.importorskip("moto").mock_aws
    with mock():
        sns = boto3.client("sns", region_name="us-east-1")
        sqs = boto3.client("sqs", region_name="us-east-1")
        topic = sns.create_topic(Name="dc26")["TopicArn"]
        queue = sqs.create_queue(QueueName="ops26")["QueueUrl"]
        arn = sqs.get_queue_attributes(QueueUrl=queue, AttributeNames=["QueueArn"])["Attributes"][
            "QueueArn"
        ]
        sns.subscribe(TopicArn=topic, Protocol="sqs", Endpoint=arn)
        for name, limit in [("QueueAgeSeconds", 120), ("ProviderErrors", 1)]:
            row = next(r for r in events if name in r)
            if row[name] >= limit:
                sns.publish(
                    TopicArn=topic,
                    Message=json.dumps(
                        dict(
                            metric=name,
                            value=row[name],
                            threshold=limit,
                            request_id=row["request_id"],
                        )
                    ),
                )
        delivered = []
        for _ in range(2):
            message = sqs.receive_message(QueueUrl=queue)["Messages"][0]
            envelope = json.loads(message["Body"])
            assert envelope["TopicArn"] == topic
            delivered.append(json.loads(envelope["Message"]))
        assert {d["metric"] for d in delivered} == {"QueueAgeSeconds", "ProviderErrors"}
        print("PASS TC26.2 ops26", json.dumps(delivered))

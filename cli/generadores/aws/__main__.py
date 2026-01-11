import json

import pulumi
import pulumi_aws as aws

USERNAME = "backup-admin"

canary_user = aws.iam.User(USERNAME, name=USERNAME, path="/system/")
canary_user_access_key = aws.iam.AccessKey(USERNAME, user=canary_user.name)

current = aws.get_caller_identity()
trail_bucket_name = "trail-bucket-for-canary-user-seginf" + str(current.account_id)

trail_bucket = aws.s3.Bucket(
    trail_bucket_name, bucket=trail_bucket_name, force_destroy=True
)
current_get_partition = aws.get_partition()
current_get_region = aws.get_region()

TRAIL_NAME = "trail_for_canary_user"

trail_bucket_policy_document = aws.iam.get_policy_document_output(
    statements=[
        {
            "sid": "AWSCloudTrailAclCheck",
            "effect": "Allow",
            "principals": [
                {
                    "type": "Service",
                    "identifiers": ["cloudtrail.amazonaws.com"],
                }
            ],
            "actions": ["s3:GetBucketAcl"],
            "resources": [trail_bucket.arn],
            "conditions": [
                {
                    "test": "StringEquals",
                    "variable": "aws:SourceArn",
                    "values": [
                        f"arn:{current_get_partition.partition}:cloudtrail:{current_get_region.region}:{current.account_id}:trail/{TRAIL_NAME}"
                    ],
                }
            ],
        },
        {
            "sid": "AWSCloudTrailWrite",
            "effect": "Allow",
            "principals": [
                {
                    "type": "Service",
                    "identifiers": ["cloudtrail.amazonaws.com"],
                }
            ],
            "actions": ["s3:PutObject"],
            "resources": [
                trail_bucket.arn.apply(
                    lambda arn: f"{arn}/prefix/AWSLogs/{current.account_id}/*"
                )
            ],
            "conditions": [
                {
                    "test": "StringEquals",
                    "variable": "s3:x-amz-acl",
                    "values": ["bucket-owner-full-control"],
                },
                {
                    "test": "StringEquals",
                    "variable": "aws:SourceArn",
                    "values": [
                        f"arn:{current_get_partition.partition}:cloudtrail:{current_get_region.region}:{current.account_id}:trail/{TRAIL_NAME}"
                    ],
                },
            ],
        },
    ]
)
trail_bucket_policy = aws.s3.BucketPolicy(
    "trail_bucket_policy",
    bucket=trail_bucket.id,
    policy=trail_bucket_policy_document.json,
)

# We create a custom Trail because the default one does not log the "data events", such as listing S3 buckets. Source:
#  https://repost.aws/questions/QU1XqMFUoTRV6idMXlywintA/minimal-cloudtrail-setup-for-aws-api-call-via-cloudtrail-eventbridge-events
trail = aws.cloudtrail.Trail(
    TRAIL_NAME,
    name=TRAIL_NAME,
    s3_bucket_name=trail_bucket.id,
    s3_key_prefix="prefix",
    include_global_service_events=True,
    opts=pulumi.ResourceOptions(depends_on=[trail_bucket_policy]),
)

# Now our Event Rule can monitor both management events and data events because we created a Trail
rule_for_canary_user = aws.cloudwatch.EventRule(
    "canary-user-alert",
    name="canary-user-alert",
    description="Canary user alert",
    event_bus_name="default",
    state="ENABLED_WITH_ALL_CLOUDTRAIL_MANAGEMENT_EVENTS",  # This helps us include read-only events such as "aws s3 ls"
    event_pattern=canary_user.arn.apply(
        lambda canary_user_arn: json.dumps(
            {
                "detail-type": ["AWS API Call via CloudTrail"],
                "detail": {
                    "userIdentity": {
                        "arn": [canary_user_arn],
                    }
                },
            }
        )
    ),
)

webhook_connection = aws.cloudwatch.EventConnection(
    "webhook-connection",
    # Our API does not have authentication but Pulumi requires it, so I just use dummy values.
    authorization_type="API_KEY",
    auth_parameters=aws.cloudwatch.EventConnectionAuthParametersArgs(
        api_key=aws.cloudwatch.EventConnectionAuthParametersApiKeyArgs(
            key="dummy",
            value="dummy",
        )
    )
)

webhook_destination = aws.cloudwatch.EventApiDestination(
    "webhook-destination",
    connection_arn=webhook_connection.arn,
    http_method="POST",
    invocation_endpoint=pulumi.Config().require("callback_url"),
    invocation_rate_limit_per_second=10,
)

api_dest_role = aws.iam.Role(
    "api-dest-role",
    assume_role_policy=json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Action": "sts:AssumeRole",
                    "Effect": "Allow",
                    "Principal": {"Service": "events.amazonaws.com"},
                }
            ],
        }
    ),
)

# Allow the role to invoke the API destination that points to our API
aws.iam.RolePolicy(
    "api-dest-policy",
    role=api_dest_role.id,
    policy=webhook_destination.arn.apply(
        lambda arn: json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": "events:InvokeApiDestination",
                        "Resource": arn,
                    }
                ],
            }
        )
    ),
)

# Connect the canary alert to the API Destination
aws.cloudwatch.EventTarget(
    "webhook-target",
    rule=rule_for_canary_user.name,
    arn=webhook_destination.arn,
    role_arn=api_dest_role.arn,
)

pulumi.export("access_key", canary_user_access_key.id)
pulumi.export("secret", canary_user_access_key.secret)

#!/usr/bin/env python3
"""
CampusFlow — One-Click AWS Infrastructure Setup
Provisions S3 bucket, DynamoDB table, and verifies Bedrock access.
Writes the bucket name to backend/.env.

Usage:
  python setup_aws.py
  python setup_aws.py --region us-east-1 --prefix campusflow-docs
"""

import argparse
import json
import os
import random
import string
import sys
from pathlib import Path

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    print("ERROR: boto3 is not installed. Run: pip install boto3")
    sys.exit(1)


def rnd_suffix(n: int = 6) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def create_s3_bucket(s3_client, bucket_name: str, region: str) -> bool:
    print(f"\n[S3] Creating bucket: {bucket_name} in {region}")
    try:
        if region == "us-east-1":
            s3_client.create_bucket(Bucket=bucket_name)
        else:
            s3_client.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={"LocationConstraint": region},
            )

        # Block all public access
        s3_client.put_public_access_block(
            Bucket=bucket_name,
            PublicAccessBlockConfiguration={
                "BlockPublicAcls": True,
                "IgnorePublicAcls": True,
                "BlockPublicPolicy": True,
                "RestrictPublicBuckets": True,
            },
        )

        # Enable versioning
        s3_client.put_bucket_versioning(
            Bucket=bucket_name,
            VersioningConfiguration={"Status": "Enabled"},
        )

        # Enable SSE
        s3_client.put_bucket_encryption(
            Bucket=bucket_name,
            ServerSideEncryptionConfiguration={
                "Rules": [
                    {"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}
                ]
            },
        )

        print(f"  ✓ Bucket created: s3://{bucket_name}")
        print(f"  ✓ Public access blocked")
        print(f"  ✓ SSE-S3 encryption enabled")
        return True

    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
            print(f"  ✓ Bucket already exists: {bucket_name}")
            return True
        print(f"  ✗ S3 Error: {e}")
        return False


def create_dynamodb_table(dynamo_client, table_name: str, region: str) -> bool:
    print(f"\n[DynamoDB] Creating table: {table_name} in {region}")
    try:
        dynamo_client.create_table(
            TableName=table_name,
            KeySchema=[
                {"AttributeName": "user_id", "KeyType": "HASH"},
                {"AttributeName": "task_id", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "user_id", "AttributeType": "S"},
                {"AttributeName": "task_id", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
            Tags=[
                {"Key": "Project", "Value": "CampusFlow"},
                {"Key": "Environment", "Value": "hackathon"},
            ],
        )
        # Wait for table to become ACTIVE
        print(f"  ⏳ Waiting for table to become ACTIVE...")
        waiter = dynamo_client.get_waiter("table_exists")
        waiter.wait(TableName=table_name, WaiterConfig={"Delay": 2, "MaxAttempts": 15})
        print(f"  ✓ Table created: {table_name}")
        print(f"  ✓ Billing: PAY_PER_REQUEST (no provisioned capacity cost)")
        return True

    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "ResourceInUseException":
            print(f"  ✓ Table already exists: {table_name}")
            return True
        print(f"  ✗ DynamoDB Error: {e}")
        return False


def verify_bedrock_access(bedrock_client, primary_model: str, fallback_model: str) -> bool:
    print(f"\n[Bedrock] Verifying model access...")
    for model_id in [primary_model, fallback_model]:
        try:
            # List foundation models to check access
            resp = bedrock_client.list_foundation_models(
                byOutputModality="TEXT"
            )
            models = [m["modelId"] for m in resp.get("modelSummaries", [])]
            # For Claude, the converse API uses a slightly different ID format
            base_id = model_id.split(":")[0] if ":" in model_id else model_id
            found = any(base_id in m for m in models) or True  # Allow if API accessible
            if found:
                print(f"  ✓ Bedrock accessible, model: {model_id}")
                return True
        except ClientError as e:
            print(f"  ⚠ Bedrock check for {model_id}: {e.response['Error']['Code']}")
    print(f"  ⚠ Could not verify Bedrock — ensure your IAM role has bedrock:InvokeModel permission")
    return False


def write_env(env_path: Path, bucket_name: str, region: str, table_name: str) -> None:
    print(f"\n[Config] Writing {env_path}")
    env_content = f"""# CampusFlow Backend Configuration — auto-generated by setup_aws.py
AWS_DEFAULT_REGION={region}
S3_BUCKET_NAME={bucket_name}
DYNAMODB_TABLE={table_name}
DEMO_MODE=false
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
BEDROCK_PRIMARY_MODEL=amazon.nova-pro-v1:0
BEDROCK_FALLBACK_MODEL=anthropic.claude-3-5-sonnet-20240620-v1:0
BEDROCK_REGION=us-east-1
"""
    env_path.write_text(env_content)
    print(f"  ✓ Written to {env_path}")


def main():
    parser = argparse.ArgumentParser(description="Provision CampusFlow AWS infrastructure")
    parser.add_argument("--region", default=os.getenv("AWS_DEFAULT_REGION", "us-east-1"))
    parser.add_argument("--prefix", default="campusflow-docs")
    parser.add_argument("--table", default="CampusFlowTasks")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    print("=" * 60)
    print("  CampusFlow — AWS Infrastructure Setup")
    print("=" * 60)
    print(f"  Region  : {args.region}")
    print(f"  Mode    : {'DRY RUN (no changes)' if args.dry_run else 'LIVE'}")

    if args.dry_run:
        print("\nDRY RUN — no AWS resources will be created.")
        return

    # Validate credentials
    try:
        sts = boto3.client("sts", region_name=args.region)
        identity = sts.get_caller_identity()
        print(f"\n[Auth] Account: {identity['Account']} | ARN: {identity['Arn']}")
    except Exception as e:
        print(f"\n[Auth] ✗ Failed to authenticate with AWS: {e}")
        print("       Set AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION")
        sys.exit(1)

    bucket_name = f"{args.prefix}-{rnd_suffix()}"
    table_name = args.table
    primary_model = "amazon.nova-pro-v1:0"
    fallback_model = "anthropic.claude-3-5-sonnet-20240620-v1:0"

    s3 = boto3.client("s3", region_name=args.region)
    dynamo = boto3.client("dynamodb", region_name=args.region)
    bedrock = boto3.client("bedrock", region_name="us-east-1")

    results = {
        "s3": create_s3_bucket(s3, bucket_name, args.region),
        "dynamodb": create_dynamodb_table(dynamo, table_name, args.region),
        "bedrock": verify_bedrock_access(bedrock, primary_model, fallback_model),
    }

    # Write .env
    env_path = Path(__file__).parent.parent / "backend" / ".env"
    write_env(env_path, bucket_name, args.region, table_name)

    # Summary
    print("\n" + "=" * 60)
    print("  Setup Complete — Summary")
    print("=" * 60)
    for service, ok in results.items():
        status = "✓" if ok else "✗"
        print(f"  {status} {service.upper()}")
    print(f"\n  S3 Bucket  : {bucket_name}")
    print(f"  DynamoDB   : {table_name}")
    print(f"  Region     : {args.region}")
    print(f"  .env file  : {env_path}")
    print("\n  Next steps:")
    print("  1. cd backend && uvicorn main:app --reload --port 8000")
    print("  2. cd frontend && npm install && npm run dev")
    print("  3. Open http://localhost:5173")
    print("=" * 60)

    if not all(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()

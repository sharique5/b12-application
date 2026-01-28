#!/usr/bin/env python3
"""
B12 Application Submission Script

This script POSTs an application to B12's submission endpoint with HMAC-SHA256 signing.
"""

import hashlib
import hmac
import json
import os
import sys
from datetime import datetime, timezone

import requests


def get_iso_timestamp() -> str:
    """Generate an ISO 8601 timestamp with milliseconds."""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def create_signature(payload: bytes, secret: str) -> str:
    """Create HMAC-SHA256 signature of the payload."""
    signature = hmac.new(
        key=secret.encode("utf-8"),
        msg=payload,
        digestmod=hashlib.sha256
    )
    return f"sha256={signature.hexdigest()}"


def create_payload(
    name: str,
    email: str,
    resume_link: str,
    repository_link: str,
    action_run_link: str,
    timestamp: str | None = None
) -> bytes:
    """
    Create the JSON payload with compact separators and sorted keys.
    
    Returns UTF-8 encoded bytes.
    """
    data = {
        "action_run_link": action_run_link,
        "email": email,
        "name": name,
        "repository_link": repository_link,
        "resume_link": resume_link,
        "timestamp": timestamp or get_iso_timestamp(),
    }
    
    # Compact JSON with sorted keys, no extra whitespace
    json_str = json.dumps(data, separators=(",", ":"), sort_keys=True)
    return json_str.encode("utf-8")


def submit_application(payload: bytes, signature: str) -> dict:
    """POST the application to B12's submission endpoint."""
    url = "https://b12.io/apply/submission"
    
    headers = {
        "Content-Type": "application/json",
        "X-Signature-256": signature,
    }
    
    response = requests.post(url, data=payload, headers=headers, timeout=30)
    response.raise_for_status()
    
    return response.json()


def main():
    # Configuration - these should be set as environment variables or secrets
    # The signing secret (treat as secret in implementation)
    signing_secret = os.environ.get("B12_SIGNING_SECRET", "hello-there-from-b12")
    
    # Required application details
    name = os.environ.get("APPLICANT_NAME")
    email = os.environ.get("APPLICANT_EMAIL")
    resume_link = os.environ.get("RESUME_LINK")
    repository_link = os.environ.get("REPOSITORY_LINK")
    action_run_link = os.environ.get("ACTION_RUN_LINK")
    
    # Validate required fields
    missing_fields = []
    if not name:
        missing_fields.append("APPLICANT_NAME")
    if not email:
        missing_fields.append("APPLICANT_EMAIL")
    if not resume_link:
        missing_fields.append("RESUME_LINK")
    if not repository_link:
        missing_fields.append("REPOSITORY_LINK")
    if not action_run_link:
        missing_fields.append("ACTION_RUN_LINK")
    
    if missing_fields:
        print(f"Error: Missing required environment variables: {', '.join(missing_fields)}")
        sys.exit(1)
    
    # Create the payload
    payload = create_payload(
        name=name,
        email=email,
        resume_link=resume_link,
        repository_link=repository_link,
        action_run_link=action_run_link,
    )
    
    print(f"Payload: {payload.decode('utf-8')}")
    
    # Create the signature
    signature = create_signature(payload, signing_secret)
    print(f"Signature: {signature}")
    
    # Submit the application
    try:
        response = submit_application(payload, signature)
        print(f"Response: {response}")
        
        if response.get("success"):
            receipt = response.get("receipt")
            print(f"\n{'='*50}")
            print(f"SUCCESS! Your submission receipt is:")
            print(f"{receipt}")
            print(f"{'='*50}\n")
        else:
            print("Submission was not successful.")
            sys.exit(1)
            
    except requests.exceptions.RequestException as e:
        print(f"Error submitting application: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

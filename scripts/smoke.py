"""Check the public homepage and health endpoint without creating data."""
import argparse
import json
from urllib.request import urlopen


parser = argparse.ArgumentParser()
parser.add_argument("url")
parser.add_argument("--revision")
args = parser.parse_args()
origin = args.url.rstrip("/")

with urlopen(origin + "/", timeout=15) as response:
    homepage = response.read().decode()
    if response.status != 200 or "SmartCare" not in homepage:
        raise SystemExit("Homepage check failed")

with urlopen(origin + "/api/health", timeout=15) as response:
    if response.status != 200 or json.load(response).get("status") != "ok":
        raise SystemExit("Health check failed")
    if args.revision and response.headers.get("X-SmartCare-Revision") != args.revision:
        raise SystemExit("Expected revision is not live yet")

print("SmartCare homepage and health check passed")

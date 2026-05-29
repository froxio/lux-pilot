#!/bin/bash
# Deploy the autodimsensor C2C fulfillment Lambda.
#
# Usage:
#   ./deploy.sh <function-name>                  — update Lambda code only
#   ./deploy.sh <function-name> --init <bucket>  — also upload initial config.json to S3
#
# AWS SDK v3 is bundled in Node 20 runtime — no node_modules to zip.
set -e

FUNCTION_NAME="${1:?usage: ./deploy.sh <function-name> [--init <s3-bucket>]}"
ZIP_FILE="autodimsensor-lambda.zip"

zip -j "$ZIP_FILE" index.js package.json
aws lambda update-function-code --function-name "$FUNCTION_NAME" --zip-file "fileb://$ZIP_FILE"
rm "$ZIP_FILE"
echo "Deployed $FUNCTION_NAME"

if [[ "${2}" == "--init" ]]; then
  BUCKET="${3:?--init requires a bucket name}"
  aws s3 cp config-initial.json "s3://${BUCKET}/autodimsensor/config" \
    --content-type application/json
  echo "Uploaded initial config to s3://${BUCKET}/autodimsensor/config"
fi

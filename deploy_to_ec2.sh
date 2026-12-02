#!/bin/bash
# Run this locally after the EC2 instance is up.
# Usage: bash deploy_to_ec2.sh <EC2_PUBLIC_IP> <path_to_keypair.pem>
#
# Example: bash deploy_to_ec2.sh 54.123.45.67 ~/Downloads/mhl-key.pem

set -e
EC2_IP="$1"
KEY="$2"
REMOTE="ec2-user@${EC2_IP}"
APP_DIR="/opt/mhlmeddata"

if [[ -z "$EC2_IP" || -z "$KEY" ]]; then
  echo "Usage: $0 <EC2_IP> <key.pem>"
  exit 1
fi

echo "==> Copying app files to EC2..."
# Files to deploy
rsync -avz --progress \
  -e "ssh -i $KEY -o StrictHostKeyChecking=no" \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude 'shots/' \
  --exclude 'graphify-out/' \
  --exclude '*.pem' \
  --exclude 'ec2_bootstrap.sh' \
  --exclude 'deploy_to_ec2.sh' \
  ./ "${REMOTE}:${APP_DIR}/"

echo "==> Installing/updating dependencies..."
ssh -i "$KEY" -o StrictHostKeyChecking=no "$REMOTE" \
  "cd $APP_DIR && python3.11 -m pip install -r requirements.txt -q"

echo "==> Restarting app service..."
ssh -i "$KEY" -o StrictHostKeyChecking=no "$REMOTE" \
  "sudo systemctl restart mhlmeddata && sudo systemctl restart nginx"

echo ""
echo "✓ Deployed! App live at: http://${EC2_IP}"

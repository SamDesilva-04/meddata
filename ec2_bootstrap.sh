#!/bin/bash
# EC2 User Data bootstrap — Amazon Linux 2023
set -e

# System packages
dnf update -y
dnf install -y python3.11 python3.11-pip python3.11-devel git nginx

# App directory
mkdir -p /opt/mhlmeddata
cd /opt/mhlmeddata

# Clone or copy app (replace with your repo URL or use scp)
# git clone https://github.com/YOUR_USER/YOUR_REPO.git .

# Install Python deps
python3.11 -m pip install --upgrade pip
python3.11 -m pip install -r requirements.txt

# Create .env
cat > /opt/mhlmeddata/.env <<'ENV'
MHL_SECRET=CHANGE_ME_RANDOM_STRING_32CHARS
MHL_S3_BUCKET=mhl-meddata-analytics
PORT=8000
ENV

# Systemd service
cat > /etc/systemd/system/mhlmeddata.service <<'SERVICE'
[Unit]
Description=MHL MEDDATA Flask App
After=network.target

[Service]
User=ec2-user
WorkingDirectory=/opt/mhlmeddata
EnvironmentFile=/opt/mhlmeddata/.env
ExecStart=/usr/local/bin/gunicorn server:app \
    --workers 2 \
    --bind 0.0.0.0:8000 \
    --timeout 120 \
    --access-logfile /var/log/mhlmeddata/access.log \
    --error-logfile /var/log/mhlmeddata/error.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SERVICE

mkdir -p /var/log/mhlmeddata
chown ec2-user:ec2-user /var/log/mhlmeddata

# Nginx reverse proxy (port 80 → gunicorn 8000)
cat > /etc/nginx/conf.d/mhlmeddata.conf <<'NGINX'
server {
    listen 80;
    server_name _;

    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120;
    }
}
NGINX

# Remove default nginx site
rm -f /etc/nginx/conf.d/default.conf

systemctl daemon-reload
systemctl enable mhlmeddata
systemctl start mhlmeddata
systemctl enable nginx
systemctl start nginx

echo "Bootstrap complete. App running at http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)"

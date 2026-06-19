# 🚀 AWS EC2 Self-Service Automation Portal

A powerful, lightweight FastAPI-based portal for self-service AWS EC2 instance management. Designed for dev teams to provision temporary resources with automated cleanup to keep cloud costs at zero.

![AESTHETIC PORTAL](https://img.shields.io/badge/UI-Modern_Bootstrap_5-blueviolet)
![BACKEND](https://img.shields.io/badge/Backend-FastAPI-green)
![AWS](https://img.shields.io/badge/AWS-Boto3-orange)

## ✨ Key Features

- **Dynamic Resource Fetching**: Automatically lists your Key-Pairs, Security Groups, and Subnets directly from AWS.
- **Smart AMI Lookup**: Resolves the latest Ubuntu AMI IDs (22.04 / 24.04) based on name patterns.
- **Auto-Termination Timer**: Set an expiry duration (1hr, 2hrs, etc.); the app will automatically terminate the instance when time is up.
- **VPC Aware**: Labels Security Groups and Subnets with their VPC IDs to prevent "cross-network" errors.
- **Premium UI**: Dark-themed, glassmorphic design built with Bootstrap 5 and Google Fonts (Inter/Outfit).

## 🛠️ Tech Stack

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **Templating**: [Jinja2](https://jinja.palletsprojects.com/)
- **AWS SDK**: [Boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
- **Scheduling**: [APScheduler](https://apscheduler.readthedocs.io/)
- **Frontend**: Bootstrap 5 + Bootstrap Icons

## 📋 Prerequisites

- Python 3.9+
- AWS CLI configured with active credentials (`~/.aws/credentials`)
- Proper IAM permissions for EC2 (Describe, Run, Start, Stop, Terminate)

## 🚀 Getting Started

### 1. Clone & Setup
```powershell
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file in the root directory (already included):
```env
AWS_REGION=us-east-1      # Change to your target region
APP_PORT=8000
APP_HOST=127.0.0.1
```

### 3. Run the App
```powershell
python main.py
```
Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

## 📁 File Structure

- `main.py`: Application entry point, routes, and background scheduling.
- `aws_helpers.py`: Isolated Boto3 logic for AWS communication.
- `templates/`: Jinja2 HTML templates.
- `.env`: Externalized configuration settings.
- `requirements.txt`: Project dependencies.

## ⚠️ Important Note on Termination
The app uses an **in-memory scheduler** by default (customizable to persistent SQLite). To ensure EC2 instances are terminated on time, the terminal process must remain running. If you restart the terminal, instances created during the previous session will need to be terminated manually if the schedule was lost.

---

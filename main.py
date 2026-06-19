import os
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import aws_helpers
import uvicorn
import logging

# Setup Templates and Logging
templates = Jinja2Templates(directory="templates")
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="AWS EC2 Automation Portal")

# Initialize Background Scheduler for automated termination
scheduler = BackgroundScheduler()
scheduler.start()

@app.get("/")
async def dashboard(request: Request):
    """Render the dashboard listing all EC2 instances."""
    instances = aws_helpers.get_instances()
    return templates.TemplateResponse("index.html", {"request": request, "instances": instances})

@app.get("/create")
async def create_form(request: Request):
    """Render the instance creation form with dynamic AWS options."""
    key_pairs = aws_helpers.get_key_pairs()
    security_groups = aws_helpers.get_security_groups()
    subnets = aws_helpers.get_subnets()
    instance_types = aws_helpers.get_free_tier_types()
    return templates.TemplateResponse("create.html", {
        "request": request, 
        "key_pairs": key_pairs, 
        "security_groups": security_groups,
        "subnets": subnets,
        "instance_types": instance_types
    })

@app.post("/create")
async def process_create(
    name: str = Form(...),
    ami_pattern: str = Form(...),
    instance_type: str = Form(...),
    key_name: str = Form(...),
    sg_id: str = Form(...),
    subnet_id: str = Form(None),
    expiry: int = Form(...)
):
    """Handle form submission, resolve AMI, launch instance, and schedule termination."""
    try:
        # Resolve AMI pattern to ID
        ami_id = aws_helpers.get_ami_id_by_name(ami_pattern)
        if not ami_id:
            raise HTTPException(status_code=400, detail=f"Could not find a valid AMI for pattern: {ami_pattern}")
            
        # Launch the instance
        instance_id = aws_helpers.launch_instance(ami_id, instance_type, key_name, sg_id, name, subnet_id)
        
        # Schedule termination if expiry is set (>0 minutes)
        if expiry > 0:
            run_at = datetime.now() + timedelta(minutes=expiry)
            scheduler.add_job(
                aws_helpers.terminate_instance, 
                'date', 
                run_date=run_at, 
                args=[instance_id],
                id=f"terminate_{instance_id}",
                replace_existing=True
            )
            logger.info(f"Scheduled termination for {instance_id} at {run_at}")

        return RedirectResponse(url="/", status_code=303)
    except Exception as e:
        logger.error(f"Failed to create instance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/instance/{action}/{instance_id}")
async def instance_action(action: str, instance_id: str):
    """Handle lifecycle actions (start, stop, terminate)."""
    try:
        if action not in ['start', 'stop', 'terminate']:
            raise HTTPException(status_code=400, detail="Invalid action")
            
        aws_helpers.manage_instance(instance_id, action)
        
        # If manual termination is requested, remove any scheduled job for this instance
        if action == 'terminate':
            job_id = f"terminate_{instance_id}"
            if scheduler.get_job(job_id):
                scheduler.remove_job(job_id)
                logger.info(f"Removed scheduled termination job for {instance_id}")

        return RedirectResponse(url="/", status_code=303)
    except Exception as e:
        logger.error(f"Action failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    host = os.getenv('APP_HOST', '127.0.0.1')
    port = int(os.getenv('APP_PORT', 8000))
    uvicorn.run(app, host=host, port=port)

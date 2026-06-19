import boto3
from botocore.exceptions import ClientError
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_ec2_client():
    """Returns a boto3 EC2 client using default credentials."""
    return boto3.client('ec2')

def get_key_pairs():
    """Fetch all available Key-Pair names."""
    try:
        client = get_ec2_client()
        response = client.describe_key_pairs()
        return [kp['KeyName'] for kp in response.get('KeyPairs', [])]
    except ClientError as e:
        logger.error(f"Error fetching key pairs: {e}")
        return []

def get_security_groups():
    """Fetch all available Security Group IDs and Names."""
    try:
        client = get_ec2_client()
        response = client.describe_security_groups()
        groups = []
        for sg in response.get('SecurityGroups', []):
            groups.append({
                'id': sg['GroupId'],
                'name': sg['GroupName'],
                'vpc_id': sg.get('VpcId')
            })
        return groups
    except ClientError as e:
        logger.error(f"Error fetching security groups: {e}")
        return []

def get_subnets():
    """Fetch all available Subnets."""
    try:
        client = get_ec2_client()
        response = client.describe_subnets()
        subnets = []
        for sn in response.get('Subnets', []):
            subnets.append({
                'id': sn['SubnetId'],
                'vpc_id': sn['VpcId'],
                'az': sn['AvailabilityZone'],
                'cidr': sn['CidrBlock']
            })
        return subnets
    except ClientError as e:
        logger.error(f"Error fetching subnets: {e}")
        return []

def get_free_tier_types():
    """Fetch instance types that are free-tier eligible in this account/region."""
    try:
        client = get_ec2_client()
        paginator = client.get_paginator('describe_instance_types')
        free_tier_types = []
        # Iterate through every page automatically
        page_iterator = paginator.paginate(
            Filters=[{'Name': 'free-tier-eligible', 'Values': ['true']}]
        )
        for page in page_iterator:
            for instance in page['InstanceTypes']:
                free_tier_types.append(instance['InstanceType'])
        return sorted(free_tier_types)
    except ClientError as e:
        logger.error(f"Error fetching free tier types: {e}")
        # Fallback common types
        return ["t2.micro", "t3.micro", "t3.small"]

def get_instances():
    """Fetch all EC2 instances and return a list of dicts."""
    try:
        client = get_ec2_client()
        response = client.describe_instances()
        instances = []
        for reservation in response.get('Reservations', []):
            for inst in reservation.get('Instances', []):
                name = "N/A"
                for tag in inst.get('Tags', []):
                    if tag['Key'] == 'Name':
                        name = tag['Value']
                        break
                
                instances.append({
                    'id': inst['InstanceId'],
                    'name': name,
                    'ip': inst.get('PublicIpAddress', 'N/A'),
                    'state': inst['State']['Name'],
                    'type': inst['InstanceType']
                })
        return instances
    except ClientError as e:
        logger.error(f"Error fetching instances: {e}")
        return []

def launch_instance(ami_id, instance_type, key_name, sg_id, instance_name, subnet_id=None):
    """Launch a new EC2 instance."""
    try:
        client = get_ec2_client()
        params = {
            'ImageId': ami_id,
            'InstanceType': instance_type,
            'KeyName': key_name,
            'SecurityGroupIds': [sg_id],
            'MinCount': 1,
            'MaxCount': 1,
            'TagSpecifications': [
                {
                    'ResourceType': 'instance',
                    'Tags': [{'Key': 'Name', 'Value': instance_name}]
                }
            ]
        }
        if subnet_id:
            params['SubnetId'] = subnet_id
            
        response = client.run_instances(**params)
        instance_id = response['Instances'][0]['InstanceId']
        logger.info(f"Launched instance: {instance_id}")
        return instance_id
    except ClientError as e:
        logger.error(f"Error launching instance: {e}")
        raise e

def get_ami_id_by_name(ami_name_pattern):
    """Find the latest AMI ID matching a specific name pattern."""
    try:
        client = get_ec2_client()
        response = client.describe_images(
            Filters=[
                {'Name': 'name', 'Values': [ami_name_pattern]},
                {'Name': 'state', 'Values': ['available']}
            ],
            Owners=['099720109477']  # Canonical (Ubuntu)
        )
        # Sort by creation date descending
        images = sorted(response['Images'], key=lambda x: x['CreationDate'], reverse=True)
        if images:
            return images[0]['ImageId']
        return None
    except ClientError as e:
        logger.error(f"Error fetching AMI by name: {e}")
        return None

def terminate_instance(instance_id):
    """Terminate an EC2 instance (used by scheduler)."""
    try:
        client = get_ec2_client()
        client.terminate_instances(InstanceIds=[instance_id])
        logger.info(f"Terminated instance: {instance_id}")
    except ClientError as e:
        logger.error(f"Error terminating instance {instance_id}: {e}")

def manage_instance(instance_id, action):
    """Start, Stop, or Terminate an EC2 instance."""
    try:
        client = get_ec2_client()
        if action == 'start':
            client.start_instances(InstanceIds=[instance_id])
        elif action == 'stop':
            client.stop_instances(InstanceIds=[instance_id])
        elif action == 'terminate':
            client.terminate_instances(InstanceIds=[instance_id])
        logger.info(f"Action {action} executed on {instance_id}")
    except ClientError as e:
        logger.error(f"Error executing {action} on {instance_id}: {e}")
        raise e

import boto3
import json
import dotenv
import os

# Load environment variables
dotenv.load_dotenv()

def check_available_models():
    """Check what Bedrock models are available in your account."""
    try:
        # Create bedrock client for listing models
        bedrock = boto3.client(
            service_name='bedrock',
            region_name=os.getenv('AWS_REGION', 'eu-west-2'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        print("Checking available foundation models...")
        
        # List foundation models
        response = bedrock.list_foundation_models()
        
        print(f"\nFound {len(response['modelSummaries'])} models:")
        print("-" * 80)
        
        claude_models = []
        for model in response['modelSummaries']:
            if 'claude' in model['modelId'].lower():
                claude_models.append(model)
                print(f"✓ {model['modelId']}")
                print(f"  Provider: {model['providerName']}")
                print(f"  Input modalities: {model.get('inputModalities', [])}")
                print(f"  Output modalities: {model.get('outputModalities', [])}")
                print()
        
        if not claude_models:
            print("No Claude models found. Available models:")
            for model in response['modelSummaries']:
                print(f"- {model['modelId']} ({model['providerName']})")
        
        return claude_models
        
    except Exception as e:
        print(f"Error checking models: {str(e)}")
        print("\nTo enable models in Bedrock:")
        print("1. Go to AWS Bedrock console")
        print("2. Navigate to 'Model access' in the sidebar")
        print("3. Click 'Manage model access'")
        print("4. Enable access for Claude models")
        print("5. Wait for approval (usually instant for Claude)")
        return []

if __name__ == "__main__":
    check_available_models() 
import os
import logging
import json
from datetime import datetime
import dotenv

# Load environment variables
dotenv.load_dotenv()

# Configure logging
log_directory = os.getenv("LOG_DIR", "logs")
os.makedirs(log_directory, exist_ok=True)
log_file = os.path.join(log_directory, f"llm_calls_{datetime.now().strftime('%Y%m%d')}.log")

# Set up logger
logger = logging.getLogger("llm_logger")
logger.setLevel(logging.INFO)
logger.propagate = False  # Prevent propagation to root logger
file_handler = logging.FileHandler(log_file)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)

# Simple cache configuration
cache_file = "llm_cache.json"

# Azure OpenAI configuration
def call_llm(prompt: str, use_cache: bool = True) -> str:
    # Log the prompt
    logger.info(f"PROMPT: {prompt}")
    
    # Check cache if enabled
    if use_cache:
        # Load cache from disk
        cache = {}
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r') as f:
                    cache = json.load(f)
            except:
                logger.warning(f"Failed to load cache, starting with empty cache")
        
        # Return from cache if exists
        if prompt in cache:
            logger.info(f"RESPONSE: {cache[prompt]}")
            return cache[prompt]
    
    # Configure Azure OpenAI client
    try:
        from openai import AzureOpenAI
        
        # Get Azure OpenAI configuration from environment variables
        api_key = os.getenv('AZURE_OPENAI_API_KEY')
        endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
        api_version = os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-15-preview')
        deployment_name = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME')
        
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY environment variable is not set")
        if not endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT environment variable is not set")
        if not deployment_name:
            raise ValueError("AZURE_OPENAI_DEPLOYMENT_NAME environment variable is not set")
        
        # Initialize Azure OpenAI client
        client = AzureOpenAI(
            api_key=api_key,
            api_version=api_version,
            azure_endpoint=endpoint
        )
        
        # Call Azure OpenAI
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=int(os.getenv('MAX_TOKENS', '8192')),
            temperature=float(os.getenv('TEMPERATURE', '0.1')),
            top_p=float(os.getenv('TOP_P', '0.9'))
        )
        
        # Extract response text
        response_text = response.choices[0].message.content
        
        # Log the response
        logger.info(f"RESPONSE: {response_text}")
        
        # Update cache if enabled
        if use_cache:
            # Load cache again to avoid overwrites
            cache = {}
            if os.path.exists(cache_file):
                try:
                    with open(cache_file, 'r') as f:
                        cache = json.load(f)
                except:
                    pass
            
            # Add to cache and save
            cache[prompt] = response_text
            try:
                with open(cache_file, 'w') as f:
                    json.dump(cache, f)
            except Exception as e:
                logger.error(f"Failed to save cache: {e}")
        
        return response_text
        
    except Exception as e:
        logger.error(f"Error calling Azure OpenAI: {str(e)}")
        raise e

# # Previous AWS Bedrock implementation (commented out)
# def call_llm_bedrock(prompt: str, use_cache: bool = True) -> str:
#     import boto3
#     # Log the prompt
#     logger.info(f"PROMPT: {prompt}")
#     
#     # Check cache if enabled
#     if use_cache:
#         # Load cache from disk
#         cache = {}
#         if os.path.exists(cache_file):
#             try:
#                 with open(cache_file, 'r') as f:
#                     cache = json.load(f)
#             except:
#                 logger.warning(f"Failed to load cache, starting with empty cache")
#         
#         # Return from cache if exists
#         if prompt in cache:
#             logger.info(f"RESPONSE: {cache[prompt]}")
#             return cache[prompt]
#     
#     # Configure AWS Bedrock client
#     try:
#         bedrock = boto3.client(
#             service_name='bedrock-runtime',
#             region_name=os.getenv('AWS_REGION', 'eu-west-2'),
#             aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
#             aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
#         )
#         
#         # Use Claude 3 Haiku which has higher rate limits and is cheaper
#         model_id = os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-haiku-20240307-v1:0')
#         
#         # Prepare the request body
#         body = json.dumps({
#             "anthropic_version": "bedrock-2023-05-31",
#             "max_tokens": int(os.getenv('MAX_TOKENS', '8192')),  # Increased from 4096
#             "messages": [
#                 {
#                     "role": "user",
#                     "content": prompt
#                 }
#             ],
#             "temperature": float(os.getenv('TEMPERATURE', '0.1')),
#             "top_p": float(os.getenv('TOP_P', '0.9'))
#         })
#         
#         # Call Bedrock
#         response = bedrock.invoke_model(
#             modelId=model_id,
#             body=body,
#             contentType='application/json',
#             accept='application/json'
#         )
#         
#         # Parse response
#         response_body = json.loads(response['body'].read())
#         response_text = response_body['content'][0]['text']
#         
#         # Log the response
#         logger.info(f"RESPONSE: {response_text}")
#         
#         # Update cache if enabled
#         if use_cache:
#             # Load cache again to avoid overwrites
#             cache = {}
#             if os.path.exists(cache_file):
#                 try:
#                     with open(cache_file, 'r') as f:
#                         cache = json.load(f)
#                 except:
#                     pass
#             
#             # Add to cache and save
#             cache[prompt] = response_text
#             try:
#                 with open(cache_file, 'w') as f:
#                     json.dump(cache, f)
#             except Exception as e:
#                 logger.error(f"Failed to save cache: {e}")
#         
#         return response_text
#         
#     except Exception as e:
#         logger.error(f"Error calling Bedrock: {str(e)}")
#         raise e

# # Previous Google Gemini implementation (commented out)
# def call_llm(prompt: str, use_cache: bool = True) -> str:
#     from google import genai
#     # Log the prompt
#     logger.info(f"PROMPT: {prompt}")
#     
#     # Check cache if enabled
#     if use_cache:
#         # Load cache from disk
#         cache = {}
#         if os.path.exists(cache_file):
#             try:
#                 with open(cache_file, 'r') as f:
#                     cache = json.load(f)
#             except:
#                 logger.warning(f"Failed to load cache, starting with empty cache")
#         
#         # Return from cache if exists
#         if prompt in cache:
#             logger.info(f"RESPONSE: {cache[prompt]}")
#             return cache[prompt]
#     
#     # Call the LLM if not in cache or cache disabled
#     client = genai.Client(
#         api_key=os.getenv("GEMINI_API_KEY", "AIzaSyD3E2qoqdMm7ogIB5MsnE1Jt9C3oWSHWeE")
#     )
#     model = os.getenv("GEMINI_MODEL", "gemini-2.5-pro-preview-03-25")
#     response = client.models.generate_content(
#         model=model,
#         contents=[prompt]
#     )
#     response_text = response.text
#     
#     # Log the response
#     logger.info(f"RESPONSE: {response_text}")
#     
#     # Update cache if enabled
#     if use_cache:
#         # Load cache again to avoid overwrites
#         cache = {}
#         if os.path.exists(cache_file):
#             try:
#                 with open(cache_file, 'r') as f:
#                     cache = json.load(f)
#             except:
#                 pass
#         
#         # Add to cache and save
#         cache[prompt] = response_text
#         try:
#             with open(cache_file, 'w') as f:
#                 json.dump(cache, f)
#         except Exception as e:
#             logger.error(f"Failed to save cache: {e}")
#     
#     return response_text

# # Use Anthropic Claude 3.7 Sonnet Extended Thinking
# def call_llm(prompt, use_cache: bool = True):
#     from anthropic import Anthropic
#     client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", "your-api-key"))
#     response = client.messages.create(
#         model="claude-3-7-sonnet-20250219",
#         max_tokens=21000,
#         thinking={
#             "type": "enabled",
#             "budget_tokens": 20000
#         },
#         messages=[
#             {"role": "user", "content": prompt}
#         ]
#     )
#     return response.content[1].text

# # Use OpenAI o1
# def call_llm(prompt, use_cache: bool = True):    
#     from openai import OpenAI
#     client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", "your-api-key"))
#     r = client.chat.completions.create(
#         model="o1",
#         messages=[{"role": "user", "content": prompt}],
#         response_format={
#             "type": "text"
#         },
#         reasoning_effort="medium",
#         store=False
#     )
#     return r.choices[0].message.content

if __name__ == "__main__":
    test_prompt = "Hello, how are you?"
    
    # First call - should hit the API
    print("Making call...")
    response1 = call_llm(test_prompt, use_cache=False)
    print(f"Response: {response1}")
    

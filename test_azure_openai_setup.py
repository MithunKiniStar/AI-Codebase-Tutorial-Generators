#!/usr/bin/env python3
"""
Test script to verify Azure OpenAI configuration and connectivity.
Run this script to ensure your Azure OpenAI credentials and deployments are working correctly.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_azure_openai_chat():
    """Test Azure OpenAI chat completion"""
    try:
        from openai import AzureOpenAI
        
        # Get configuration
        api_key = os.getenv('AZURE_OPENAI_API_KEY')
        endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
        api_version = os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-15-preview')
        deployment_name = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME')
        
        print("🔧 Testing Azure OpenAI Chat Configuration...")
        print(f"   Endpoint: {endpoint}")
        print(f"   API Version: {api_version}")
        print(f"   Deployment: {deployment_name}")
        
        # Validate configuration
        missing_vars = []
        if not api_key:
            missing_vars.append("AZURE_OPENAI_API_KEY")
        if not endpoint:
            missing_vars.append("AZURE_OPENAI_ENDPOINT")
        if not deployment_name:
            missing_vars.append("AZURE_OPENAI_DEPLOYMENT_NAME")
        
        if missing_vars:
            print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
            return False
        
        # Initialize client
        client = AzureOpenAI(
            api_key=api_key,
            api_version=api_version,
            azure_endpoint=endpoint
        )
        
        # Test API call
        print("   Making test API call...")
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {
                    "role": "user",
                    "content": "Hello! This is a test message. Please respond briefly."
                }
            ],
            max_tokens=100,
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content
        print(f"✅ Chat API working! Response: {response_text[:100]}...")
        return True
        
    except Exception as e:
        print(f"❌ Chat API test failed: {str(e)}")
        return False

def test_azure_openai_embeddings():
    """Test Azure OpenAI embeddings"""
    try:
        from openai import AzureOpenAI
        
        # Get configuration
        api_key = os.getenv('AZURE_OPENAI_API_KEY')
        endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
        api_version = os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-15-preview')
        embedding_deployment = os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME')
        
        print("\n🔧 Testing Azure OpenAI Embeddings Configuration...")
        print(f"   Endpoint: {endpoint}")
        print(f"   API Version: {api_version}")
        print(f"   Embedding Deployment: {embedding_deployment}")
        
        # Validate configuration
        if not embedding_deployment:
            print("❌ Missing AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME environment variable")
            return False
        
        # Initialize client
        client = AzureOpenAI(
            api_key=api_key,
            api_version=api_version,
            azure_endpoint=endpoint
        )
        
        # Test embeddings API call
        print("   Making test embeddings API call...")
        response = client.embeddings.create(
            model=embedding_deployment,
            input="This is a test text for embedding generation."
        )
        
        embedding = response.data[0].embedding
        print(f"✅ Embeddings API working! Generated embedding with {len(embedding)} dimensions")
        return True
        
    except Exception as e:
        print(f"❌ Embeddings API test failed: {str(e)}")
        return False

def test_documentation_generation():
    """Test the documentation generation LLM call"""
    try:
        print("\n🔧 Testing Documentation Generation...")
        
        # Import the call_llm function
        sys.path.append('utils')
        from call_llm import call_llm
        
        # Test a simple prompt
        test_prompt = "Explain what a REST API is in one sentence."
        print("   Testing call_llm function...")
        
        response = call_llm(test_prompt, use_cache=False)
        print(f"✅ Documentation generation working! Response: {response[:100]}...")
        return True
        
    except Exception as e:
        print(f"❌ Documentation generation test failed: {str(e)}")
        return False

def test_embeddings_wrapper():
    """Test the custom Azure OpenAI embeddings wrapper"""
    try:
        print("\n🔧 Testing Custom Embeddings Wrapper...")
        
        # Import the embedder
        sys.path.append('chatbot/utils')
        from azure_embeddings import AzureOpenAIEmbedder
        
        # Create embedder
        print("   Initializing AzureOpenAIEmbedder...")
        embedder = AzureOpenAIEmbedder()
        
        # Test single embedding
        print("   Testing single embedding...")
        test_text = "This is a test document for embedding."
        embedding = embedder.embed_text(test_text)
        
        print(f"✅ Custom embeddings wrapper working! Dimension: {len(embedding)}")
        return True
        
    except Exception as e:
        print(f"❌ Custom embeddings wrapper test failed: {str(e)}")
        return False

def print_configuration_help():
    """Print configuration help"""
    print("\n📋 Azure OpenAI Configuration Help:")
    print("=" * 50)
    print("Required Environment Variables:")
    print("1. AZURE_OPENAI_API_KEY - Your Azure OpenAI API key")
    print("2. AZURE_OPENAI_ENDPOINT - Your Azure OpenAI endpoint URL")
    print("3. AZURE_OPENAI_DEPLOYMENT_NAME - Your GPT model deployment name")
    print("4. AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME - Your embedding model deployment name")
    print("5. AZURE_OPENAI_API_VERSION - API version (default: 2024-02-15-preview)")
    print("\nExample .env file format:")
    print("AZURE_OPENAI_API_KEY=<paste-your-api-key-here>")
    print("AZURE_OPENAI_ENDPOINT=https://<your-resource-name>.openai.azure.com/")
    print("AZURE_OPENAI_DEPLOYMENT_NAME=<your-gpt-model-deployment>")
    print("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=<your-embedding-deployment>")
    print("AZURE_OPENAI_API_VERSION=2024-02-15-preview")
    print("\n⚠️  Replace all <placeholder> values with your actual Azure OpenAI configuration")

def main():
    """Main test function"""
    print("🚀 Azure OpenAI Setup Verification")
    print("=" * 40)
    
    # Check if .env file exists
    if os.path.exists('.env'):
        print("✅ Found .env file")
    else:
        print("⚠️  No .env file found - make sure environment variables are set")
    
    # Run tests
    tests = [
        ("Azure OpenAI Chat API", test_azure_openai_chat),
        ("Azure OpenAI Embeddings API", test_azure_openai_embeddings),
        ("Documentation Generation", test_documentation_generation),
        ("Custom Embeddings Wrapper", test_embeddings_wrapper)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with error: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n📊 Test Results Summary:")
    print("=" * 30)
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
        if result:
            passed += 1
    
    print(f"\nTotal: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("\n🎉 All tests passed! Your Azure OpenAI setup is ready.")
        print("You can now run the documentation generation with:")
        print("   python main.py --repo <your-repo-url>")
    else:
        print("\n⚠️  Some tests failed. Please check your configuration.")
        print_configuration_help()

if __name__ == "__main__":
    main() 
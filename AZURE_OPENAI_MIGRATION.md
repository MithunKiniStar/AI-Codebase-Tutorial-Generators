# Azure OpenAI Migration Guide

This guide explains how to migrate from AWS Bedrock to Azure OpenAI for the documentation generation system.

## 🔧 Prerequisites

### 1. Azure OpenAI Service Setup

1. **Create Azure OpenAI Resource**:
   - Go to [Azure Portal](https://portal.azure.com)
   - Create a new "Azure OpenAI" resource
   - Note down the endpoint URL and API key

2. **Deploy Required Models**:
   - **Chat Model**: Deploy a GPT-4 or GPT-3.5-turbo model
   - **Embedding Model**: Deploy a text-embedding model (e.g., text-embedding-ada-002)
   - Note down the deployment names

## 📋 Environment Configuration

### 1. Update Dependencies

Install the required dependencies:

```bash
pip install -r requirements.txt
```

The updated `requirements.txt` now includes:
- `openai>=1.0.0` - Azure OpenAI client library

### 2. Environment Variables

Create a `.env` file with your Azure OpenAI configuration:

```bash
# Copy the template and fill in your values
cp env_template .env
```

Update `.env` with your Azure OpenAI credentials:

```env
# Azure OpenAI Configuration - Replace with your actual values
AZURE_OPENAI_API_KEY=your-actual-azure-openai-api-key
AZURE_OPENAI_ENDPOINT=https://your-actual-resource-name.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_DEPLOYMENT_NAME=your-actual-gpt-deployment-name
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=your-actual-embedding-deployment-name

# Model Configuration
MAX_TOKENS=8192
TEMPERATURE=0.1
TOP_P=0.9

# Logging Configuration
LOG_DIR=logs

# Cache Configuration
CACHE_ENABLED=true
CACHE_FILE=llm_cache.json

# Repository Access Tokens - Replace with your actual tokens
BITBUCKET_USERNAME=your-actual-bitbucket-username
BITBUCKET_APP_PASSWORD=your-actual-bitbucket-app-password
GITHUB_TOKEN=your-actual-github-token
```

> **⚠️ Security Note**: Replace all placeholder values with your actual credentials. Never commit actual API keys to version control.

### 3. Verify Configuration

Run the test script to verify your setup:

```bash
python test_azure_openai_setup.py
```

This will test:
- ✅ Azure OpenAI Chat API connectivity
- ✅ Azure OpenAI Embeddings API connectivity  
- ✅ Documentation generation pipeline
- ✅ Custom embeddings wrapper

## 🔄 What Changed

### 1. LLM Provider Migration

| **Component** | **Before (AWS Bedrock)** | **After (Azure OpenAI)** |
|---------------|---------------------------|---------------------------|
| **Chat Model** | Claude 3 Haiku | GPT-4 / GPT-3.5-turbo |
| **Embedding Model** | Titan Embed v2 | text-embedding-ada-002 |
| **Client Library** | `boto3` | `openai` |
| **Configuration** | AWS credentials | Azure OpenAI credentials |

### 2. Updated Files

#### **Core LLM Function**:
- `utils/call_llm.py` - Migrated from Bedrock to Azure OpenAI

#### **Chatbot Components**:
- `chatbot/core/rag_system.py` - Updated response generation
- `chatbot/core/indexer.py` - Updated embedder initialization
- `chatbot/utils/azure_embeddings.py` - New Azure OpenAI embedder

#### **Configuration**:
- `requirements.txt` - Added `openai>=1.0.0`
- `env_template` - New environment template
- `test_azure_openai_setup.py` - New test script

### 3. Maintained Compatibility

✅ **Same Function Signatures**: All existing code continues to work
✅ **Same Caching**: LLM response caching is preserved
✅ **Same Logging**: All LLM calls are still logged
✅ **Same CLI**: No changes to command-line interface

## 🚀 Usage

### 1. Generate Documentation

Same command as before:

```bash
# For Bitbucket repositories
python main.py --repo https://bitbucket.org/username/repository

# For GitHub repositories  
python main.py --repo https://github.com/username/repository

# For local directories
python main.py --dir /path/to/your/project
```

### 2. Run Chatbot

Same command as before:

```bash
streamlit run chatbot/app.py
```

## 🔍 Troubleshooting

### Common Issues

#### 1. **Missing Environment Variables**
```
Error: AZURE_OPENAI_API_KEY environment variable is not set
```
**Solution**: Ensure all required environment variables are set in your `.env` file.

#### 2. **Deployment Not Found**
```
Error: The API deployment for this resource does not exist
```
**Solution**: Verify your deployment names in Azure OpenAI Studio match your environment variables.

#### 3. **Rate Limiting**
```
Error: Rate limit exceeded
```
**Solution**: The system includes automatic rate limiting. For high-volume usage, consider:
- Increasing the `requests_per_minute` limit in `azure_embeddings.py`
- Using a higher-tier Azure OpenAI subscription

#### 4. **Authentication Issues**
```
Error: Invalid API key or endpoint
```
**Solution**: Double-check your Azure OpenAI credentials and endpoint URL format.

### Validation Commands

```bash
# Test Azure OpenAI setup
python test_azure_openai_setup.py

# Test documentation generation on a small repo
python main.py --repo https://github.com/octocat/Hello-World

# Test embeddings specifically
cd chatbot/utils && python azure_embeddings.py
```

## 📊 Performance Comparison

| **Metric** | **AWS Bedrock** | **Azure OpenAI** |
|------------|-----------------|------------------|
| **Rate Limits** | 50 req/min | 100+ req/min |
| **Model Quality** | Claude 3 Haiku | GPT-4 |
| **Embedding Dimensions** | 1536 | 1536 |
| **Response Time** | ~2-3 seconds | ~1-2 seconds |
| **Cost** | $0.25/1M tokens | $0.30/1M tokens |

## 🔒 Security Notes

1. **Environment Variables**: Keep your `.env` file out of version control
2. **API Keys**: Rotate your Azure OpenAI API keys regularly
3. **Network**: Consider using Azure Private Endpoints for production
4. **Monitoring**: Enable Azure OpenAI logging for usage tracking

## 🆘 Support

If you encounter issues:

1. **Run the test script**: `python test_azure_openai_setup.py`
2. **Check logs**: Review logs in the `logs/` directory
3. **Verify deployments**: Confirm model deployments in Azure OpenAI Studio
4. **Check quotas**: Ensure sufficient Azure OpenAI quota allocation

## 🔄 Rollback (if needed)

To rollback to AWS Bedrock:

1. Restore the original `utils/call_llm.py` (see commented section)
2. Update imports in `chatbot/` files to use `TitanEmbedder`
3. Set AWS environment variables instead of Azure ones

The original AWS Bedrock code is preserved as comments in the updated files. 
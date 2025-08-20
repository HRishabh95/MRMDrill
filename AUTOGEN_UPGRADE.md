# AutoGen 0.7.2 Upgrade for MRM Drill

This document describes the upgrade to AutoGen 0.7.2 with Round-Robin orchestration and integrated web search capabilities using SERPER.

## 🚀 What's New

### AutoGen Round-Robin Orchestration
- **True Round-Robin**: Agents now take turns in a proper round-robin fashion instead of sequential manual orchestration
- **Dynamic Discussion**: More natural conversation flow between MRM Validator, Model Owner, and Auditor
- **Improved Fairness**: Each agent gets equal opportunity to participate in the discussion

### Web Search Integration
- **SERPER Integration**: Each agent can now search the web for current regulatory information
- **Real-time Citations**: Agents provide citations when referencing web search results
- **Up-to-date Information**: Access to current MRM guidelines, SR 11-7 updates, and industry best practices

## 🛠 Technical Architecture

### Key Components

1. **AutoGen Tools** (`app/services/autogen_tools.py`)
   - SERPER web search tool for AutoGen agents
   - Properly formatted search results with citations
   - Async-compatible implementation

2. **AutoGen Agents** (`app/services/autogen_agents.py`)
   - MRM Validator: Identifies compliance gaps and raises findings
   - Model Owner: Defends the model using model card information
   - Auditor: Provides objective final assessment
   - Each agent has web search capabilities

3. **AutoGen Simulation Engine** (`app/services/autogen_simulation.py`)
   - Round-Robin group chat orchestration
   - Real-time message streaming
   - Compatible with existing WebSocket infrastructure

4. **Configuration** (`app/core/autogen_config.py`)
   - LLM configuration mapping for AutoGen
   - Validation utilities
   - System message templates

## 📋 Installation & Setup

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment

Add to your `.env` file:

```env
# Required: LLM Provider Configuration
LLM_PROVIDER=azure_openai  # or 'openai' or 'ollama'

# For Azure OpenAI
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_DEPLOYMENT_NAME=gpt-4o-mini

# For OpenAI
OPENAI_API_KEY=your_key_here

# For Ollama (local)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# Optional: Web Search
SERPER_API_KEY=your_serper_api_key  # Get from https://serper.dev
```

### 3. Test the Integration

```bash
cd backend
python scripts/test_autogen_integration.py
```

## 🔄 API Changes

### WebSocket Endpoint Updates

The `/api/v1/simulate` WebSocket endpoint now includes:

```
ws://localhost:8000/api/v1/simulate?card_id=123&use_autogen=true
```

Parameters:
- `use_autogen`: Boolean (default: `true`) - Use AutoGen Round-Robin vs. sequential orchestration
- `card_id`: Model card ID to simulate
- `num_rounds`: Number of discussion rounds
- `client_id`: Optional client identifier

### REST Endpoint Updates

The `/api/v1/simulate/{card_id}` POST endpoint now includes:

```
POST /api/v1/simulate/123?use_autogen=true&num_rounds=3
```

## 🎯 Usage Examples

### Starting an AutoGen Simulation

```python
from app.services.autogen_simulation import autogen_simulation_engine
from app.models.model_card import ModelCard

# Create a model card
model_card = ModelCard(
    model_name="Credit Risk Model",
    model_type="Logistic Regression",
    owner="Risk Team",
    # ... other fields
)

# Start simulation
async for message in autogen_simulation_engine.start_simulation(
    card_id="test-123",
    model_card=model_card,
    num_rounds=3
):
    print(f"{message.role.value}: {message.content}")
```

### Using Web Search in Agents

Agents automatically have access to web search and will use it when they need current information:

```
MRM Validator: "Let me search for the latest SR 11-7 guidance on model validation..."
[Searches web automatically]
MRM Validator: "According to recent regulatory updates from the Fed..."
```

## 🔍 Benefits

### For Users
- **More Realistic Discussions**: Round-robin ensures balanced participation
- **Current Information**: Web search provides up-to-date regulatory guidance
- **Better Quality**: More informed agents make better assessments

### For Developers
- **Better Orchestration**: AutoGen handles complex conversation flow
- **Extensible**: Easy to add new agents or modify behavior
- **Maintainable**: Cleaner separation of concerns

## 🔧 Troubleshooting

### Common Issues

1. **AutoGen Import Errors**
   ```bash
   pip install autogen-agentchat==0.7.2
   ```

2. **LLM Configuration Issues**
   - Check your environment variables
   - Run the test script to validate configuration

3. **Web Search Not Working**
   - Verify SERPER_API_KEY is set
   - Check internet connectivity
   - Web search is optional - simulations work without it

### Debugging

Enable debug logging:

```python
import logging
logging.getLogger("app.services.autogen_simulation").setLevel(logging.DEBUG)
```

## 🚀 Migration Path

The system supports both orchestration methods:

1. **New Users**: Use AutoGen by default (`use_autogen=true`)
2. **Existing Users**: Can continue with sequential orchestration (`use_autogen=false`)
3. **Gradual Migration**: Test AutoGen alongside existing system

## 📈 Performance Considerations

- **Web Search**: Adds ~1-2 seconds per search request
- **AutoGen Overhead**: Minimal additional latency
- **Memory Usage**: Slightly higher due to agent instances

## 🔮 Future Enhancements

- **Custom Agent Roles**: Easy to add specialized agents
- **Advanced Orchestration**: Support for more complex conversation patterns
- **Analytics**: Detailed metrics on agent interactions
- **Tool Expansion**: Additional tools beyond web search

---

For questions or issues, please check the troubleshooting section or create an issue in the repository.

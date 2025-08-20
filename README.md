# MRM Drill - Model Risk Management Audit Simulator

A comprehensive full-stack application for simulating Model Risk Management (MRM) audits following SR 11-7 guidelines. Features AI-powered multi-agent simulations with real-time transcripts and automated report generation.

## 🎯 Overview

MRM Drill simulates the interaction between three key agents in an MRM audit:
- **🔍 MRM Validator**: Identifies compliance gaps and raises findings
- **👤 Model Owner**: Defends the model using information from the uploaded model card
- **⚖️ Auditor**: Provides objective scoring and remediation recommendations

## ✨ Features

### Backend (FastAPI)
- **Model Card Ingestion**: Upload YAML/JSON model cards with validation
- **Real-time Simulation**: WebSocket-based multi-agent conversations
- **Report Generation**: Automated markdown audit reports with Jinja2 templates
- **Multiple LLM Support**: Azure OpenAI, OpenAI, and Ollama integration
- **RESTful API**: Comprehensive API with automatic documentation

### Frontend (Next.js)
- **Modern UI**: Clean, responsive interface with Tailwind CSS
- **Drag & Drop Upload**: File upload with real-time validation
- **Live Transcript**: Real-time agent conversation viewer
- **Report Rendering**: Markdown report display with download capabilities
- **State Management**: Zustand for efficient state handling

## 🛠 Tech Stack

### Backend
- **Python 3.10+** with FastAPI
- **WebSocket** for real-time communication
- **Pydantic** for data validation
- **Jinja2** for report templating
- **PyYAML** for model card parsing
- **Multiple LLM Providers**: Azure OpenAI, OpenAI, Ollama

### Frontend
- **Next.js 14** with App Router
- **TypeScript** for type safety
- **Tailwind CSS** for styling
- **Zustand** for state management
- **React Markdown** for report rendering
- **React Dropzone** for file uploads

### Development
- **Docker** support for containerization
- **Pytest** for backend testing
- **ESLint** and **Prettier** for code quality
- **GitHub Actions** for CI/CD

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- (Optional) Ollama for local LLM
- (Optional) Azure OpenAI or OpenAI API key

### Backend Setup

1. **Clone and navigate to backend**:
   ```bash
   cd backend
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your LLM provider settings
   ```

4. **Start the server**:
   ```bash
   cd app
   python main.py
   ```

   The API will be available at `http://localhost:8000` with automatic docs at `/docs`.

### Frontend Setup

1. **Navigate to frontend**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Configure environment**:
   ```bash
   cp .env.local.example .env.local
   # Edit if needed (defaults should work for local development)
   ```

4. **Start the development server**:
   ```bash
   npm run dev
   ```

   The frontend will be available at `http://localhost:3000`.

### Testing the Setup

1. **Run the demo script**:
   ```bash
   cd backend/scripts
   python dev_demo.py
   ```

2. **Or use the web interface**:
   - Open `http://localhost:3000`
   - Upload a model card (YAML/JSON)
   - Run a simulation
   - View the generated report

## 📋 LLM Provider Configuration

### Ollama (Recommended for Development)
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model
ollama pull llama3.1:8b

# Configure in .env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

### Azure OpenAI
```bash
# Configure in .env
LLM_PROVIDER=azure_openai
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_DEPLOYMENT_NAME=gpt-4o-mini
```

### OpenAI
```bash
# Configure in .env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
```

## 📚 API Endpoints

### Model Card Management
- `POST /api/v1/ingest/model_card` - Upload model card file
- `POST /api/v1/ingest/model_card/json` - Upload JSON model card
- `GET /api/v1/ingest/cards` - List all model cards
- `GET /api/v1/ingest/cards/{card_id}` - Get specific model card

### Simulation
- `WS /api/v1/simulate` - Real-time WebSocket simulation
- `POST /api/v1/simulate/{card_id}` - Synchronous simulation
- `GET /api/v1/simulate/results/{simulation_id}` - Get simulation results

### Reports
- `GET /api/v1/report/{card_id}` - Generate/get audit report
- `GET /api/v1/report/{card_id}/download` - Download report as file
- `GET /api/v1/reports` - List available reports

### Health & Status
- `GET /api/v1/health` - Basic health check
- `GET /api/v1/health/detailed` - Detailed system status

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest app/tests/ -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 📦 Model Card Schema

Model cards should include these required fields:

```yaml
model_name: "Credit Risk Scorecard v2.1"
model_version: "2.1.0"
model_type: "credit_risk"  # credit_risk, market_risk, operational_risk, machine_learning, statistical
owner: "Jane Smith"
business_unit: "Consumer Banking"
description: "Logistic regression model for consumer credit risk assessment"
intended_use: "Automated credit decision support for consumer loans up to $50K"
methodology: "Logistic regression with regularization"
data_sources:
  - "Internal credit bureau data"
  - "Customer transaction history"

# Optional but recommended fields
assumptions:
  - "Historical relationships remain stable"
  - "Data quality maintained across time periods"

limitations:
  - "Limited to established customer segments"
  - "May not perform well during economic stress"

performance_metrics:
  AUC: 0.742
  KS_statistic: 0.385

regulatory_requirements:
  - "SR 11-7 Model Risk Management"
  - "CECL compliance"
```

## 🏗 Architecture

```mermaid
graph TB
    subgraph "Frontend (Next.js)"
        UI[Web Interface]
        Store[Zustand Store]
        API[API Client]
    end
    
    subgraph "Backend (FastAPI)"
        Router[API Router]
        WS[WebSocket Handler]
        LLM[LLM Service]
        Storage[Storage Service]
        Report[Report Generator]
    end
    
    subgraph "LLM Providers"
        Azure[Azure OpenAI]
        OpenAI[OpenAI]
        Ollama[Ollama]
    end
    
    UI --> Store
    Store --> API
    API --> Router
    API -.-> WS
    Router --> Storage
    WS --> LLM
    LLM --> Azure
    LLM --> OpenAI
    LLM --> Ollama
    Router --> Report
```

## 🔧 Development

### Project Structure
```
mrm-drill/
├── backend/
│   ├── app/
│   │   ├── api/endpoints/     # API route handlers
│   │   ├── core/             # Configuration
│   │   ├── models/           # Pydantic models
│   │   ├── services/         # Business logic
│   │   └── tests/            # Backend tests
│   ├── scripts/              # Utility scripts
│   └── requirements.txt
├── frontend/
│   ├── app/                  # Next.js app directory
│   ├── components/           # React components
│   ├── lib/                  # Utilities and stores
│   └── package.json
└── README.md
```

### Environment Variables
Key environment variables for configuration:

- `LLM_PROVIDER`: Choose your LLM provider (azure_openai, openai, ollama)
- `DEBUG`: Enable debug mode for development
- `API_PORT`: Backend API port (default: 8000)
- `CORS_ORIGINS`: Allowed frontend origins

### Adding New Features

1. **Backend**: Add endpoints in `app/api/endpoints/`
2. **Frontend**: Create components in `components/`
3. **Models**: Define data structures in `app/models/`
4. **Services**: Implement business logic in `app/services/`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔗 Links

- [SR 11-7 Guidance](https://www.federalreserve.gov/supervisionreg/srletters/sr1107.htm)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [Ollama](https://ollama.ai/)

## ❓ Support

For questions and support:
- Create an issue in the GitHub repository
- Check the API documentation at `/docs` when running the backend
- Review the demo script in `backend/scripts/dev_demo.py`

---

**MRM Drill** - Making Model Risk Management audits more accessible and educational through simulation.

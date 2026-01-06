# PS5 Games Recommender

A multi-agent recommendation system for PlayStation 5 games that uses vector embeddings and similarity search to provide personalized game recommendations.

## Architecture

The system consists of three specialized agents:

1. **PS5 API Agent**: Fetches user play history from PlayStation Network API
2. **Embedding Agent**: Generates vector embeddings using SentenceTransformers
3. **Recommendation Agent**: Performs cosine similarity search to find similar games

Agents communicate via an in-memory message bus, enabling modular and parallel processing.

## Features

- 🎮 Fetch and display PS5 game library from PSN API
- 🔍 Vector-based similarity search for game recommendations
- 🚫 Filters out games you've already played
- 🎨 Modern React UI with smooth animations
- 🐳 Docker-based deployment with Milvus vector database
- 🔄 Support for both Milvus and Pinecone vector stores

## Prerequisites

- Docker and Docker Compose
- PSN API Key (you'll need to provide this)
- Python 3.11+ (for local development)
- Node.js 18+ (for local frontend development)

## Quick Start

### 1. Clone and Setup

```bash
cd "PS5 Games Recommender"
```

### 2. Configure Environment

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` and add your PSN API key:

```
PSN_API_KEY=your_actual_psn_api_key_here
```

### 3. Start with Docker Compose

```bash
docker-compose up -d
```

This will start:
- Milvus vector database
- Backend API (FastAPI)
- Frontend (React)

### 4. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Milvus: localhost:19530

## Local Development

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Make sure Milvus is running (via docker-compose)
# Then start the backend
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Configuration

### Vector Store

The system supports both Milvus and Pinecone. By default, it uses Milvus (no API key required).

To use Pinecone, set in `.env`:

```
VECTOR_STORE_TYPE=pinecone
PINECONE_API_KEY=your_key
PINECONE_ENVIRONMENT=your_env
```

### PSN API

The PS5 agent is configured to work with standard PlayStation Network API endpoints. If your API uses different endpoints, you may need to adjust the code in `backend/app/agents/ps5_agent.py`.

The agent includes mock data for development/testing if the API is unavailable.

## API Endpoints

- `GET /api/health` - Health check
- `GET /api/user/profile` - Get user profile
- `GET /api/user/games` - Get user's games
- `POST /api/user/sync` - Sync data from PSN API
- `GET /api/games/{game_id}/recommendations` - Get recommendations for a game

## Project Structure

```
PS5 Games Recommender/
├── backend/
│   ├── app/
│   │   ├── agents/          # Multi-agent framework
│   │   ├── services/        # Message bus, vector store, embeddings
│   │   ├── api/             # FastAPI routes and models
│   │   └── main.py          # Application entry point
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API client
│   │   └── styles/          # CSS styles
│   └── package.json
├── docker-compose.yml
└── README.md
```

## How It Works

1. **Data Sync**: User triggers sync → PS5 agent fetches play history from PSN API
2. **Embedding Generation**: Game data is sent to embedding agent → Generates vector embeddings using SentenceTransformers
3. **Storage**: Embeddings are stored in Milvus vector database
4. **Recommendations**: User clicks a game → Recommendation agent performs cosine similarity search
5. **Filtering**: Results are filtered to exclude games the user has already played
6. **Display**: Recommendations are shown in the UI

## Troubleshooting

### Milvus Connection Issues

If Milvus fails to start, check the logs:

```bash
docker-compose logs milvus
```

Make sure ports 19530 and 9091 are not in use.

### PSN API Issues

If the PSN API is not working, the system will fall back to mock data for development. Check the backend logs for API errors.

### Frontend Not Connecting to Backend

Ensure the backend is running on port 8000 and check CORS settings in `backend/app/main.py`.

## Notes

- The PSN API endpoints in the code are placeholders based on standard API patterns. You may need to adjust them based on actual PSN API documentation.
- The embedding model (`all-MiniLM-L6-v2`) is lightweight and fast. For better quality, you can use larger models, but they will be slower.
- Milvus is included in docker-compose for easy local development. For production, consider using a managed Milvus instance or Pinecone.

## License

MIT


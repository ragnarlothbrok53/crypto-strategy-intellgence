# Crypto Strategy Intelligence Platform

## Project Overview

This project is a sophisticated platform designed for developing, testing, and deploying crypto trading strategies. It integrates various components, including a backend API, a frontend user interface, a Model Context Protocol (MCP) server, and a Small Language Model (SLM) agent, all orchestrated via Docker Compose. The platform emphasizes data-driven decision-making, leveraging both traditional databases and vector stores for comprehensive market analysis.

## Key Features

*   **End-to-End Strategy Development:** Supports the full lifecycle of crypto strategy development, from data ingestion and analysis to backtesting and deployment.
*   **Modular Architecture:** Composed of loosely coupled services (backend, frontend, MCP, SLM agent, LLM) for scalability and maintainability.
*   **Advanced Data Management:** Utilizes PostgreSQL for structured data and Chroma DB for vector embeddings, enabling efficient storage and retrieval of diverse data types.
*   **Integrated Language Models:** Incorporates Small Language Models (SLMs) via Ollama or LMDeploy for advanced natural language processing capabilities, potentially for market sentiment analysis or news interpretation.
*   **Containerized Deployment:** Leverages Docker and Docker Compose for streamlined setup, deployment, and environment consistency.
*   **Real-time Data Processing:** Designed to handle and process real-time market data for timely strategy adjustments.

## Technical Stack

*   **Backend:** Python (FastAPI likely, given the `backend` service and `mcp` structure)
*   **Frontend:** (Likely a modern JavaScript framework, given the `frontend` service)
*   **Database:** PostgreSQL
*   **Vector Database:** Chroma DB
*   **Language Models:** Ollama (Llama) or LMDeploy (Qwen2.5)
*   **Containerization:** Docker, Docker Compose
*   **Web Server:** Nginx (as a gateway)

## Getting Started

To set up and run the Crypto Strategy Intelligence Platform, follow these steps:

### Prerequisites

*   Docker and Docker Compose

### Installation and Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/ragnarlothbrok53/crypto-strategy-intellgence.git
    cd crypto-strategy-intellgence
    ```
2.  **Configure environment variables:**
    Create `.env` files in the `backend` and `frontend` directories based on provided examples or documentation (if available).
3.  **Start the services:**
    ```bash
    docker-compose up --build
    ```
    This command will build and start all the necessary services, including the database, backend, frontend, LLM, and MCP components.

## Architecture

The platform's architecture is designed for high availability and scalability:

*   **`db`:** PostgreSQL database for persistent storage.
*   **`backend`:** Core application logic, interacting with the database and potentially external APIs.
*   **`llm-llama` / `llm-lmdeploy`:** Provides local LLM inference capabilities.
*   **`frontend`:** User interface for interacting with the platform.
*   **`mcp-server`:** Model Context Protocol server for managing model interactions.
*   **`slm-agent`:** Small Language Model agent for specific AI tasks.
*   **`gateway`:** Nginx reverse proxy for routing traffic to different services.

## Contributing

Contributions are welcome! Please refer to the `CONTRIBUTING.md` (if available) for guidelines.

## License

This project is licensed under the [License Name] - see the `LICENSE` file for details.

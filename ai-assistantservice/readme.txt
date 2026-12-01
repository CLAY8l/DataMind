ai_service/
│
├── app/
│   │
│   ├── agents/
│   │   ├── dataset_agent.py
│   │   └── state.py
│   │
│   ├── prompts/
│   │   ├── dataset_prompts.py
│   │   ├── column_prompts.py
│   │   └── kpi_prompts.py
│   │
│   ├── tools/
│   │   ├── dataset_loader.py
│   │   ├── dataset_profiler.py
│   │   ├── column_selector.py
│   │   └── kpi_analyzer.py
│   │
│   ├── orchestration/
│   │   ├── graph.py
│   │   └── nodes.py
│   │
│   ├── llm/
│   │   └── ollama_client.py
│   │
│   ├── schemas/
│   │   ├── dataset.py
│   │   ├── column.py
│   │   ├── kpi.py
│   │   └── chat.py
│   │
│   ├── api/
│   │   └── routes/
│   │       ├── dataset.py
│   │       ├── analysis.py
│   │       └── chat.py
│   │
│   ├── main.py
│   └── config.py
│
├── tests/
│   ├── test_dataset_profiler.py
│   ├── test_column_selector.py
│   ├── test_kpi_analyzer.py
│   └── test_agent.py
│
├── data/
│   └── .gitkeep
│
├── requirements.txt
├── Dockerfile
├── .env
├── .env.example
├── .gitignore
└── README.md


===  Responsibilities of each folder  ====
    Folder	                    Responsibility
    agents/     	    Defines the AI agent and its state
    prompts/	        Stores instructions sent to Ollama
    tools/	            Python functions the agent uses
    orchestration/      LangGraph workflow and nodes
    llm/	            Ollama connection and model configuration
    schemas/	        Pydantic models and structured outputs
    api/	            FastAPI endpoints
    tests/	            Automated tests
    data/	            Temporary uploaded datasets


pip install pydantic-settings python-dotenv #   These packages allow Python to read and validate environment variables.



Understand what dataset_agent.py does
Its responsibilities are:
- Receive a dataset and a user request.
- Initialize the agent's state.
- Invoke the LangGraph workflow.
- Return the analysis results.


One future improvement: 
sample values may contain personal information. Before sending profiles to Ollama, 
we'll add controls to avoid exposing sensitive data unnecessarily.


Next milestone: FastAPI integration
1. Connect DatasetAgent to build_graph().
2. Create a dataset analysis API endpoint.
3. Allow users to upload a dataset.
4. Execute the LangGraph workflow through the API.
5. Return structured JSON results.

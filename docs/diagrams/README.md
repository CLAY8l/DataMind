# DataMind - UML Diagrams

UML documentation for **DataMind - Distributed AI-Powered Data Analysis and Intelligence Platform**, written in [PlantUML](https://plantuml.com/).

| File | Diagram | Purpose |
|------|---------|---------|
| `01-use-case-diagram.puml` | Use Case | Who uses the platform and what they can do. |
| `02-component-diagram.puml` | Component | Services, infrastructure and how they communicate. |
| `03-deployment-diagram.puml` | Deployment | Where each component runs today (ports, containers, separate processes). |
| `04-sequence-dataset-processing.puml` | Sequence | Chronological dataset workflow from login to BI results. |
| `05-activity-dataset-workflow.puml` | Activity | Control flow of the dataset workflow, with decisions. |

## What each diagram represents

**1. Use Case.** Two actors: the *Data Analyst* (authentication, upload, analysis, conversations, ETL status, dashboard, KPI/trend visualization, reports) and the *Administrator* (user account and session management). `<<include>>` marks mandatory sub-behaviour (for example, analysis includes profiling, column selection and KPI recommendations); `<<extend>>` marks optional behaviour (for example, exporting a report).

**2. Component.** Frontend, Auth, AI Assistant, ETL and BI services, plus PostgreSQL, RabbitMQ, Silo / MinIO and Ollama. Solid arrows are synchronous calls (REST, SQL, S3 API, HTTP). Dashed arrows marked `<<async>>` are AMQP messaging: the AI Assistant publishes `dataset.prepared` to the `datamind.events` exchange and RabbitMQ delivers it to the ETL queue. The retry queue and dead-letter queue are shown in a note. Delivery is at-least-once; the diagrams make no exactly-once claim.

**3. Deployment.** Groups components by the *current* arrangement:
- **Docker Compose:** PostgreSQL (5432, internal), RabbitMQ (5672, 15672), Silo / MinIO (9000, 9001), Auth (8001), ETL (8003).
- **Run separately:** Frontend (5173), AI Assistant (8000), BI (8002), Ollama (11434).

**4. Sequence.** Authentication, upload, AI analysis, prepared CSV storage, event publication, ETL delivery and processing (Bronze, Silver, Gold), Gold registration with BI, status polling and BI result retrieval. The asynchronous handoff is the `dataset.prepared` message: the upload request does not wait for ETL.

**5. Activity.** Swimlanes for Data Analyst / Frontend, AI Assistant, ETL Service and BI Service. Decision nodes cover unsupported file formats and rejected records (quarantine).

## Notes on accuracy

- The LLM (Ollama, `qwen3.5:4b`) assists interpretation. Profiling, KPI calculation and transformations are deterministic Python (Pandas / NumPy).
- DataMind is a descriptive analytics platform, not a predictive ML platform.
- Some interaction details (for example, exactly when dataset metadata is written to PostgreSQL, or how the frontend polls ETL status) are modelled at a reasonable level of abstraction. Adjust them to match your code if needed.

## Preview in VS Code

1. Install the **PlantUML** extension (publisher: jebbs).
2. Install **Java** (JRE 11 or newer). Graphviz is recommended for the component and deployment diagrams (the extension can also use the PlantUML server for rendering).
3. Open a `.puml` file and press `Alt+D` (Windows/Linux) or `Option+D` (macOS), or run **PlantUML: Preview Current Diagram** from the Command Palette (`Ctrl+Shift+P`).

## Export as PNG and SVG

**From VS Code:** Command Palette, then **PlantUML: Export Current Diagram** (or **Export Workspace Diagrams**), and choose `png` or `svg`.

**From the command line** (with `plantuml.jar` or the `plantuml` command):

```bash
cd DataMind/docs/diagrams
plantuml -tsvg *.puml     # SVG (vector, best quality)
plantuml -tpng -Sdpi=200 *.puml   # PNG at higher resolution
```

Output files are created next to the sources, named after the `@startuml` identifier (for example `01-use-case-diagram.svg`).

## Include in an academic report

- **Prefer SVG** where the format allows (LaTeX via `svg` package or Inkscape conversion, Word and Google Docs accept SVG). Otherwise use PNG at 200-300 DPI.
- **Word / Google Docs:** Insert > Picture, then add a caption such as "Figure 3. DataMind deployment diagram".
- **LaTeX:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=\linewidth]{docs/diagrams/02-component-diagram.png}
  \caption{DataMind component diagram}
  \label{fig:component}
\end{figure}
```

- Refer to each figure in the text, and briefly explain the notation (actors, `<<include>>`, solid vs. dashed arrows).
- The sequence diagram can be wide; place it on a landscape page or scale it to the text width.
- Keep the `.puml` sources in version control so figures can be regenerated after architecture changes.

# DataStudio – Project Tech Details

## 1. Project Overview

Build a complete, locally hosted AI-powered data analytics platform named **DataStudio**.

DataStudio allows users to interact with their PostgreSQL database using natural language. Users should be able to ask questions about their database, retrieve records, analyze data, perform complex queries involving multiple tables, and visualize results without writing SQL manually.

The application will use an Agentic AI architecture powered by **Google ADK (Agent Development Kit)** and a locally hosted **Gemma 4 LLM running through Ollama**.

The AI agent must understand the user's question, inspect the database schema when necessary, dynamically generate SQL queries, execute them against PostgreSQL, analyze the results, and return structured responses to the frontend.

The application must run entirely on the local machine. Do not depend on paid cloud AI APIs or external hosted databases.

## 2. Application Architecture

Create two separate applications within a single project repository.

### Application 1: Frontend – DataStudio Web

**Technology Stack:**
- Next.js (latest stable version)
- TypeScript
- Tailwind CSS
- shadcn/ui
- Lucide Icons
- Recharts for data visualization
- React Query / TanStack Query for API state management
- Axios or Fetch API

The frontend should provide a modern, responsive, professional analytics interface.

### Application 2: Backend – DataStudio API

**Technology Stack:**
- Python 3.12+
- FastAPI
- Google ADK (Agent Development Kit)
- Ollama
- Gemma 4 local LLM
- PostgreSQL
- SQLAlchemy
- Pydantic
- PostgreSQL async driver (asyncpg)
- JWT authentication
- Alembic for database migrations

The backend will expose REST APIs for authentication, chat management, AI interactions, database metadata, and query execution.

Use Google ADK to build an agentic AI system. Configure the local Ollama model using a compatible ADK model integration or custom adapter. Do not silently fall back to cloud-based models.

## 3. Suggested Project Structure

```text
DataStudio/
│
├── frontend/
│   ├── app/
│   │   ├── (auth)/
│   │   │   ├── login/
│   │   │   └── signup/
│   │   ├── (dashboard)/
│   │   │   ├── dashboard/
│   │   │   ├── chat/
│   │   │   ├── history/
│   │   │   └── settings/
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/
│   ├── hooks/
│   ├── services/
│   ├── lib/
│   ├── types/
│   └── public/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── auth.py
│   │   │   │   ├── chat.py
│   │   │   │   ├── database.py
│   │   │   │   ├── query.py
│   │   │   │   └── dashboard.py
│   │   ├── agents/
│   │   │   ├── data_agent.py
│   │   │   ├── schema_agent.py
│   │   │   ├── query_agent.py
│   │   │   ├── visualization_agent.py
│   │   │   └── agent_tools.py
│   │   ├── database/
│   │   │   ├── connection.py
│   │   │   ├── models.py
│   │   │   ├── schema_inspector.py
│   │   │   └── query_executor.py
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── core/
│   │   └── utils/
│   ├── alembic/
│   ├── requirements.txt
│   └── .env.example
│
├── docker-compose.yml
├── README.md
└── .gitignore
```

You can improve this structure when needed, but maintain clear separation of responsibilities.

## 4. AI Agent Architecture

This is the most important part of the application.

Build an intelligent database assistant using Google ADK.

The agent must dynamically understand user questions and decide which database operations are required.

### Agent workflow

Implement an orchestrated agent workflow with the following responsibilities:

**1. Main Orchestrator Agent**

- Understand the user's natural language question.
- Identify the user's intent.
- Determine whether the question requires database access.
- Decide which specialized agent or tool should be called.
- Maintain conversation context.
- Handle follow-up questions using previous query context.
- Return a structured response to the frontend.

**2. Database Schema Agent**

- Inspect PostgreSQL database metadata.
- Retrieve available tables and views.
- Retrieve column names and data types.
- Identify primary keys and foreign keys.
- Understand relationships between tables.
- Identify relevant tables for a given question.
- Provide schema context to the query generation agent.

Do not load the entire database contents into the LLM context. Use schema metadata and targeted data sampling when necessary.

**3. SQL Query Generation Agent**

This agent is responsible for generating SQL dynamically.

It must:

- Convert natural language questions into PostgreSQL SQL.
- Identify relevant tables and columns.
- Dynamically determine JOIN operations.
- Support INNER JOIN, LEFT JOIN, RIGHT JOIN and other appropriate joins.
- Handle GROUP BY, ORDER BY, HAVING and aggregate functions.
- Support filtering, sorting, pagination and date ranges.
- Support subqueries and CTEs when required.
- Handle complex queries involving multiple related tables.
- Use conversation history to understand follow-up questions.
- Return the generated SQL for transparency.

Example user questions:

- Show all records from the customers table.
- Give me the first 100 employees.
- How many orders are available?
- Show total sales by month.
- Find the top 10 customers by total purchase amount.
- Show customer names along with their orders and payment details.
- Compare monthly revenue for the last two years.
- Find customers who have placed more than five orders.
- Show products that have never been ordered.
- Which region generated the highest revenue?

The agent must understand the schema and dynamically generate the correct SQL rather than relying on predefined query templates.

**4. SQL Execution Agent**

- Execute the generated SQL against PostgreSQL.
- Return column metadata and query results.
- Handle database errors.
- Support large datasets through pagination.
- Apply configurable query execution timeouts.
- Return execution duration and row counts.
- Never expose database credentials or internal errors to users.

**5. Visualization Agent**

Analyze the user's request and returned dataset to determine the most appropriate presentation format.

Possible output types:

- Normal data table.
- Bar chart.
- Horizontal bar chart.
- Line chart.
- Pie chart.
- Donut chart.
- Area chart.
- Scatter chart.
- KPI cards.
- Summary or textual response.

The agent must select the visualization dynamically.

Examples:

User: "Show all customer records."

Response: Display a paginated data table.

User: "Show total revenue by month."

Response: Display a bar or line chart.

User: "Show the percentage of orders by status."

Response: Display a pie or donut chart.

User: "How many customers are there?"

Response: Display a KPI card with the count.

User: "Compare revenue by region."

Response: Display a suitable comparison chart.

User: "Give me the top 10 customers by revenue."

Response: Display a table or horizontal bar chart depending on the user's request.

Always respect explicit visualization requests. If the user asks for a pie chart, generate a pie chart when the returned data supports it.

## 5. Dynamic SQL Generation – Important Requirements

The system must generate SQL based on actual database schema information.

Implement a reliable SQL generation and validation pipeline.

Expected workflow:

1. Receive the user's question.
2. Retrieve relevant schema metadata.
3. Identify relevant tables and relationships.
4. Generate PostgreSQL SQL.
5. Validate the generated SQL.
6. Execute the query.
7. Retrieve the results.
8. Analyze the result.
9. Determine the response format.
10. Return the response to the frontend.

### SQL Security

Database access must be strictly read-only for AI-generated queries.

Implement the following security measures:

- Use a dedicated PostgreSQL read-only database account.
- Allow SELECT statements only.
- Reject INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE and other write operations.
- Reject multiple SQL statements.
- Validate queries using a proper SQL parser, not just regular expressions.
- Enforce table and schema access permissions.
- Prevent unauthorized system catalog access.
- Apply configurable maximum row limits.
- Apply query timeouts.
- Use parameterized queries for user-supplied filter values.
- Protect against SQL injection.
- Never allow the LLM to execute arbitrary database commands.
- Require query validation before execution.

Display the generated SQL in an expandable section so users can understand how the answer was produced.

## 6. Database Integration

Connect the backend to my existing local PostgreSQL database.

Use environment variables for configuration.

Example:

```env
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=your_database
DATABASE_USER=your_readonly_user
DATABASE_PASSWORD=your_password

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gemma4

JWT_SECRET_KEY=change_this_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Do not hardcode credentials.

### Database Schema Discovery

Implement automatic database schema discovery.

The application should be able to:

- List available databases where permitted.
- List schemas.
- List tables and views.
- Read table columns.
- Read data types.
- Identify primary and foreign keys.
- Identify table relationships.
- Retrieve sample records when needed.
- Cache schema metadata.
- Refresh schema metadata when the database structure changes.

Create a database explorer screen in the frontend where users can browse schemas, tables, and columns.

## 7. User Authentication and Authorization

Implement complete authentication functionality.

### Signup

- User registration.
- Name.
- Email.
- Password.
- Confirm password.
- Email uniqueness validation.
- Secure password hashing using Argon2 or bcrypt.
- Store user information in the application database.

### Login

- Email and password authentication.
- JWT access token.
- Secure refresh-token mechanism.
- Logout.
- Session expiration handling.
- Protected frontend routes.
- Protected backend APIs.

### User isolation

Every user must have their own:

- Chat sessions.
- Chat messages.
- Chat history.
- Saved conversations.
- User settings.

Users must never be able to access another user's chat history or conversation data.

Use user IDs to associate all chat records with the authenticated user.

## 8. Chat Management and Conversation History

Create a ChatGPT-like conversational experience.

Features:

- Start a new chat.
- Automatically generate chat titles.
- Save every conversation.
- Save user messages.
- Save AI responses.
- Save generated SQL.
- Save query metadata.
- Save visualization configuration.
- Continue previous conversations.
- Rename conversations.
- Delete conversations.
- Search chat history.
- Display recent conversations in the sidebar.

When a user opens an existing conversation, load the complete conversation history.

The AI agent should understand conversational context.

Example:

User: Show total sales by region.

AI: Displays regional sales.

User: Show only the top five regions.

AI: Understands that the user is referring to the previous regional sales query and modifies the query accordingly.

User: Now show it as a pie chart.

AI: Reuses the previous result or executes an updated query if necessary, then displays a pie chart.

Persist conversation context so it remains available after logging out and logging back in.

## 9. Frontend UI/UX Design

Create a modern interface inspired by ChatGPT, Claude, and professional analytics platforms.

Use a clean, minimal, premium design.

### Main Dashboard Layout

**Left Sidebar**

- DataStudio logo.
- New Chat button.
- Recent conversations.
- Chat history.
- Database Explorer.
- Dashboard.
- Settings.
- User profile.
- Logout.

**Main Content Area**

- Welcome screen for new users.
- Chat interface.
- Message history.
- AI response cards.
- Data tables.
- Interactive charts.
- SQL query viewer.
- Query execution information.

**Chat Input**

- Large message input area.
- Send button.
- Enter to send.
- Shift + Enter for a new line.
- Loading indicator.
- Stop generation button when supported.
- Suggested questions.

### Design Expectations

- Responsive design.
- Dark and light themes.
- Sidebar expand/collapse.
- Professional typography.
- Smooth transitions.
- Loading skeletons.
- Error messages.
- Empty states.
- Toast notifications.
- Clean data tables.
- Interactive chart tooltips.
- Copy SQL functionality.
- Download results as CSV.

The application must look like a production-quality analytics tool, not a basic chatbot demo.

## 10. Dynamic AI Response Format

The backend should return a standardized structured response.

Example:

```json
{
  "conversation_id": "uuid",
  "message_id": "uuid",
  "response_type": "chart",
  "message": "Here is the monthly revenue breakdown.",
  "sql": "SELECT ...",
  "data": {
    "columns": ["month", "revenue"],
    "rows": [
      ["January", 12000],
      ["February", 18000],
      ["March", 22000]
    ]
  },
  "visualization": {
    "type": "bar",
    "x_axis": "month",
    "y_axis": "revenue",
    "title": "Monthly Revenue"
  },
  "metadata": {
    "row_count": 3,
    "execution_time_ms": 120
  }
}
```

Define proper Pydantic models for all response types.

Supported response types:

- text
- table
- chart
- metric
- mixed

The frontend must dynamically render the response based on `response_type`.

A single AI response may contain a textual explanation along with a table or chart.

Do not force every response into a chart or table.

## 11. Backend API Endpoints

Implement REST APIs with proper validation and documentation.

Suggested endpoints:

### Authentication

```text
POST /api/auth/signup
POST /api/auth/login
POST /api/auth/refresh
POST /api/auth/logout
GET  /api/auth/me
```

### Chat

```text
POST   /api/chat
GET    /api/chat
GET    /api/chat/{conversation_id}
PATCH  /api/chat/{conversation_id}
DELETE /api/chat/{conversation_id}
POST   /api/chat/{conversation_id}/messages
```

### Database

```text
GET  /api/database/schemas
GET  /api/database/tables
GET  /api/database/tables/{table_name}/columns
GET  /api/database/tables/{table_name}/sample
POST /api/database/refresh-schema
```

### Query

```text
POST /api/query/generate
POST /api/query/execute
GET  /api/query/{query_id}
```

### Dashboard

```text
GET /api/dashboard/summary
GET /api/dashboard/recent-activity
```

Use streaming responses (SSE) for long-running agent interactions where practical.

Provide proper error handling, logging, and API documentation through FastAPI Swagger UI.

## 12. Database Design for DataStudio

Create a separate application schema or database for DataStudio's own data.

Do not modify the existing business database.

Suggested application tables:

### users
- id
- name
- email
- password_hash
- is_active
- created_at
- updated_at

### conversations
- id
- user_id
- title
- created_at
- updated_at

### messages
- id
- conversation_id
- user_id
- role
- content
- response_type
- generated_sql
- visualization_config
- query_metadata
- created_at

### query_logs
- id
- user_id
- conversation_id
- generated_sql
- execution_status
- execution_time_ms
- row_count
- error_message
- created_at

Add appropriate foreign keys, indexes, timestamps, and cascade rules.

Ensure that all application data is isolated by user.

## 13. Ollama and Gemma 4 Integration

Use the existing local Ollama installation.

The application must communicate with Ollama through its local API.

Default endpoint:

```text
http://localhost:11434
```

Use Gemma 4 as the primary LLM.

Important requirements:

- No OpenAI API dependency.
- No Gemini cloud API dependency.
- No external hosted LLM.
- All AI inference should happen locally.
- Configure model name through environment variables.
- Support model configuration changes without modifying application code.
- Handle Ollama unavailable errors.
- Provide clear model connection status in the UI.

Integrate Gemma 4 with Google ADK using a supported local model integration or a custom adapter if required. Verify compatibility with the installed ADK version rather than assuming every Ollama model is directly supported.

## 14. Agentic AI Capabilities

Do not implement this as a simple prompt-to-SQL chatbot.

Build a proper agentic workflow using Google ADK.

The agent should be capable of:

- Planning database operations.
- Selecting relevant tools dynamically.
- Inspecting schema when needed.
- Understanding relationships between tables.
- Generating and validating SQL.
- Executing queries.
- Recovering from SQL errors.
- Correcting failed SQL queries within configured retry limits.
- Analyzing query results.
- Selecting appropriate visualizations.
- Maintaining conversation context.

Use ADK tools for database operations.

Suggested tools:

```text
get_database_schemas()
get_tables(schema_name)
get_table_schema(table_name)
get_table_relationships(table_name)
get_sample_records(table_name, limit)
execute_readonly_sql(sql)
get_query_metadata(query_id)
```

The LLM should decide which tools to call based on the user's question.

Use bounded retries and execution limits to avoid infinite agent loops.

Do not allow the LLM to bypass the SQL validation layer.

## 15. Error Handling and Observability

Implement:

- Centralized logging.
- Request IDs.
- Agent execution logs.
- SQL execution logs.
- Query execution duration.
- LLM response duration.
- Database connection monitoring.
- Ollama health checks.
- Friendly frontend error messages.

Show useful error messages when:

- Ollama is unavailable.
- PostgreSQL is unavailable.
- SQL generation fails.
- SQL validation fails.
- A query returns no records.
- A query exceeds the configured execution timeout.
- The agent cannot identify the requested information.

Never expose stack traces, passwords, tokens, or internal secrets to the frontend.

## 16. Local Development and Deployment

Everything must run locally.

Provide:

- Separate frontend and backend startup instructions.
- Environment configuration examples.
- PostgreSQL connection configuration.
- Ollama configuration.
- Database migrations.
- Docker Compose where appropriate.
- README documentation.

The existing PostgreSQL and Ollama installations should be reusable without requiring them to run inside Docker.

Provide scripts or instructions to start both applications easily.

Suggested local URLs:

```text
Frontend: http://localhost:3000
Backend:  http://localhost:8000
Swagger:  http://localhost:8000/docs
Ollama:   http://localhost:11434
```

## 17. Development Phases

Develop the project in the following order.

### Phase 1 – Project Foundation
- Create frontend and backend projects.
- Configure PostgreSQL.
- Configure Ollama.
- Configure Google ADK.
- Establish frontend/backend communication.
- Create project documentation.

### Phase 2 – Authentication
- Signup.
- Login.
- JWT authentication.
- Protected routes.
- User management.

### Phase 3 – Database Integration
- PostgreSQL connection.
- Schema discovery.
- Table and column metadata.
- Relationship discovery.
- Database explorer UI.

### Phase 4 – Agentic AI
- Implement Google ADK agent.
- Configure Gemma 4.
- Implement schema agent.
- Implement SQL generation agent.
- Implement query validation.
- Implement read-only query execution.
- Implement error recovery.

### Phase 5 – Chat Application
- Chat interface.
- Conversation management.
- Message persistence.
- Chat history.
- Context-aware follow-up questions.

### Phase 6 – Data Visualization
- Dynamic table rendering.
- Dynamic chart rendering.
- Bar, line, pie, donut, area and scatter charts.
- KPI cards.
- CSV export.
- SQL viewer.

### Phase 7 – Testing and Optimization
- Authentication testing.
- SQL security testing.
- Multi-table query testing.
- Complex natural language testing.
- Conversation context testing.
- Chart rendering testing.
- Performance testing.
- Error handling.

## 18. Acceptance Criteria

The project will be considered complete when the following scenarios work successfully:

1. A new user can sign up and log in.
2. An authenticated user can access the DataStudio dashboard.
3. The backend can connect to the existing PostgreSQL database.
4. The application can discover schemas, tables, columns and relationships.
5. A user can ask for all records from a particular table.
6. A user can ask for selected columns or filtered records.
7. A user can ask questions involving multiple tables and complex JOINs.
8. The AI dynamically generates SQL based on the database schema.
9. Generated SQL passes validation before execution.
10. Only permitted read-only queries can execute.
11. Query results are displayed in a structured data table.
12. The AI can generate bar, line, pie and other supported charts.
13. The AI can return simple textual answers and KPI metrics.
14. Users can ask follow-up questions using previous conversation context.
15. Each user's chat history is persisted independently.
16. Users can reopen previous conversations.
17. Generated SQL can be inspected and copied.
18. Results can be exported to CSV.
19. The application works without external AI APIs.
20. Both applications run successfully on the local machine.

## 19. Instructions for Antigravity

Act as a senior software architect, full-stack developer, Python AI engineer, and UI/UX designer.

Build DataStudio as a complete, working, maintainable application.

Important development instructions:

- First analyze the complete requirements.
- Establish the architecture before implementing features.
- Create both applications with clear separation of responsibilities.
- Use modular, reusable components.
- Follow clean code and SOLID principles where appropriate.
- Use proper typing in TypeScript and Python.
- Implement real backend functionality, not mock APIs.
- Do not use hardcoded sample data as the actual database response.
- Do not create fake AI responses.
- Do not replace Google ADK with a simple direct LLM call for the agent workflow.
- Do not use static SQL queries for natural language questions.
- Generate queries dynamically using database schema information.
- Implement proper SQL validation and read-only database permissions.
- Persist all user conversations in PostgreSQL.
- Maintain user-level data isolation.
- Do not leave core features as TODOs or placeholders.
- Handle all API errors gracefully.
- Write meaningful README documentation.

Before starting implementation, create an architecture document describing the components, agent workflow, database design, and communication between the two applications.

Then implement the application phase by phase.

After each phase:
1. Run the application.
2. Test implemented functionality.
3. Fix errors before proceeding.
4. Update project documentation.

Prioritize a fully functional end-to-end application over adding unnecessary features.

**Final Goal:** DataStudio should function as a locally hosted AI-powered database analyst where users can communicate with their PostgreSQL database in natural language and receive intelligent answers, SQL queries, data tables, and interactive visualizations through a modern web interface.

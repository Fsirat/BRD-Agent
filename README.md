# DOE System

A **Directive → Observation → Experiment** loop system for converting human intent into reliable, repeatable outputs.

## Architecture

This system uses a 3-layer architecture:

### Layer 1: Directive (What needs to be done)
- SOP-style instructions in `directives/`
- Define goals, inputs, tools, outputs, and edge cases
- Written in plain language

### Layer 2: Orchestration (Decision-making)
- AI agent interprets directives and routes execution
- Handles errors, ambiguity, and clarification
- Updates directives with learnings

### Layer 3: Execution (Doing the work)
- Deterministic Python scripts in `execution/`
- Handle APIs, data processing, file operations
- Fast, testable, and repeatable

## Directory Structure

```
.
├── directives/          # Markdown SOPs
├── execution/           # Python scripts
├── .tmp/               # Temporary files (disposable)
├── .env                # Environment variables (not in version control)
├── credentials.json    # OAuth credentials (not in version control)
└── token.json         # OAuth token (not in version control)
```

## Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd demo-gmail
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

3. **Install Python dependencies**
   ```bash
   pip install -r execution/requirements.txt
   ```

4. **Add OAuth credentials** (if using Google APIs)
   - Place `credentials.json` in the root directory
   - Token will be generated on first run

## Usage

1. **Read the directive** for the task you want to perform in `directives/`
2. **Run the corresponding script** in `execution/`
3. **Check outputs** (typically in cloud services like Google Sheets, Docs, etc.)

## Operating Principles

### 1. Check for existing tools
Before creating new scripts, review `execution/` for suitable tools.

### 2. Self-anneal on failure
- Read error messages and stack traces
- Fix the root issue and test again
- Update directives with learnings

### 3. Improve directives continuously
Directives are living documents. Update them when you discover:
- Constraints
- Better approaches
- Recurring issues

## Self-Annealing Loop

When something breaks:
1. Fix it
2. Improve the tool
3. Test again
4. Update the directive
5. Continue with a stronger system

## Key Principles

- **Deliverables** live in cloud services (Google Sheets, Docs, etc.)
- **Intermediates** in `.tmp/` are disposable
- **Execution scripts** are deterministic and repeatable
- **Directives** capture knowledge and improve over time

---

For more details, see [Agent.md](Agent.md)

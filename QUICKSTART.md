# Quick Start Guide

Get your local RAG system up and running in minutes!

## Prerequisites Check

Before starting, verify you have:

- [ ] PostgreSQL 18 installed and running
- [ ] Ollama installed with models:
  - `qwen3:0.6b-q4_K_M`
  - `nomic-embed-text:137m-v1.5-fp16`
- [ ] Tesseract OCR installed
- [ ] Python 3.10 or later
- [ ] Poppler for PDF processing

## Quick Setup (5 minutes)

### Option 1: Automated Setup (Windows)

Run the automated setup script:

```cmd
QUICKSTART.bat
```

This will:
1. Create virtual environment
2. Install dependencies
3. Setup database
4. Create folder structure

### Option 2: Manual Setup

```cmd
REM 1. Create virtual environment
python -m venv venv

REM 2. Activate it
venv\Scripts\activate

REM 3. Install dependencies
pip install -r requirements.txt

REM 4. Create folder structure
create_data_folders.bat

REM 5. Setup database
python setup_database.py
```

## Add Your Data

Place your course materials in the appropriate folders:

```
DATA/
└── Courses/
    ├── 2.29 - Numerical Fluid Mechanics/
    ├── 16.01 - Unified Engineering I/
    ├── 16.02 - Unified Engineering II/
    └── ... (other courses)
```

**Supported formats**: PDF, DOCX, TXT, MD, HTML, images (PNG, JPG, etc.)

## Generate Embeddings (10-30 minutes)

Run the embedding script:

```cmd
embed.bat
```

Or manually:

```cmd
python embed_courses.py
```

This processes all your documents and creates searchable embeddings.

## Start Querying!

Run the query tool:

```cmd
query.bat
```

Or manually:

```cmd
python rag_query.py
```

### Example Queries

```
Question > What is Bernoulli's equation?
Question > filter:16.100
Question > Explain the concept of lift
Question > stats
Question > exit
```

## Troubleshooting

### Ollama not running
```cmd
ollama serve
```

### PostgreSQL not running
Open Services (Win+R → services.msc) and start "postgresql-x64-18"

### Models not found
```cmd
ollama pull qwen3:0.6b-q4_K_M
ollama pull nomic-embed-text:137m-v1.5-fp16
```

## Next Steps

- Read the full [README.md](README.md) for advanced configuration
- Customize settings in `config.yaml`
- Add more courses and regenerate embeddings
- Experiment with different query filters

## Command Reference

| Command | Purpose |
|---------|---------|
| `QUICKSTART.bat` | First-time automated setup |
| `create_data_folders.bat` | Create folder structure |
| `setup.bat` | Setup/reset database |
| `embed.bat` | Generate embeddings |
| `query.bat` | Start query interface |

## Need Help?

Check the full README.md for:
- Detailed installation instructions
- Configuration options
- Performance tuning
- Troubleshooting guide

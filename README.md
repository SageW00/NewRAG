# Windows 11 Local RAG Workflow

A fully local, Windows 11-friendly Retrieval-Augmented Generation (RAG) system for querying course materials using Ollama models and PostgreSQL with pgvector.

## System Specifications

### Models (Ollama)
- **Text Generation**: Qwen3:0.6B-q4_K_M
- **Embeddings**: nomic-embed-text:137m-v1.5-fp16
- **Storage Location**: C:\Users\SAGEWOO\.ollama

### Database
- **PostgreSQL 18** with pgvector extension
- **Host**: localhost
- **Port**: 5432
- **Username**: postgres
- **Password**: 1234

### Hardware Optimization
- Optimized for **Ryzen 5 3500U** with 16GB RAM
- CPU-based processing
- Efficient batch processing and memory management

## Features

- Local document processing with OCR support for images
- PostgreSQL + pgvector for efficient similarity search
- Separate embedding generation and query workflows
- Interactive CLI for querying course materials
- Course-specific filtering
- Windows 11 batch scripts for easy execution

## Prerequisites

Before starting, ensure you have the following installed:

### 1. PostgreSQL 18
Download and install from: https://www.postgresql.org/download/windows/

During installation:
- Set password to `1234` for user `postgres`
- Use port `5432`
- Remember to add PostgreSQL to your PATH

### 2. Ollama
Download and install from: https://ollama.ai/download

After installation, pull the required models:
```cmd
ollama pull qwen3:0.6b-q4_K_M
ollama pull nomic-embed-text:137m-v1.5-fp16
```

Verify models are downloaded:
```cmd
ollama list
```

### 3. Tesseract OCR (for image text extraction)
Download and install from: https://github.com/UB-Mannheim/tesseract/wiki

Default installation path: `C:\Program Files\Tesseract-OCR\tesseract.exe`

If you install to a different location, update the path in `config.yaml`:
```yaml
processing:
  ocr:
    tesseract_path: "C:\\Your\\Custom\\Path\\tesseract.exe"
```

### 4. Python 3.10 or later
Download from: https://www.python.org/downloads/

Make sure to check "Add Python to PATH" during installation.

### 5. Poppler (for PDF to image conversion)
Download Windows binaries from: https://github.com/oschwartz10612/poppler-windows/releases

1. Extract the ZIP file
2. Add the `bin` folder to your system PATH
3. Verify installation: `pdftoppm -v`

## Installation

### Step 1: Clone or Download This Repository

```cmd
cd C:\Users\SAGEWOO
git clone <repository-url> NewRAG
cd NewRAG
```

Or download and extract the ZIP file to `C:\Users\SAGEWOO\NewRAG`

### Step 2: Create Virtual Environment

```cmd
python -m venv venv
```

### Step 3: Activate Virtual Environment

```cmd
venv\Scripts\activate
```

You should see `(venv)` in your command prompt.

### Step 4: Install Python Dependencies

```cmd
pip install -r requirements.txt
```

### Step 5: Prepare Your Data Folder

Create the following folder structure in your project directory:

```
NewRAG/
├── DATA/
│   ├── Textbooks/
│   └── Courses/
│       ├── 2.29 - Numerical Fluid Mechanics/
│       ├── 16.01 - Unified Engineering I/
│       ├── 16.02 - Unified Engineering II/
│       ├── 16.07 - Dynamics/
│       ├── 16.13 - Aerodynamics of Viscous Fluids/
│       ├── 16.20 - Structural Mechanics/
│       ├── 16.50 - Introduction to Propulsion Systems/
│       ├── 16.100 - Aerodynamics/
│       ├── 16.121 - Analytical Subsonic Aerodynamics/
│       ├── 16.333 - Aircraft Stability and Control/
│       └── 16.346 - Astrodynamics/
```

Place your course materials (PDFs, DOCX, TXT, images, etc.) in the respective course folders.

**Supported File Types:**
- Text: `.txt`, `.md`, `.html`
- Documents: `.pdf`, `.docx`
- Images (OCR): `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`

### Step 6: Setup Database

Make sure PostgreSQL is running, then:

```cmd
python setup_database.py
```

This will:
- Create the `rag_db` database
- Enable the pgvector extension
- Create necessary tables for documents and embeddings
- Set up indexes for fast similarity search

## Usage

### 1. Generate Embeddings

**Important**: This step must be completed before querying. It processes all course documents and generates embeddings.

```cmd
python embed_courses.py
```

This will:
- Scan all course directories for supported files
- Extract text from documents (including OCR for images)
- Split documents into chunks
- Generate embeddings using Ollama
- Store everything in PostgreSQL

**Processing time**: Depends on the number and size of documents. For ~100 files, expect 10-30 minutes.

You can re-run this script anytime to update embeddings with new documents.

### 2. Query Your Courses

#### Interactive Mode (Recommended)

```cmd
python rag_query.py
```

This starts an interactive session where you can:
- Ask questions about your course materials
- Filter by specific courses
- View source documents
- See database statistics

**Interactive Commands:**
- Type your question to query
- `filter:<course>` - Filter by course (e.g., `filter:16.100`)
- `clear` - Clear course filter
- `stats` - Show database statistics
- `exit` or `quit` - Exit

**Example Session:**
```
Question > What is Bernoulli's equation?

Generating query embedding...
Retrieving relevant documents...
Found 5 relevant document chunks.

Sources:
  1. 16.100 - Aerodynamics - lecture_03.pdf (chunk 2/5) - Similarity: 0.892
  2. 16.13 - Aerodynamics of Viscous Fluids - notes.pdf (chunk 1/3) - Similarity: 0.856
  ...

Generating answer...

============================================================
Answer:
============================================================

Bernoulli's equation is a fundamental principle in fluid dynamics...

============================================================

Question > filter:16.100

Course filter set to: 16.100

Question > Explain the lift coefficient

...
```

#### Single Query Mode

For one-off queries:

```cmd
python rag_query.py "What is the definition of drag?"
```

### 3. Update Embeddings

To add new documents or update existing ones:

1. Add new files to your course folders
2. Run `embed_courses.py` again
3. When prompted, choose whether to clear existing data or append new data

## Batch Scripts (Optional)

For easier execution, create batch files:

### setup.bat
```cmd
@echo off
python setup_database.py
pause
```

### embed.bat
```cmd
@echo off
python embed_courses.py
pause
```

### query.bat
```cmd
@echo off
python rag_query.py
pause
```

## Configuration

Edit `config.yaml` to customize:

### Model Settings
```yaml
models:
  llm:
    name: "qwen3:0.6b-q4_K_M"
  embedding:
    name: "nomic-embed-text:137m-v1.5-fp16"
    dimension: 768
```

### Document Processing
```yaml
processing:
  chunk_size: 1000          # Characters per chunk
  chunk_overlap: 200        # Overlap between chunks
  ocr:
    enabled: true
    dpi: 300                # OCR quality
```

### RAG Query Settings
```yaml
rag:
  top_k: 5                  # Number of documents to retrieve
  similarity_threshold: 0.7 # Minimum similarity score
  generation:
    temperature: 0.7        # LLM creativity (0-1)
    max_tokens: 1024        # Max response length
```

### Performance Tuning
```yaml
performance:
  embedding_batch_size: 16  # Reduce if running out of memory
  num_threads: 3            # CPU threads for processing
  max_memory_mb: 8192       # Max memory usage
```

## Troubleshooting

### Ollama Connection Error
**Error**: "Error generating embedding: connection refused"

**Solution**:
1. Make sure Ollama is running: `ollama serve`
2. Verify models are downloaded: `ollama list`
3. Test manually: `ollama run qwen3:0.6b-q4_K_M`

### PostgreSQL Connection Error
**Error**: "could not connect to server"

**Solution**:
1. Check if PostgreSQL service is running:
   - Open Services (Win + R, type `services.msc`)
   - Find "postgresql-x64-18" and start it
2. Verify credentials in `config.yaml`
3. Test connection: `psql -U postgres -d postgres`

### Tesseract Not Found
**Error**: "TesseractNotFoundError"

**Solution**:
1. Install Tesseract from the link above
2. Update path in `config.yaml`:
   ```yaml
   processing:
     ocr:
       tesseract_path: "C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
   ```

### Poppler Not Found
**Error**: "Unable to get page count. Is poppler installed?"

**Solution**:
1. Download Poppler Windows binaries
2. Extract and add `bin` folder to PATH
3. Restart command prompt

### Out of Memory
**Error**: Memory errors during embedding generation

**Solution**:
1. Reduce batch size in `config.yaml`:
   ```yaml
   performance:
     embedding_batch_size: 8  # Reduce from 16
   ```
2. Process courses one at a time by temporarily removing some from the config
3. Close other applications

### No Results Found
**Problem**: Query returns no results

**Solution**:
1. Check if embeddings were generated: `python rag_query.py` → type `stats`
2. Try lowering similarity threshold in `config.yaml`
3. Make sure query is related to your course content

### Slow Performance
**Problem**: Queries or embedding generation are very slow

**Solution**:
1. Reduce `top_k` in config (fewer documents retrieved)
2. Reduce `chunk_size` (smaller chunks to process)
3. Ensure Ollama is using CPU efficiently (close other heavy applications)
4. Consider processing fewer courses at once

## Project Structure

```
NewRAG/
├── config.yaml              # Configuration file
├── requirements.txt         # Python dependencies
├── setup_database.py        # Database setup script
├── embed_courses.py         # Embedding generation script
├── rag_query.py            # RAG query CLI tool
├── README.md               # This file
├── venv/                   # Virtual environment
└── DATA/                   # Your course materials
    ├── Textbooks/
    └── Courses/
```

## Performance Notes

On a **Ryzen 5 3500U with 16GB RAM**:

- **Embedding Generation**: ~2-5 documents per minute (depending on size and OCR)
- **Query Response Time**: 5-15 seconds per query
- **Memory Usage**: 2-4GB during embedding generation
- **Database Size**: ~10MB per 100 document chunks

## Advanced Usage

### Filtering by Course

In interactive mode:
```
filter:16.100
```

In single query mode, modify `rag_query.py` to add course filter parameter.

### Adjusting Retrieved Context

Increase `top_k` for more context (but slower response):
```yaml
rag:
  top_k: 10  # Retrieve 10 chunks instead of 5
```

### Custom Prompts

Edit the prompt template in `rag_query.py` (line ~150) to customize how the LLM responds.

## Security Notes

- Database password is stored in plain text in `config.yaml`
- This is a local system; not suitable for production/multi-user environments
- For production, use environment variables or secure credential management

## License

[Your License Here]

## Support

For issues or questions:
1. Check the Troubleshooting section above
2. Verify all prerequisites are installed correctly
3. Check Ollama and PostgreSQL logs

## Acknowledgments

- Built with [Ollama](https://ollama.ai/)
- Vector search powered by [pgvector](https://github.com/pgvector/pgvector)
- OCR by [Tesseract](https://github.com/tesseract-ocr/tesseract)

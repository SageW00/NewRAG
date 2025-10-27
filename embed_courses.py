"""
Course Embedding Generation Script
Processes course documents, generates embeddings, and stores them in PostgreSQL
Includes OCR support for images in lecture notes
"""

import os
import sys
import yaml
import psycopg2
import ollama
from pathlib import Path
from typing import List, Dict, Tuple
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
from pypdf import PdfReader
from docx import Document
import markdown
from bs4 import BeautifulSoup
from tqdm import tqdm
from colorama import init, Fore, Style
import time
import numpy as np

# Initialize colorama for Windows
init()

class DocumentProcessor:
    """Handles document loading and chunking"""

    def __init__(self, config):
        self.config = config
        self.chunk_size = config['processing']['chunk_size']
        self.chunk_overlap = config['processing']['chunk_overlap']
        self.supported_exts = config['processing']['supported_extensions']
        self.image_exts = config['processing']['image_extensions']

        # Setup Tesseract for OCR
        if config['processing']['ocr']['enabled']:
            tesseract_path = config['processing']['ocr']['tesseract_path']
            if os.path.exists(tesseract_path):
                pytesseract.pytesseract.tesseract_cmd = tesseract_path
            else:
                print(f"{Fore.YELLOW}Warning: Tesseract not found at {tesseract_path}. OCR will be disabled.{Style.RESET_ALL}")

    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks"""
        if not text.strip():
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size

            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence endings
                for delimiter in ['. ', '.\n', '! ', '?\n', '? ']:
                    last_delim = text.rfind(delimiter, start, end)
                    if last_delim != -1:
                        end = last_delim + 1
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - self.chunk_overlap if end < text_length else end

        return chunks

    def extract_text_from_pdf(self, filepath: str) -> str:
        """Extract text from PDF file"""
        try:
            reader = PdfReader(filepath)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            print(f"{Fore.RED}Error reading PDF {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def extract_text_from_docx(self, filepath: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(filepath)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            print(f"{Fore.RED}Error reading DOCX {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def extract_text_from_markdown(self, filepath: str) -> str:
        """Extract text from Markdown file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                md_text = f.read()
            html = markdown.markdown(md_text)
            soup = BeautifulSoup(html, 'html.parser')
            return soup.get_text()
        except Exception as e:
            print(f"{Fore.RED}Error reading Markdown {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def extract_text_from_html(self, filepath: str) -> str:
        """Extract text from HTML file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                html = f.read()
            soup = BeautifulSoup(html, 'lxml')
            return soup.get_text()
        except Exception as e:
            print(f"{Fore.RED}Error reading HTML {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def extract_text_from_txt(self, filepath: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            print(f"{Fore.RED}Error reading TXT {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def extract_text_from_image_ocr(self, filepath: str) -> str:
        """Extract text from image using OCR"""
        if not self.config['processing']['ocr']['enabled']:
            return ""

        try:
            image = Image.open(filepath)
            text = pytesseract.image_to_string(
                image,
                lang=self.config['processing']['ocr']['language']
            )
            return text
        except Exception as e:
            print(f"{Fore.RED}Error performing OCR on {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def extract_images_from_pdf_ocr(self, filepath: str) -> str:
        """Extract images from PDF and perform OCR"""
        if not self.config['processing']['ocr']['enabled']:
            return ""

        try:
            # Convert PDF pages to images
            images = convert_from_path(
                filepath,
                dpi=self.config['processing']['ocr']['dpi']
            )

            ocr_text = ""
            for i, image in enumerate(images):
                try:
                    page_text = pytesseract.image_to_string(
                        image,
                        lang=self.config['processing']['ocr']['language']
                    )
                    if page_text.strip():
                        ocr_text += f"\n--- OCR Page {i+1} ---\n{page_text}\n"
                except Exception as e:
                    print(f"{Fore.YELLOW}Warning: OCR failed for page {i+1} of {filepath}{Style.RESET_ALL}")

            return ocr_text
        except Exception as e:
            print(f"{Fore.YELLOW}Warning: Could not perform PDF OCR on {filepath}: {e}{Style.RESET_ALL}")
            return ""

    def load_document(self, filepath: str) -> str:
        """Load and extract text from document based on file type"""
        ext = os.path.splitext(filepath)[1].lower()

        if ext == '.pdf':
            # Extract text + OCR
            text = self.extract_text_from_pdf(filepath)
            ocr_text = self.extract_images_from_pdf_ocr(filepath)
            return text + "\n" + ocr_text

        elif ext == '.docx':
            return self.extract_text_from_docx(filepath)

        elif ext == '.md':
            return self.extract_text_from_markdown(filepath)

        elif ext == '.html':
            return self.extract_text_from_html(filepath)

        elif ext == '.txt':
            return self.extract_text_from_txt(filepath)

        elif ext in self.image_exts:
            return self.extract_text_from_image_ocr(filepath)

        else:
            return ""

    def process_document(self, filepath: str, course: str = None) -> List[Dict]:
        """Process a document and return chunks with metadata"""
        text = self.load_document(filepath)

        if not text.strip():
            return []

        chunks = self.chunk_text(text)
        filename = os.path.basename(filepath)
        file_type = os.path.splitext(filepath)[1].lower()

        documents = []
        for idx, chunk in enumerate(chunks):
            doc = {
                'filename': filename,
                'filepath': filepath,
                'course': course,
                'content': chunk,
                'chunk_index': idx,
                'total_chunks': len(chunks),
                'file_type': file_type,
                'metadata': {
                    'original_length': len(text),
                    'chunk_length': len(chunk)
                }
            }
            documents.append(doc)

        return documents


class EmbeddingGenerator:
    """Generates embeddings using Ollama"""

    def __init__(self, config):
        self.config = config
        self.model_name = config['models']['embedding']['name']
        self.base_url = config['models']['embedding']['base_url']
        self.batch_size = config['performance']['embedding_batch_size']

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        try:
            response = ollama.embeddings(
                model=self.model_name,
                prompt=text
            )
            return response['embedding']
        except Exception as e:
            print(f"{Fore.RED}Error generating embedding: {e}{Style.RESET_ALL}")
            return None

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a batch of texts"""
        embeddings = []
        for text in tqdm(texts, desc="Generating embeddings", leave=False):
            emb = self.generate_embedding(text)
            if emb:
                embeddings.append(emb)
            else:
                embeddings.append(None)
            time.sleep(0.01)  # Small delay to avoid overwhelming CPU

        return embeddings


class DatabaseManager:
    """Manages database operations"""

    def __init__(self, config):
        self.config = config
        self.db_config = config['database']

    def get_connection(self):
        """Create database connection"""
        return psycopg2.connect(
            host=self.db_config['host'],
            port=self.db_config['port'],
            user=self.db_config['user'],
            password=self.db_config['password'],
            database=self.db_config['database']
        )

    def insert_document(self, conn, doc: Dict) -> int:
        """Insert document and return document ID"""
        cursor = conn.cursor()

        cursor.execute(f"""
            INSERT INTO {self.db_config['tables']['documents']}
            (filename, filepath, course, content, chunk_index, total_chunks, file_type, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            doc['filename'],
            doc['filepath'],
            doc['course'],
            doc['content'],
            doc['chunk_index'],
            doc['total_chunks'],
            doc['file_type'],
            psycopg2.extras.Json(doc['metadata'])
        ))

        doc_id = cursor.fetchone()[0]
        cursor.close()
        return doc_id

    def insert_embedding(self, conn, doc_id: int, embedding: List[float]):
        """Insert embedding for a document"""
        cursor = conn.cursor()

        cursor.execute(f"""
            INSERT INTO {self.db_config['tables']['embeddings']}
            (document_id, embedding)
            VALUES (%s, %s)
        """, (doc_id, embedding))

        cursor.close()

    def clear_existing_data(self, conn):
        """Clear existing data from tables"""
        cursor = conn.cursor()

        cursor.execute(f"DELETE FROM {self.db_config['tables']['embeddings']}")
        cursor.execute(f"DELETE FROM {self.db_config['tables']['documents']}")

        conn.commit()
        cursor.close()


def scan_course_files(config) -> Dict[str, List[str]]:
    """Scan course directories for files to process"""
    courses_path = config['data']['courses_path']
    courses = config['data']['courses']
    supported_exts = config['processing']['supported_extensions'] + config['processing']['image_extensions']

    course_files = {}

    for course in courses:
        course_path = os.path.join(courses_path, course)

        if not os.path.exists(course_path):
            print(f"{Fore.YELLOW}Warning: Course directory not found: {course_path}{Style.RESET_ALL}")
            continue

        files = []
        for root, dirs, filenames in os.walk(course_path):
            for filename in filenames:
                if any(filename.lower().endswith(ext) for ext in supported_exts):
                    filepath = os.path.join(root, filename)
                    files.append(filepath)

        if files:
            course_files[course] = files

    return course_files


def main():
    print(f"\n{Fore.CYAN}{'='*60}")
    print("RAG System - Course Embedding Generation")
    print(f"{'='*60}{Style.RESET_ALL}\n")

    # Load configuration
    try:
        with open('config.yaml', 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"{Fore.RED}Error: config.yaml not found!{Style.RESET_ALL}")
        sys.exit(1)

    # Initialize components
    processor = DocumentProcessor(config)
    embedder = EmbeddingGenerator(config)
    db_manager = DatabaseManager(config)

    # Scan for course files
    print(f"{Fore.CYAN}Scanning course directories...{Style.RESET_ALL}")
    course_files = scan_course_files(config)

    if not course_files:
        print(f"{Fore.RED}No course files found! Please check your DATA directory.{Style.RESET_ALL}")
        sys.exit(1)

    total_files = sum(len(files) for files in course_files.values())
    print(f"{Fore.GREEN}Found {total_files} files across {len(course_files)} courses.{Style.RESET_ALL}\n")

    for course, files in course_files.items():
        print(f"  {course}: {len(files)} files")

    # Ask user confirmation
    print(f"\n{Fore.YELLOW}This will process all files and generate embeddings.{Style.RESET_ALL}")
    response = input("Do you want to clear existing data first? (y/n): ")

    # Connect to database
    try:
        conn = db_manager.get_connection()

        if response.lower() == 'y':
            print(f"{Fore.CYAN}Clearing existing data...{Style.RESET_ALL}")
            db_manager.clear_existing_data(conn)
            print(f"{Fore.GREEN}✓ Existing data cleared.{Style.RESET_ALL}\n")

    except psycopg2.Error as e:
        print(f"{Fore.RED}Database error: {e}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Make sure you've run setup_database.py first!{Style.RESET_ALL}")
        sys.exit(1)

    # Process files
    print(f"\n{Fore.CYAN}Processing documents and generating embeddings...{Style.RESET_ALL}\n")

    total_chunks = 0
    failed_files = []

    for course, files in tqdm(course_files.items(), desc="Processing courses"):
        for filepath in tqdm(files, desc=f"  {course}", leave=False):
            try:
                # Process document
                documents = processor.process_document(filepath, course)

                if not documents:
                    continue

                # Generate embeddings and insert into database
                for doc in documents:
                    # Generate embedding
                    embedding = embedder.generate_embedding(doc['content'])

                    if embedding is None:
                        continue

                    # Insert document
                    doc_id = db_manager.insert_document(conn, doc)

                    # Insert embedding
                    db_manager.insert_embedding(conn, doc_id, embedding)

                    total_chunks += 1

                conn.commit()

            except Exception as e:
                print(f"\n{Fore.RED}Error processing {filepath}: {e}{Style.RESET_ALL}")
                failed_files.append(filepath)
                conn.rollback()

    conn.close()

    # Summary
    print(f"\n{Fore.GREEN}{'='*60}")
    print("✓ Embedding generation complete!")
    print(f"{'='*60}{Style.RESET_ALL}\n")
    print(f"Total chunks processed: {total_chunks}")

    if failed_files:
        print(f"\n{Fore.YELLOW}Failed to process {len(failed_files)} files:{Style.RESET_ALL}")
        for f in failed_files[:10]:  # Show first 10
            print(f"  - {f}")

    print(f"\n{Fore.GREEN}You can now run rag_query.py to query your courses!{Style.RESET_ALL}\n")


if __name__ == "__main__":
    main()

"""
RAG Query CLI Tool
Interactive command-line interface for querying course documents
"""

import os
import sys
import yaml
import psycopg2
import ollama
from typing import List, Dict, Tuple
from colorama import init, Fore, Style
import time

# Initialize colorama for Windows
init()


class RAGSystem:
    """RAG system for querying course documents"""

    def __init__(self, config):
        self.config = config
        self.db_config = config['database']
        self.llm_model = config['models']['llm']['name']
        self.embedding_model = config['models']['embedding']['name']
        self.top_k = config['rag']['top_k']
        self.similarity_threshold = config['rag']['similarity_threshold']
        self.generation_config = config['rag']['generation']

    def get_connection(self):
        """Create database connection"""
        return psycopg2.connect(
            host=self.db_config['host'],
            port=self.db_config['port'],
            user=self.db_config['user'],
            password=self.db_config['password'],
            database=self.db_config['database']
        )

    def generate_query_embedding(self, query: str) -> List[float]:
        """Generate embedding for the query"""
        try:
            response = ollama.embeddings(
                model=self.embedding_model,
                prompt=query
            )
            return response['embedding']
        except Exception as e:
            print(f"{Fore.RED}Error generating query embedding: {e}{Style.RESET_ALL}")
            return None

    def retrieve_similar_documents(self, query_embedding: List[float], course_filter: str = None) -> List[Dict]:
        """Retrieve top-k similar documents from database"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Build query with optional course filter
        query_sql = f"""
            SELECT
                d.id,
                d.filename,
                d.filepath,
                d.course,
                d.content,
                d.chunk_index,
                d.total_chunks,
                1 - (e.embedding <=> %s::vector) as similarity
            FROM {self.db_config['tables']['documents']} d
            JOIN {self.db_config['tables']['embeddings']} e ON d.id = e.document_id
        """

        params = [query_embedding]

        if course_filter:
            query_sql += " WHERE d.course ILIKE %s"
            params.append(f"%{course_filter}%")

        query_sql += """
            ORDER BY e.embedding <=> %s::vector
            LIMIT %s
        """
        params.append(query_embedding)
        params.append(self.top_k)

        cursor.execute(query_sql, params)
        results = cursor.fetchall()

        cursor.close()
        conn.close()

        documents = []
        for row in results:
            doc = {
                'id': row[0],
                'filename': row[1],
                'filepath': row[2],
                'course': row[3],
                'content': row[4],
                'chunk_index': row[5],
                'total_chunks': row[6],
                'similarity': row[7]
            }
            documents.append(doc)

        return documents

    def generate_answer(self, query: str, context_docs: List[Dict]) -> str:
        """Generate answer using LLM with retrieved context"""

        # Build context from retrieved documents
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            context_parts.append(
                f"[Document {i} - {doc['course']} - {doc['filename']}]\n{doc['content']}\n"
            )

        context = "\n".join(context_parts)

        # Build prompt
        prompt = f"""You are a helpful AI assistant answering questions about course materials.

Use the following context from course documents to answer the question. If the answer cannot be found in the context, say so clearly.

Context:
{context}

Question: {query}

Answer: """

        try:
            # Generate response
            response = ollama.generate(
                model=self.llm_model,
                prompt=prompt,
                options={
                    'temperature': self.generation_config['temperature'],
                    'num_predict': self.generation_config['max_tokens'],
                    'top_p': self.generation_config['top_p']
                }
            )

            return response['response']

        except Exception as e:
            print(f"{Fore.RED}Error generating answer: {e}{Style.RESET_ALL}")
            return None

    def query(self, question: str, course_filter: str = None, show_sources: bool = True):
        """Main query function"""

        print(f"\n{Fore.CYAN}Generating query embedding...{Style.RESET_ALL}")
        query_embedding = self.generate_query_embedding(question)

        if query_embedding is None:
            print(f"{Fore.RED}Failed to generate query embedding.{Style.RESET_ALL}")
            return

        print(f"{Fore.CYAN}Retrieving relevant documents...{Style.RESET_ALL}")
        relevant_docs = self.retrieve_similar_documents(query_embedding, course_filter)

        if not relevant_docs:
            print(f"{Fore.YELLOW}No relevant documents found.{Style.RESET_ALL}")
            return

        # Filter by similarity threshold
        filtered_docs = [doc for doc in relevant_docs if doc['similarity'] >= self.similarity_threshold]

        if not filtered_docs:
            print(f"{Fore.YELLOW}No documents meet the similarity threshold ({self.similarity_threshold}).{Style.RESET_ALL}")
            print(f"Best match similarity: {relevant_docs[0]['similarity']:.3f}")
            response = input(f"\nUse lower quality matches? (y/n): ")
            if response.lower() != 'y':
                return
            filtered_docs = relevant_docs

        print(f"{Fore.GREEN}Found {len(filtered_docs)} relevant document chunks.{Style.RESET_ALL}")

        if show_sources:
            print(f"\n{Fore.CYAN}Sources:{Style.RESET_ALL}")
            for i, doc in enumerate(filtered_docs, 1):
                print(f"  {i}. {doc['course']} - {doc['filename']} (chunk {doc['chunk_index']+1}/{doc['total_chunks']}) - Similarity: {doc['similarity']:.3f}")

        print(f"\n{Fore.CYAN}Generating answer...{Style.RESET_ALL}")
        answer = self.generate_answer(question, filtered_docs)

        if answer:
            print(f"\n{Fore.GREEN}{'='*60}")
            print("Answer:")
            print(f"{'='*60}{Style.RESET_ALL}\n")
            print(answer)
            print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
        else:
            print(f"{Fore.RED}Failed to generate answer.{Style.RESET_ALL}")


def interactive_mode(rag_system: RAGSystem):
    """Interactive query mode"""

    print(f"\n{Fore.GREEN}{'='*60}")
    print("Interactive RAG Query Mode")
    print(f"{'='*60}{Style.RESET_ALL}")
    print(f"\n{Fore.CYAN}Commands:{Style.RESET_ALL}")
    print("  - Type your question to query the system")
    print("  - Type 'filter:<course>' to filter by course (e.g., 'filter:16.100')")
    print("  - Type 'clear' to clear course filter")
    print("  - Type 'stats' to show database statistics")
    print("  - Type 'exit' or 'quit' to exit")
    print()

    course_filter = None

    while True:
        try:
            # Show current filter
            if course_filter:
                print(f"{Fore.YELLOW}[Filter: {course_filter}]{Style.RESET_ALL}")

            question = input(f"{Fore.CYAN}Question > {Style.RESET_ALL}").strip()

            if not question:
                continue

            # Check for commands
            if question.lower() in ['exit', 'quit', 'q']:
                print(f"\n{Fore.GREEN}Goodbye!{Style.RESET_ALL}\n")
                break

            elif question.lower() == 'clear':
                course_filter = None
                print(f"{Fore.GREEN}Course filter cleared.{Style.RESET_ALL}\n")
                continue

            elif question.lower().startswith('filter:'):
                course_filter = question[7:].strip()
                print(f"{Fore.GREEN}Course filter set to: {course_filter}{Style.RESET_ALL}\n")
                continue

            elif question.lower() == 'stats':
                show_statistics(rag_system)
                continue

            # Process query
            rag_system.query(question, course_filter=course_filter, show_sources=True)

        except KeyboardInterrupt:
            print(f"\n\n{Fore.GREEN}Goodbye!{Style.RESET_ALL}\n")
            break

        except Exception as e:
            print(f"{Fore.RED}Error: {e}{Style.RESET_ALL}\n")


def show_statistics(rag_system: RAGSystem):
    """Show database statistics"""
    try:
        conn = rag_system.get_connection()
        cursor = conn.cursor()

        # Total documents
        cursor.execute(f"SELECT COUNT(*) FROM {rag_system.db_config['tables']['documents']}")
        total_docs = cursor.fetchone()[0]

        # Total embeddings
        cursor.execute(f"SELECT COUNT(*) FROM {rag_system.db_config['tables']['embeddings']}")
        total_embeddings = cursor.fetchone()[0]

        # Documents by course
        cursor.execute(f"""
            SELECT course, COUNT(*) as count
            FROM {rag_system.db_config['tables']['documents']}
            GROUP BY course
            ORDER BY count DESC
        """)
        courses = cursor.fetchall()

        cursor.close()
        conn.close()

        print(f"\n{Fore.CYAN}{'='*60}")
        print("Database Statistics")
        print(f"{'='*60}{Style.RESET_ALL}\n")
        print(f"Total document chunks: {total_docs}")
        print(f"Total embeddings: {total_embeddings}")
        print(f"\n{Fore.CYAN}Documents by course:{Style.RESET_ALL}")

        for course, count in courses:
            print(f"  {course}: {count} chunks")

        print()

    except Exception as e:
        print(f"{Fore.RED}Error retrieving statistics: {e}{Style.RESET_ALL}")


def main():
    print(f"\n{Fore.CYAN}{'='*60}")
    print("RAG System - Query Tool")
    print(f"{'='*60}{Style.RESET_ALL}\n")

    # Load configuration
    try:
        with open('config.yaml', 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"{Fore.RED}Error: config.yaml not found!{Style.RESET_ALL}")
        sys.exit(1)

    # Initialize RAG system
    try:
        rag_system = RAGSystem(config)
    except Exception as e:
        print(f"{Fore.RED}Error initializing RAG system: {e}{Style.RESET_ALL}")
        sys.exit(1)

    # Check if we have data
    try:
        conn = rag_system.get_connection()
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM {rag_system.db_config['tables']['documents']}")
        doc_count = cursor.fetchone()[0]
        cursor.close()
        conn.close()

        if doc_count == 0:
            print(f"{Fore.YELLOW}Warning: No documents found in database.{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}Please run embed_courses.py first to generate embeddings.{Style.RESET_ALL}\n")
            sys.exit(1)

        print(f"{Fore.GREEN}Database ready with {doc_count} document chunks.{Style.RESET_ALL}")

    except psycopg2.Error as e:
        print(f"{Fore.RED}Database error: {e}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Make sure PostgreSQL is running and you've run setup_database.py!{Style.RESET_ALL}\n")
        sys.exit(1)

    # Parse command line arguments
    if len(sys.argv) > 1:
        # Single query mode
        question = " ".join(sys.argv[1:])
        rag_system.query(question, show_sources=True)
    else:
        # Interactive mode
        interactive_mode(rag_system)


if __name__ == "__main__":
    main()

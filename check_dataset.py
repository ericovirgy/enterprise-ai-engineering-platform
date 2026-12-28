#!/usr/bin/env python3
"""Check RAG dataset integrity against actual corpus."""
import sys
sys.path.insert(0, 'apps/api/src')
from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://app_user:@127.0.0.1:5432/enterprise_ai', echo=False)
conn = engine.connect()

# Check the knowledge chunks table
count_result = conn.execute(text('SELECT COUNT(*) FROM knowledge_chunks'))
chunk_count = count_result.scalar()
print(f'knowledge_chunks: {chunk_count} rows')

# Check documents
doc_count_result = conn.execute(text('SELECT COUNT(*) FROM knowledge_documents'))
doc_count = doc_count_result.scalar()
print(f'knowledge_documents: {doc_count} rows')

# Check chunk-document relationship using document_id
chunk_sql = """SELECT kc.id as chunk_id, kc.document_id, kd.id as doc_id, kd.name as doc_title
FROM knowledge_chunks kc
LEFT JOIN knowledge_documents kd ON kc.document_id = kd.id
LIMIT 5"""
result3 = conn.execute(text(chunk_sql))
chunks = result3.fetchall()
print('Sample chunk-document relationships:')
for c in chunks:
    print(f'  chunk={c[0]}, document_id={c[1]}, doc_id={c[2]}({c[3]})')

conn.close()
engine.dispose()
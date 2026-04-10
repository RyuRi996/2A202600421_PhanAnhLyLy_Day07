import os
from pathlib import Path
from dotenv import load_dotenv

# Tải API keys
load_dotenv()

from src.models import Document
from src.chunking import RecursiveChunker
from src.embeddings import OpenAIEmbedder
from src.store import EmbeddingStore
from src.agent import KnowledgeBaseAgent

def llm_answer(prompt: str) -> str:
    from openai import OpenAI
    client = OpenAI()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content

def main():
    print("================================")
    print(" VINUNI CTSV - RAG CHATBOT")
    print("================================")
    print("1. Đang tải dữ liệu và nhúng vào bộ nhớ... (vui lòng đợi)")
    
    # Init Vector Store
    embedder = OpenAIEmbedder()
    store = EmbeddingStore(collection_name="benchmark_lab", embedding_fn=embedder)
    
    if store.get_collection_size() == 0:
        print("-> Chưa có dữ liệu trong ChromaDB! Vui lòng chờ xử lý dữ liệu.")
        data_dir = Path("data")
        md_files = list(data_dir.glob("*.md"))
        
        docs = []
        for f in md_files:
            content = f.read_text(encoding="utf-8")
            docs.append(Document(id=f.stem, content=content, metadata={}))
            
        chunker = RecursiveChunker(chunk_size=1000)
        all_chunks = []
        for doc in docs:
            chunk_strings = chunker.chunk(doc.content)
            for i, cstr in enumerate(chunk_strings):
                all_chunks.append(Document(id=f"{doc.id}_chk{i}", content=cstr, metadata=doc.metadata))
                
        store.add_documents(all_chunks)
    else:
        print(f"-> Đã tải {store.get_collection_size()} chunks từ cơ sở dữ liệu.")
        
    agent = KnowledgeBaseAgent(store=store, llm_fn=llm_answer)
    
    print("\n✅ HỆ THỐNG ĐÃ SẴN SÀNG!")
    print("Nhập câu hỏi của bạn (hoặc gõ 'exit' để thoát).")
    print("-" * 40)
    
    while True:
        try:
            ques = input("\nBạn: ")
            if ques.strip().lower() in ["exit", "quit", "thoát"]:
                break
            if not ques.strip():
                continue
            
            print("Đang tìm kiếm thông tin và suy nghĩ...")
            ans = agent.answer(ques, top_k=3)
            print(f"\n🤖 Agent: {ans}\n")
            print("-" * 40)
        except KeyboardInterrupt:
            break
            
if __name__ == "__main__":
    main()

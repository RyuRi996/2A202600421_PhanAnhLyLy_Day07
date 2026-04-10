import os
from pathlib import Path
from dotenv import load_dotenv

# Tải API keys từ .env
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
    print("1. Tải tài liệu (.md) từ thư mục data/...")
    data_dir = Path("data")
    md_files = list(data_dir.glob("*.md"))
    
    docs = []
    for f in md_files:
        content = f.read_text(encoding="utf-8")
        
        # Parse metadata "category"
        lines = content.split('\n')
        category = "General"
        if lines and lines[0] == "---":
            for line in lines[1:]:
                if line.startswith("category:"):
                    category = line.split(":", 1)[1].strip()
                    break
        
        docs.append(Document(id=f.stem, content=content, metadata={"category": category}))
    print(f"-> Đã tải {len(docs)} tài liệu.")
    
    print("\n2. Tiến hành phân đoạn (Chunking) bằng RecursiveChunker...")
    chunker = RecursiveChunker(chunk_size=1000)
    all_chunks = []
    for doc in docs:
        chunk_strings = chunker.chunk(doc.content)
        for i, cstr in enumerate(chunk_strings):
            chunk_doc = Document(id=f"{doc.id}_chk{i}", content=cstr, metadata=doc.metadata)
            all_chunks.append(chunk_doc)
    print(f"-> Tạo thành công {len(all_chunks)} chunks.")
    
    print("\n3. Khởi tạo OpenAI Embeddings và Vector Store (ChromaDB)...")
    embedder = OpenAIEmbedder()
    store = EmbeddingStore(collection_name="benchmark_lab", embedding_fn=embedder)
    
    try:
        store._chroma_client.delete_collection("benchmark_lab")
        store._collection = store._chroma_client.get_or_create_collection("benchmark_lab")
    except:
        pass
        
    print("-> Bắt đầu nhúng (Embedding) và lưu chunks (Có thể mất 30s-1p do phải gọi API OpenAI)...")
    store.add_documents(all_chunks)
    print("-> Lưu thành công!")
    
    print("\n4. Trả lời 5 câu hỏi đánh giá bằng RAG Agent (GPT-4o-mini)...")
    agent = KnowledgeBaseAgent(store=store, llm_fn=llm_answer)
    
    queries = [
        "Mức phạt đối với hành vi hút thuốc hoặc uống rượu trong khuôn viên trường là gì?",
        "Thời gian tối thiểu đối với một kỳ thực tập toàn thời gian (Full-time internship) có tính tín chỉ là bao lâu?",
        "Mức kỷ luật Cảnh cáo (Warning) sẽ tự động hết hiệu lực sau bao lâu?",
        "Sinh viên rút khỏi chương trình thực tập (withdraw from internship) mà không xin phép sẽ chịu hình phạt gì?",
    ]
    
    for i, q in enumerate(queries):
        print(f"\nQ{i+1}: {q}")
        ans = agent.answer(q, top_k=3)
        print(f"=> Agent: {ans}")
        
    q5 = "Sinh viên cần gửi khiếu nại kỷ luật (appeal) qua phương thức nào và trong bao nhiêu ngày?"
    print(f"\nQ5: [Filter: Metadata category=Policy] {q5}")
    # Truy vấn thủ công kết hợp Query và Filter
    results = store.search_with_filter(q5, top_k=3, metadata_filter={"category": "Policy"})
    context_parts = [f"[{j+1}] {res['content']}" for j, res in enumerate(results)]
    context_str = "\n\n".join(context_parts)
    prompt = (
        f"Context:\n{context_str}\n\n"
        f"Question: {q5}\n\n"
        f"Answer the question using only the provided context."
    )
    ans5 = llm_answer(prompt)
    print(f"=> Agent: {ans5}")
    
    print("\n--- HOÀN TẤT BENCHMARK ---")

if __name__ == "__main__":
    main()

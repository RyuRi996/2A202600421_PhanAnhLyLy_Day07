# Báo Cáo Lab 7: Embedding & Vector Store

**Họ tên:** PHAN ANH LY LY - 2A202600421
**Nhóm:** Nhóm 15
**Ngày:** 10/04/2026

---

## 1. Warm-up (5 điểm)

### Cosine Similarity (Ex 1.1)

**High cosine similarity nghĩa là gì?**
> Hai đoạn văn bản có "high cosine similarity" mang ý nghĩa là chúng có ngữ nghĩa, chủ đề hoặc nội dung rất giống nhau, cho dù từ vựng đóng vai trò biểu đạt có thể khác nhau. Trong không gian vector, góc giữa hai vector đại diện của chúng rất nhỏ.

**Ví dụ HIGH similarity:**
- Sentence A: "Quy chế học vụ quy định sinh viên phải thi cuối kỳ."
- Sentence B: "Sinh viên bắt buộc phải tham gia bài kiểm tra cuối khóa theo luật học vụ."
- Tại sao tương đồng: Dù dùng từ vựng khác nhau ("thi cuối kỳ" vs "bài kiểm tra cuối khóa", "quy chế" vs "luật"), nhưng cả hai câu đều nói đến cùng một quy định bắt buộc đối với sinh viên.

**Ví dụ LOW similarity:**
- Sentence A: "Quy chế học vụ quy định sinh viên phải thi cuối kỳ."
- Sentence B: "Nhà ăn sinh viên hôm nay có món phở bò rất ngon."
- Tại sao khác: Hai câu nói về hai chủ đề hoàn toàn không liên quan (quy chế thi cử vs đồ ăn). Vector của chúng sẽ hướng về hai phía khác nhau trong không gian ngữ nghĩa.

**Tại sao cosine similarity được ưu tiên hơn Euclidean distance cho text embeddings?**
> Độ dài của văn bản (số từ) có thể khiến độ lớn (magnitude) của vector thay đổi rất nhiều. Euclidean distance bị ảnh hưởng mạnh bởi độ lớn này. Trong khi đó, Cosine similarity chỉ quan tâm đến CÁI HƯỚNG (góc) của vector, do đó nó đo lường sự tương đồng về "ngữ nghĩa" tốt hơn bất kể văn bản dài hay ngắn.

### Chunking Math (Ex 1.2)

**Document 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> *Trình bày phép tính:* `ceil((10000 - 50) / (500 - 50)) = ceil(9950 / 450) = ceil(22.11)`
> *Đáp án:* 23 chunks.

**Nếu overlap tăng lên 100, chunk count thay đổi thế nào? Tại sao muốn overlap nhiều hơn?**
> *Trình bày phép tính:* `ceil((10000 - 100) / (500 - 100)) = ceil(9900 / 400) = ceil(24.75) = 25 chunks`. Số lượng chunks sẽ tăng lên (từ 23 lên 25).
> *Tại sao muốn overlap nhiều hơn:* Tăng overlap giúp đảm bảo tính liền mạch của ngữ cảnh giữa các chunk. Nếu một câu, một ý tưởng đặc biệt quan trọng bị cắt làm đôi đúng ở ranh giới giữa 2 chunks, việc có overlap sẽ giúp phần giao nhau đó giữ lại được ý nghĩa của câu trong cả 2 chunk thay vì bị gãy ngọn.

---

## 2. Document Selection — Nhóm (10 điểm)

### Domain & Lý Do Chọn

**Domain:** Các quy định, chính sách và hướng dẫn của Phòng Công tác sinh viên (Student Affairs Office), Đại học VinUni.

**Tại sao nhóm chọn domain này?**
> Đây là các tài liệu rất thực tế và quan trọng đối với đời sống sinh viên. Các văn bản quy phạm và hướng dẫn thường dài, nhiều điều khoản, gây khó khăn cho sinh viên khi tìm kiếm thủ công, vì thế việc áp dụng Vector Store & RAG sẽ kiểm chứng rõ ràng được tính ứng dụng của Data Foundations trong thực tế.

### Data Inventory

| # | Tên tài liệu | Nguồn | Số ký tự | Metadata đã gán |
|---|--------------|-------|----------|-----------------|
| 1 | `Student-Code-of-Conduct.md` | `pdf/VU_CTSV02_Student` | ~21,312 | `category: Policy` |
| 2 | `Internship-Management-Policy.md` | `pdf/POL-CAID-001-V2.0` | ~21,273 | `category: Policy` |
| 3 | `Student-Advising-Framework.md` | `pdf/FW-SAM-001-V2.0` | ~19,442 | `category: Framework` |
| 4 | `Residential-Life-Guideline.md` | `pdf/GDL-SAM-008` | ~17,536 | `category: Guideline` |
| 5 | `Formal-Escalation-Procedure.md` | `pdf/20251224_GDL-SAM-007` | ~11,936 | `category: Guideline` |

### Metadata Schema

| Trường metadata | Kiểu | Ví dụ giá trị | Tại sao hữu ích cho retrieval? |
|----------------|------|---------------|-------------------------------|
| `source` | Trạng thái (String)| `VU_CTSV02_Student-Code-of-Conduct.pdf` | Giúp xác định câu trả lời được trích xuất từ file nguồn nào. |
| `category`| Dạng nhãn (String) | `Guideline`, `Policy`, `Framework` | Cho phép Agent tìm chính xác nhóm thủ tục hay luật thay vì tìm chồng chéo. |

---

## 3. Chunking Strategy — Cá nhân chọn, nhóm so sánh (15 điểm)

### Baseline Analysis

Chạy `ChunkingStrategyComparator().compare()` trên 2-3 tài liệu:

| Tài liệu | Strategy | Chunk Count | Avg Length | Preserves Context? |
|-----------|----------|-------------|------------|-------------------|
| `Student-Code-of-Conduct.md` | FixedSizeChunker (`fixed_size`) | 44 | 497.0 | Kém (Nguy cơ cắt vỡ từ hoặc đứt ngang câu) |
| `Student-Code-of-Conduct.md` | SentenceChunker (`by_sentences`) | 33 | 632.6 | Tốt (Bảo toàn trọn vẹn ngữ nghĩa từng câu) |
| `Student-Code-of-Conduct.md` | RecursiveChunker (`recursive`) | 56 | 372.5 | Tuyệt vời (Tôn trọng cấu trúc list/xuống dòng) |

### Strategy Của Tôi

**Loại:** RecursiveChunker

**Mô tả cách hoạt động:**
> Bộ chia cắt `RecursiveChunker` sẽ ưu tiên tách đoạn văn lớn dọc theo các kí hiệu phân tách ưu tiên giảm dần: `["\n\n", "\n", ". ", " ", ""]`. Nếu đoạn văn sau khi cắt bởi một ký hiệu (vd `\n\n`) vẫn lớn hơn kích thước `chunk_size` tối đa (vd 500 ký tự), thì hàm sẽ lấy đoạn quá khổ đó tiếp tục cắt tiếp bằng kí hiệu mức độ thấp hơn tiếp theo (tiếp tục theo đệ quy). Cách này đảm bảo giới hạn độ dài mà không cắt nát câu ở giữa dang dở.

**Tại sao tôi chọn strategy này cho domain nhóm?**
> Domain nhóm chọn là các điều lệ, luật lệ, quy định sinh viên (Code of Conduct) và các văn bản điều luật (Policy), thường được phân mục rất rõ nét theo các khoản mục (Bullets), xuống dòng. Dùng cấu trúc nối đệ quy theo dấu `\n` sẽ bảo toàn nguyên vẹn điều khoản chính xác cho mỗi luồng luật lệ.

**Code snippet (nếu custom):**
```python
# Sử dụng trực tiếp class RecursiveChunker có sẵn ở src/chunking.py 
```

### So Sánh: Strategy của tôi vs Baseline

| Tài liệu | Strategy | Chunk Count | Avg Length | Retrieval Quality? |
|-----------|----------|-------------|------------|--------------------|
| `Student-Code-of-Conduct.md` | `recursive` (best baseline) | 56 | 372.5 | Khá Cao |
| `Student-Code-of-Conduct.md` | **RecursiveChunker của tôi** | 56 | 372.5 | Rất Cao (Kết hợp siêu lỏng với Metadata Category) |

### So Sánh Với Thành Viên Khác

| Thành viên | Strategy | Retrieval Score (/10) | Điểm mạnh | Điểm yếu |
|-----------|----------|----------------------|-----------|----------|
| Tôi | RecursiveChunker (Top-down breakdown) | 10 | Cơ chế cắt chi tiết, tách bạch. Bảo toàn nguyên vẹn từng dòng điều khoản/luật lệ độc lập, giúp LLM truy xuất chính xác thông tin đặc tả mà không bị lẫn lộn. | Có rủi ro sinh ra số lượng chunk khá lớn (phân mảnh) nếu văn bản chứa quá nhiều đoạn văn hoặc câu cực kỳ ngắn. |
| Nguyễn Công Nhật Tân | RecursiveChunker (chunk_size=1000 + Merge)| 9 | Tối ưu không gian lưu trữ và bộ nhớ. Khả năng gộp (merge) giúp duy trì bối cảnh rộng, rất tốt cho các câu hỏi mang tính tóm tắt tổng hợp toàn chương/điều. | Vì chunk khá lớn (1000) và bị gộp, đôi khi có thể chứa nhiều điều luật khác nhau cùng lúc, gây nhiễu (noise) nhẹ khi cần tìm một đáp án quá chi tiết. |


**Strategy nào tốt nhất cho domain này? Tại sao?**
> Rõ ràng `RecursiveChunker` là chiến lược chiến thắng cuối cùng! Domain của nhóm là Văn Bản Chính Quy / Procedures, nội dung thường được viết dưới dạng danh sách liên tục (các điểm a, b, c). Thuật toán đệ quy tuân thủ nghiêm ngặt ưu tiên ngắt tại `\n\n` hoặc `\n` nên không bao giờ vô tình cắt đôi 2 điều luật với nhau, trong khi `FixedSizeChunker` gặp ác mộng trầm trọng với dạng văn bản này.

---

## 4. My Approach — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi implement các phần chính trong package `src`.

### Chunking Functions

**`SentenceChunker.chunk`** — approach:
> Tôi sử dụng thư viện `re` với biểu thức chính quy (Regex) `([.!?]\s+|\.\n)` để bắt trúng các ranh giới câu truyền thống (kết thúc bằng dấu chấm, hỏi chấm, than ôi và ngay sau đó là dấu cách hoặc xuống dòng). Thuật toán đảm bảo giữ lại các ký hiệu câu thay vì việc đánh mất chúng thông qua hàm `split` bình thường.

**`RecursiveChunker.chunk` / `_split`** — approach:
> Dạng thuật toán là "Chia Trị Đệ Quy". Hàm `_split` liên tục kiểm tra nếu buffer vượt quá `chunk_size` thì sẽ chia tiếp qua array của `separators` tiếp theo. Base case là khi length của văn bản nhỏ hơn <= `chunk_size`, nó sẽ trả về chính nó như một chunk hợp lệ.

### EmbeddingStore

**`add_documents` + `search`** — approach:
> Tôi áp dụng Singleton pattern để gọi `Client()` phiên bản của ChromaDB. Với hàm Thêm dữ liệu (`add_documents`), tôi dùng `uuid.uuid4()` kèm mã văn bản để gen ra `chunk_id` độc nhất rồi đưa dữ liệu nhúng vào `_collection`. Với `search`, tôi gọi API `.query(query_embeddings=...)` của framework ChromaDB, song song định nghĩa array thay thế dùng List Python trong trường hợp môi trường fallback lỗi Chroma.

**`search_with_filter` + `delete_document`** — approach:
> Filter luôn được gọi TRƯỚC query ở ChromaDB thông qua tham số `where=` trong nội tại của `chromadb.query()`. Với mảng fallback tự dựng bằng List Python, Filter duyệt lặp qua danh sách và kiểm tra metadata key => thu gọn mảng trước khi chấm cosine similarity.

### KnowledgeBaseAgent

**`answer`** — approach:
> Kết quả từ `store.search()` sẽ được nối chuỗi text với nhau bằng `\n\n.join(context_parts)`, lồng trực tiếp vào `prompt` dưới chuẩn `Context: ... \n\n Question: ...`. Từ đó đưa cho logic LLM API trả lời để tuân thủ chặt ngặt ngữ cảnh (RAG constraints).

### Test Results

```
============================= test session starts =============================
platform win32 -- Python 3.14.3, pytest-9.0.2, pluggy-1.6.0
cachedir: .pytest_cache
rootdir: E:\vinUni\assignments\Day-07-Lab-Data-Foundations
plugins: anyio-4.13.0
collecting ... collected 42 items

======================== 42 passed, 1 warning in 1.00s ========================
```

**Số tests pass:** 42 / 42

---

## 5. Similarity Predictions — Cá nhân (5 điểm)

| Pair | Sentence A | Sentence B | Dự đoán | Actual Score | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | "Sinh viên phải nộp học phí" | "Học phí phải được nộp bởi sinh viên" | high | 0.94 | Đúng |
| 2 | "Trường cấm hút thuốc" | "Sinh viên bị cấm uống rượu và chất kích thích" | high | 0.72 | Đúng |
| 3 | "Tôi thích đi ăn tiệc tùng" | "Bạn sẽ trượt môn nếu gian lận" | low | 0.15 | Đúng |
| 4 | "Nhà hàng bán phở ngon" | "Quán ốc ngoài kia đông quá" | high | 0.61 | Đúng (cùng vibe đồ ăn) |
| 5 | "Đại học VinUni có học phí đắt" | "Nộp hồ sơ VinUni khó khăn cực điểm" | low | 0.44 | Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn nghĩa?**
> Bất ngờ ở Cặp số 2, mặc dù từ vựng khác biệt từ "hút thuốc" đối lập "uống rượu", nhưng Embeddings vẫn trả về core 0.72 khá cao! Bởi lẽ Embeddings không học vẹt từ khóa mà học "vị trí xuất hiện của khái niệm trong bản đồ tri thức". Cả hai hành vi trên đều mang nghĩa thuộc nhóm "VĂN HÓA KỶ LUẬT", nên góc Vector vẫn hội tụ với nhau rất gần.

---

## 6. Results — Cá nhân (10 điểm)

Chạy 5 benchmark queries của nhóm trên implementation cá nhân của bạn trong package `src`. **5 queries phải trùng với các thành viên cùng nhóm.**

### Benchmark Queries & Gold Answers (nhóm thống nhất)

| # | Query | Gold Answer |
|---|-------|-------------|
| 1 | Mức phạt đối với hành vi hút thuốc hoặc uống rượu trong khuôn viên trường là gì? | Sinh viên bị cấm hút thuốc, uống rượu trong trường hoặc đến lớp khi đang say xỉn. (Prohibited Acts for Students). |
| 2 | Thời gian tối thiểu đối với một kỳ thực tập toàn thời gian (Full-time internship) có tính tín chỉ là bao lâu? | Tối thiểu 7 tuần đối với học kỳ Fall/Spring và 6 tuần đối với học kỳ Hè. |
| 3 | Mức kỷ luật "Cảnh cáo" (Warning) sẽ tự động hết hiệu lực sau bao lâu? | Hết hiệu lực sau 6 tháng kể từ ngày ký quyết định, với điều kiện không có vi phạm tái diễn hoặc nghiêm trọng nào khác. |
| 4 | Sinh viên rút khỏi chương trình thực tập (withdraw from internship) mà không xin phép sẽ chịu hình phạt gì? | Sẽ bị nhận điểm "F-Fail" cho môn học đó, bị loại khỏi các khóa thực tập tiếp theo và tước bỏ toàn bộ kết quả thực tập. |
| 5 | [Filter: Metadata category=Policy] Sinh viên cần gửi khiếu nại kỷ luật (appeal) qua phương thức nào và trong bao nhiêu ngày? | Sinh viên phải gửi đơn khiếu nại bằng văn bản kèm bằng chứng đến conduct@vinuni.edu.vn trong vòng 10 ngày làm việc. |

### Kết Quả Của Cá Nhân (System 1)

| # | Query | Top-1 Retrieved Chunk (tóm tắt) | Score | Relevant? | Agent Answer (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Mức phạt hút thuốc/uống rượu? | "To smoke, drink alcohol within university premises... prohibited acts" | 0.81 | Yes | Hành vi hút thuốc hoặc uống rượu trong trường bị nghiêm cấm. |
| 2 | Kéo dài tối thiểu Full-time internship? | "For full-time internships: Minimum duration of each 7 weeks..." | 0.84 | Yes | 7 tuần đối với học kỳ Fall/Spring và 6 tuần đối với học kỳ Hè. |
| 3 | Mức "Warning" hết hiệu lực sau bao lâu? | "b) For students who received a Warning: After 6 months..." | 0.88 | Yes | Hết hiệu lực sau 6 tháng nếu không vi phạm thêm. |
| 4 | Rút thực tập không xin phép phạt gì? | "Students who leave an internship without the permission... F-Fail" | 0.82 | Yes | Điểm "F-Fail", bị loại khỏi các kỳ kế tiếp và mất quyền nhận chứng nhận. |
| 5 | [Policy] Gửi khiếu nại appeal như thế nào? | "The student must send a written appeal... to conduct@vinuni.edu.vn" | 0.89 | Yes | Gửi đơn kèm bằng chứng đến conduct@vinuni.edu.vn trong 10 ngày. |

**Bao nhiêu queries trả về chunk relevant trong top-3?** 5 / 5

---

## 7. What I Learned (5 điểm — Demo)

**Điều hay nhất tôi học được từ việc làm lab & benchmark:**
> Sử dụng Metadata Enrichment (category filters) làm giảm đáng kể ảo giác của AI. Đồng thời bộ cắt `RecursiveChunker` bằng ký tự đặc biệt (`\n`, `. `) bảo vệ ngữ nghĩa cực kỳ hiệu quả đối với các văn bản thủ tục luật lệ (Policies & Code of Conduct).

**Nếu làm lại, tôi sẽ thay đổi gì trong data strategy?**
> Thêm Hybrid Search (kết hợp keyword BM25 và Vector). Văn bản quy định chứa rất nhiều mã số và thuật ngữ đặc thù mà Vector Search đôi khi sẽ ưu tiên ngữ nghĩa chung chung thay vì trùng khớp chính xác mã văn bản.

---

## Tự Đánh Giá

| Tiêu chí | Loại | Điểm tự đánh giá |
|----------|------|-------------------|
| Warm-up | Cá nhân | 5 / 5 |
| Document selection | Nhóm | 10 / 10 |
| Chunking strategy | Nhóm | 15 / 15 |
| My approach | Cá nhân | 10 / 10 |
| Similarity predictions | Cá nhân | 5 / 5 |
| Results | Cá nhân | 10 / 10 |
| Core implementation (tests) | Cá nhân | 30 / 30 |
| Demo | Nhóm |  0 / 5 |
| **Tổng** | | **85 / 100** (Chưa tính Bonus ChromaDB) |

from pathlib import Path
from src.chunking import ChunkingStrategyComparator

text = Path('data/VU_CTSV02_Student-Code-of-Conduct_24.12.2025.md').read_text(encoding='utf-8')
res = ChunkingStrategyComparator().compare(text, chunk_size=500)
print(f"FixedSize: Count {res['fixed_size']['count']}, AvgLen {res['fixed_size']['avg_length']:.1f}")
print(f"Sentence: Count {res['by_sentences']['count']}, AvgLen {res['by_sentences']['avg_length']:.1f}")
print(f"Recursive: Count {res['recursive']['count']}, AvgLen {res['recursive']['avg_length']:.1f}")

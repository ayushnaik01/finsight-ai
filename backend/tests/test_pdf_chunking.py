from app.services.pdf import _chunk_text, build_chunks


def test_chunk_respects_size():
    text = "word " * 700  # ~3500 chars
    chunks = _chunk_text(text, 1000, 150)
    assert len(chunks) >= 3
    assert all(len(c) <= 1000 for c in chunks)


def test_short_text_single_chunk():
    assert _chunk_text("short text", 1000, 150) == ["short text"]


def test_build_chunks_page_tagging_and_indices():
    pages = [(1, "alpha " * 300), (2, "beta gamma")]
    chunks = build_chunks(pages, 500, 50)
    assert chunks[0].page_number == 1
    assert chunks[-1].page_number == 2
    # chunk_index is contiguous and global
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_empty_pages_produce_no_chunks():
    assert build_chunks([(1, "   "), (2, "")], 500, 50) == []

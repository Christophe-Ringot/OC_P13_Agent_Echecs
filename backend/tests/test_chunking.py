from app.services.chunking import split_into_chunks


def test_short_text_fits_in_a_single_chunk():
    text = "Paragraph one.\n\nParagraph two."
    chunks = split_into_chunks(text, chunk_size=1000, overlap=50)

    assert chunks == [text]


def test_long_text_is_split_and_consecutive_chunks_overlap():
    paragraph_a = "A" * 500
    paragraph_b = "B" * 500
    text = f"{paragraph_a}\n\n{paragraph_b}"

    chunks = split_into_chunks(text, chunk_size=600, overlap=100)

    assert len(chunks) > 1
    assert all(len(c) <= 600 for c in chunks)
    # La fin d'un chunk doit se retrouver au debut du suivant (chevauchement).
    assert chunks[1].startswith(chunks[0][-100:])


def test_text_without_paragraph_breaks_is_still_bounded_by_chunk_size():
    long_sentence = "word " * 400
    chunks = split_into_chunks(long_sentence, chunk_size=200, overlap=20)

    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)

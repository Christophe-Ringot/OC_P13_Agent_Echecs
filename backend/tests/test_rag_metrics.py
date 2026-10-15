from app.services.rag_metrics import hit_at_k, mrr, ndcg_at_k, recall_at_k


def test_hit_at_k_true_when_a_relevant_result_is_within_k():
    assert hit_at_k([False, True, False], 2) == 1.0


def test_hit_at_k_false_when_relevant_result_is_beyond_k():
    assert hit_at_k([False, False, True], 2) == 0.0


def test_recall_at_k_counts_relevant_results_within_k():
    assert recall_at_k([True, False, True], 3, total_relevant=2) == 1.0
    assert recall_at_k([True, False, False], 1, total_relevant=2) == 0.5


def test_recall_at_k_with_no_relevant_documents_is_zero():
    assert recall_at_k([False, False], 2, total_relevant=0) == 0.0


def test_mrr_uses_rank_of_first_relevant_result():
    assert mrr([False, True, True]) == 0.5
    assert mrr([True, False]) == 1.0


def test_mrr_is_zero_when_nothing_is_relevant():
    assert mrr([False, False]) == 0.0


def test_ndcg_at_k_is_one_for_a_perfect_ranking():
    assert ndcg_at_k([True, True], 2, total_relevant=2) == 1.0


def test_ndcg_at_k_penalizes_relevant_results_ranked_lower():
    perfect = ndcg_at_k([True, False], 2, total_relevant=1)
    reversed_order = ndcg_at_k([False, True], 2, total_relevant=1)

    assert perfect == 1.0
    assert reversed_order < perfect

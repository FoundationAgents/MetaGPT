from types import SimpleNamespace

from metagpt.rag.benchmark.base import RAGBenchmark


def test_mean_reciprocal_rank():
    benchmark = RAGBenchmark.__new__(RAGBenchmark)
    nodes = [SimpleNamespace(text="miss"), SimpleNamespace(text="hit")]

    assert benchmark.mean_reciprocal_rank(nodes, ["reference doc with hit"]) == 0.5
    assert benchmark.mean_reciprocal_rank(nodes, ["unrelated reference"]) == 0.0

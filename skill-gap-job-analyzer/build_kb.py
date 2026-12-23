"""Regenerates data/ontology.ttl and data/kb.ttl from krr/seed_data.py"""
from krr.kb import get_kb

if __name__ == "__main__":
    a, i = get_kb(rebuild=True)
    print(f"asserted={len(a)} inferred_total={len(i)}")

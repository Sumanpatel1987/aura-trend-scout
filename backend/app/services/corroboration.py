import math
from collections import Counter

def source_distribution(source_types: list[str]) -> dict[str,int]: return dict(Counter(source_types))

def source_balance(source_types: list[str]) -> float:
    counts=list(Counter(source_types).values())
    if len(counts) <= 1: return 0.0
    total=sum(counts); entropy=-sum((n/total)*math.log(n/total) for n in counts)
    return entropy/math.log(len(counts))

def is_corroborated(signal_count: int, source_types: list[str], min_signals: int=3, min_sources: int=2) -> bool:
    return signal_count >= min_signals and len(set(source_types)) >= min_sources

from app.services.corroboration import is_corroborated,source_balance
def test_single_source_rejected(): assert not is_corroborated(5,["social"]*5)
def test_two_sources_pass(): assert is_corroborated(4,["social","social","marketplace","marketplace"])
def test_balance(): assert source_balance(["a","b"])>source_balance(["a","a"])

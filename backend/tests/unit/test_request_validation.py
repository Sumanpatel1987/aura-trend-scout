import pytest
from pydantic import ValidationError
from app.models import ResearchRequest
def test_valid_request(): assert ResearchRequest(exploration="cat artwork").opportunity_count==3
@pytest.mark.parametrize("payload",[{"exploration":"x"},{"exploration":"valid","opportunity_count":0},{"exploration":"valid","opportunity_count":11}])
def test_invalid_request(payload):
    with pytest.raises(ValidationError): ResearchRequest(**payload)

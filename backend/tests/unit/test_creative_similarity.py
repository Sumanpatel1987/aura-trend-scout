import numpy as np
from app.services.creative_validation import max_similarity
def test_similarity(): assert max_similarity(np.array([1.,0.]),np.array([[1.,0.],[0.,1.]]))==1

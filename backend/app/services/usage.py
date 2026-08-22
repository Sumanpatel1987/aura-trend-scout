def add_usage(current: dict, *, calls: int=0, input_tokens: int=0, output_tokens: int=0) -> dict:
    result=current.copy(); result["llm_calls"]=result.get("llm_calls",0)+calls; result["input_tokens"]=result.get("input_tokens",0)+input_tokens; result["output_tokens"]=result.get("output_tokens",0)+output_tokens; return result
